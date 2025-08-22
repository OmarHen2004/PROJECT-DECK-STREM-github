# Windows PC listener for ACTION:<APP> over Serial and app/URL launching
# Usage:
#   pip install pyserial
#   python pc_listener.py --port COM5   # replace COM5 with your Arduino COM

import argparse
import os
import sys
import time
import shutil
import subprocess
import webbrowser
from urllib.parse import quote_plus
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
try:
    import winreg  # type: ignore
    HAS_WINREG = True
except Exception:
    HAS_WINREG = False

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    print("Missing dependency: pyserial. Install with: pip install pyserial")
    sys.exit(1)

# Optional dependencies for system volume and brightness control
HAS_AUDIO = False
HAS_BRIGHTNESS = False
try:
    from ctypes import cast, POINTER
    from comtypes import CLSCTX_ALL  # type: ignore
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume  # type: ignore
    HAS_AUDIO = True
except Exception:
    HAS_AUDIO = False
try:
    import screen_brightness_control as sbc  # type: ignore
    HAS_BRIGHTNESS = True
except Exception:
    HAS_BRIGHTNESS = False

DETACHED_PROCESS = 0x00000008
VERBOSE = os.environ.get("PC_LISTENER_VERBOSE", "0") == "1"

# Common token -> website mapping (used when no explicit URL is provided)
GUESS_URLS: dict[str, str] = {
    "WHATSAPP": "https://web.whatsapp.com",
    "INSTAGRAM": "https://www.instagram.com/",
    "YOUTUBE": "https://www.youtube.com/",
    "MESSENGER": "https://www.messenger.com/",
    "DISCORD": "https://discord.com/app",
    "CHROME": "https://www.google.com/",
    "VSCODE": "https://code.visualstudio.com/",
    "GITHUB": "https://github.com/",
    "SPOTIFY": "https://open.spotify.com/",
    "MUSIC": "https://open.spotify.com/",
    "GAME": "https://store.steampowered.com/",
    "GAMES": "https://store.steampowered.com/",
    "CAMERA": "https://apps.microsoft.com/detail/windows-camera/9wzdncrfjbbg",
    "ARDUINO": "https://www.arduino.cc/en/software",
    "PERFORMANCE": "about:blank",
}

APPS = {
    "WHATSAPP": {
        "try": [
            {"uri": r"shell:AppsFolder\\5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App"},
            {"uri": r"shell:AppsFolder\\5319275A.WhatsApp_cv1g1gvanyjgm!App"},
            {"uri": "whatsapp:"},
            {"exe": r"%LocalAppData%\\WhatsApp\\WhatsApp.exe"},
            {"exe": "whatsapp"},
        ],
        "url": "https://web.whatsapp.com",
    },
    "CHROME": {
        "try": [
            {"exe": r"%ProgramFiles%\\Google\\Chrome\\Application\\chrome.exe"},
            {"exe": r"%ProgramFiles(x86)%\\Google\\Chrome\\Application\\chrome.exe"},
            {"exe": "chrome"},
        ],
        "url": "https://www.google.com/",
    },
    "DISCORD": {
        "try": [
            {"exe": r"%LocalAppData%\\Discord\\Update.exe", "args": ["--processStart", "Discord.exe"]},
            {"exe": "discord"},
        ],
        "url": "https://discord.com/app",
    },
    "VSCODE": {
        "try": [
            {"exe": "code"},
        ],
        "url": "https://code.visualstudio.com/",
    },
    "GITHUB": {
        "try": [
            {"exe": r"%LocalAppData%\\GitHubDesktop\\GitHubDesktop.exe"},
            {"exe": "github"},
        ],
        "url": "https://github.com/",
    },
    "GAMES": {
        "try": [
            {"exe": r"%ProgramFiles(x86)%\\Steam\\steam.exe"},
            {"exe": "steam"},
        ],
        "url": "https://store.steampowered.com/",
    },
    "PERFORMANCE": {  # Task Manager / PerfMon
        "try": [
            {"exe": "taskmgr"},
            {"exe": "perfmon"},
        ],
        "url": "about:blank",
    },
    "MUSIC": {  # Spotify
        "try": [
            {"exe": r"%APPDATA%\\Spotify\\Spotify.exe"},
            {"exe": "spotify"},
        ],
        "url": "https://open.spotify.com/",
    },
    "CAMERA": {
        "try": [
            {"uri": "microsoft.windows.camera:"},
        ],
        "url": "https://apps.microsoft.com/detail/windows-camera/9wzdncrfjbbg",
    },
    "INSTAGRAM": {
        "try": [],
        "url": "https://www.instagram.com/",
    },
    "YOUTUBE": {
        "try": [],
        "url": "https://www.youtube.com/",
    },
 "ARDUINO": {
        "try": [
            # Prefer installed desktop EXEs; dynamic Start Menu .lnk and PFN will be injected later in handle_action
            {"exe": r"%LocalAppData%\\Programs\\Arduino IDE\\Arduino IDE.exe"},
            {"exe": r"%ProgramFiles%\\Arduino IDE\\Arduino IDE.exe"},
            {"exe": r"%ProgramFiles(x86)%\\Arduino\\arduino.exe"},
            {"exe": "arduino"},
        ],
        "url": "https://www.arduino.cc/en/software",
    },
    "SPOTIFY": {  # explicit token for Spotify in addition to MUSIC
        "try": [
            {"exe": r"%APPDATA%\\Spotify\\Spotify.exe"},
            {"exe": "spotify"},
        ],
        "url": "https://open.spotify.com/",
    },
    "MESSENGER": {
        "try": [
            # Dynamic PFNs for Messenger injected later via generic resolver
            # Try common desktop locations too
            {"exe": r"%LocalAppData%\\Programs\\Messenger\\Messenger.exe"},
            {"exe": r"%ProgramFiles%\\Messenger\\Messenger.exe"},
            {"exe": "messenger"},
        ],
        "url": "https://www.messenger.com/",
    },
}

# Common aliases so user tokens map to known actions
ALIASES = {
    "MESSAGER": "MESSENGER",  # French spelling
    "MSG": "MESSENGER",
    "FBM": "MESSENGER",
    "META MESSENGER": "MESSENGER",
    "FB MESSENGER": "MESSENGER",
    "WA": "WHATSAPP",
    # Common shorthand/singulars
    "GAME": "GAMES",
    "YT": "YOUTUBE",
    "IG": "INSTAGRAM",
    "INSTA": "INSTAGRAM",
    "GH": "GITHUB",
    "VS": "VSCODE",
    "VS CODE": "VSCODE",
    "DIS": "DISCORD",
    "BROWSER": "CHROME",
    "GOOGLE": "CHROME",
}

AUTO_PORT_HINTS = (
    "CH340", "USB-SERIAL", "CP210", "Silicon Labs", "Arduino", "UART"
)


def expand(path: str) -> str:
    return os.path.expandvars(path)


def which_or_path(exe: str) -> str | None:
    if os.path.sep in exe or (os.path.altsep and os.path.altsep in exe):
        cand = expand(exe)
        return cand if os.path.exists(cand) else None
    found = shutil.which(exe)
    return found


def name_variants(name: str) -> list[str]:
    n = name.strip()
    variants = {n, n.lower(), n.upper(), n.replace(' ', ''), n.lower().replace(' ', '')}
    out: list[str] = []
    for v in variants:
        out.append(v)
        if not v.lower().endswith('.exe'):
            out.append(v + '.exe')
    # Deduplicate preserving order
    seen = set(); uniq=[]
    for v in out:
        if v not in seen:
            seen.add(v); uniq.append(v)
    return uniq


def find_exe_in_common_dirs(name: str) -> str | None:
    """Search a few common install roots for a matching exe name (shallow + limited deep)."""
    roots = [
        expand(r"%LocalAppData%\Programs"),
        expand(r"%ProgramFiles%"),
        expand(r"%ProgramFiles(x86)%"),
    ]
    cands = name_variants(name)
    for root in roots:
        if not root or not os.path.isdir(root):
            continue
        # shallow scan
        try:
            for fn in os.listdir(root):
                full = os.path.join(root, fn)
                if os.path.isfile(full) and any(os.path.basename(full).lower()==c.lower() for c in cands):
                    return full
            # limited deep scan (one level of subdirs)
            for fn in os.listdir(root):
                sub = os.path.join(root, fn)
                if not os.path.isdir(sub):
                    continue
                try:
                    for f2 in os.listdir(sub):
                        full = os.path.join(sub, f2)
                        if os.path.isfile(full) and any(os.path.basename(full).lower()==c.lower() for c in cands):
                            return full
                except Exception:
                    continue
        except Exception:
            continue
    return None


def find_exe_via_registry(name: str) -> str | None:
    if not HAS_WINREG:
        return None
    patterns = [name.lower()]
    try:
        hives = [
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        ]
        for hive, path in hives:
            try:
                with winreg.OpenKey(hive, path) as key:
                    for i in range(0, winreg.QueryInfoKey(key)[0]):
                        try:
                            subname = winreg.EnumKey(key, i)
                            with winreg.OpenKey(key, subname) as subkey:
                                disp, _ = None, None
                                try:
                                    disp, _ = winreg.QueryValueEx(subkey, 'DisplayName')
                                except Exception:
                                    pass
                                if disp and any(p in disp.lower() for p in patterns):
                                    # Prefer DisplayIcon then InstallLocation
                                    try:
                                        icon, _ = winreg.QueryValueEx(subkey, 'DisplayIcon')
                                        if icon and os.path.exists(icon.split(',')[0].strip('"')):
                                            return icon.split(',')[0].strip('"')
                                    except Exception:
                                        pass
                                    try:
                                        inst, _ = winreg.QueryValueEx(subkey, 'InstallLocation')
                                        if inst and os.path.isdir(inst):
                                            # try name.exe inside install location
                                            ex = find_exe_in_common_dirs(name)
                                            if ex:
                                                return ex
                                    except Exception:
                                        pass
                        except Exception:
                            continue
            except Exception:
                continue
    except Exception:
        return None
    return None


def find_pfns(filter_pattern: str) -> list[str]:
    """Return a list of PackageFamilyName strings matching filter_pattern via PowerShell.
    Example pattern: '*WhatsApp*'
    """
    try:
        # Use PowerShell to query installed Appx packages
        ps_cmd = f"Get-AppxPackage -Name {filter_pattern} | Select -Expand PackageFamilyName"
        result = subprocess.run([
            "powershell", "-NoProfile", "-Command", ps_cmd
        ], capture_output=True, text=True)
        if result.returncode != 0:
            return []
        lines = [ln.strip() for ln in result.stdout.splitlines() if ln.strip()]
        # De-duplicate
        seen = set()
        pfns = []
        for ln in lines:
            if ln not in seen:
                seen.add(ln)
                pfns.append(ln)
        return pfns
    except Exception:
        return []


def find_shortcuts(name_patterns: list[str]) -> list[str]:
    """Search common Start Menu folders for .lnk shortcuts matching any of the given patterns."""
    roots = [
        expand(r"%ProgramData%\\Microsoft\\Windows\\Start Menu\\Programs"),
        expand(r"%AppData%\\Microsoft\\Windows\\Start Menu\\Programs"),
        expand(r"%Public%\\Desktop"),
        os.path.join(os.path.expanduser("~"), "Desktop"),
    ]
    results: list[str] = []
    pats = [p.lower() for p in name_patterns]
    for root in roots:
        if not root or not os.path.isdir(root):
            continue
        for dirpath, _dirnames, filenames in os.walk(root):
            for fn in filenames:
                if not fn.lower().endswith(".lnk"):
                    continue
                lower = fn.lower()
                if any(p in lower for p in pats):
                    full = os.path.join(dirpath, fn)
                    results.append(full)
    # Deduplicate while preserving order
    seen = set()
    uniq: list[str] = []
    for p in results:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


# ========== System Control (Volume/Brightness) ==========
volume_iface = None  # type: IAudioEndpointVolume | None


def init_audio_endpoint():
    global volume_iface
    if not HAS_AUDIO:
        return
    try:
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume_iface = cast(interface, POINTER(IAudioEndpointVolume))
    except Exception:
        volume_iface = None


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def handle_system_command(cmd: str) -> bool:
    """Handle commands from rotary encoder: VOLUME_*, MUTE_*, BRIGHTNESS_*, ON/OFF."""
    c = cmd.strip().upper()
    # Volume up/down
    if c == "VOLUME_UP" or c == "VOLUME_DOWN" or c in ("MUTE_ON", "MUTE_OFF"):
        if not HAS_AUDIO or volume_iface is None:
            print("Audio control unavailable. Install: pip install pycaw comtypes")
            return True
        try:
            if c == "VOLUME_UP":
                current = float(volume_iface.GetMasterVolumeLevelScalar())
                volume_iface.SetMasterVolumeLevelScalar(clamp(current + 0.05, 0.0, 1.0), None)
            elif c == "VOLUME_DOWN":
                current = float(volume_iface.GetMasterVolumeLevelScalar())
                volume_iface.SetMasterVolumeLevelScalar(clamp(current - 0.05, 0.0, 1.0), None)
            elif c == "MUTE_ON":
                volume_iface.SetMute(1, None)
            elif c == "MUTE_OFF":
                volume_iface.SetMute(0, None)
            return True
        except Exception as e:
            print(f"Audio control error: {e}")
            return True

    # Brightness
    if c == "BRIGHTNESS_UP" or c == "BRIGHTNESS_DOWN":
        if not HAS_BRIGHTNESS:
            print("Brightness control unavailable. Install: pip install screen-brightness-control")
            return True
        try:
            # Use primary display (index 0)
            current_list = sbc.get_brightness(display=0)
            current = int(current_list[0]) if current_list else 50
            if c == "BRIGHTNESS_UP":
                sbc.set_brightness(clamp(current + 5, 0, 100))
            else:
                sbc.set_brightness(clamp(current - 5, 0, 100))
            return True
        except Exception as e:
            print(f"Brightness control error: {e}")
            return True

    if c == "ON":
        # Placeholder for turning screen on. Often managed by power settings or vendor APIs.
        print("Screen ON requested (no direct API; implement if needed)")
        return True
    if c == "OFF":
        # Placeholder for turning screen off. Could integrate with nircmd or PowerShell scripts.
        print("Screen OFF requested (no direct API; implement if needed)")
        return True

    if c.startswith("MODE:"):
        # Informational from device; no action needed.
        print(c)
        return True

    return False


def _describe_entry(entry: dict) -> str:
    if "exe" in entry:
        return f"exe={expand(entry['exe'])}"
    if "uri" in entry:
        return f"uri={entry['uri']}"
    if "lnk" in entry:
        return f"lnk={expand(entry['lnk'])}"
    return str(entry)


def launch_entry(entry: dict) -> bool:
    try:
        if "uri" in entry:
            # Use shell to start Windows URI scheme
            subprocess.Popen(["cmd", "/c", "start", "", entry["uri"]],
                             creationflags=DETACHED_PROCESS)
            return True
        # Launch Start Menu shortcut (.lnk)
        if "lnk" in entry:
            lnk = expand(entry["lnk"])
            if os.path.exists(lnk):
                subprocess.Popen(["cmd", "/c", "start", "", lnk], creationflags=DETACHED_PROCESS)
                return True
            return False
        exe = which_or_path(entry.get("exe", ""))
        if not exe:
            return False
        # If the resolved path is a .lnk, use shell start
        if exe.lower().endswith(".lnk") and os.path.exists(exe):
            subprocess.Popen(["cmd", "/c", "start", "", exe], creationflags=DETACHED_PROCESS)
            return True
        args = entry.get("args", [])
        subprocess.Popen([exe, *args], creationflags=DETACHED_PROCESS)
        return True
    except Exception:
        return False


def handle_action(token: str):
    # Support composite payload: NAME|URL
    url_fallback: str | None = None
    if "|" in token:
        parts = token.split("|", 1)
        token, url_fallback = parts[0].strip(), parts[1].strip()
    token = token.strip().upper()
    # Map aliases to canonical tokens if available
    token = ALIASES.get(token, token)
    # If token looks like a URL, open it directly
    low = token.lower()
    if low.startswith("http://") or low.startswith("https://") or low.startswith("www."):
        url = token if "://" in low else ("https://" + token)
        webbrowser.open(url)
        print(f"Opened URL: {url}")
        return
    spec = APPS.get(token)
    if not spec:
        # If user provided a URL, prefer it over generic search/open to avoid wrong destinations
        if url_fallback:
            webbrowser.open(url_fallback)
            print(f"Opened fallback URL for {token}: {url_fallback}")
            return
        # Otherwise, try known website guesses
        guess = GUESS_URLS.get(token)
        if guess:
            webbrowser.open(guess)
            print(f"Opened guessed URL for {token}: {guess}")
            return
        # Otherwise, try to resolve generically by name
        if not handle_generic_action(token):
            print(f"Unknown action: {token}")
        return
    tries = list(spec.get("try", []))
    # Inject dynamic PFNs for WhatsApp (Store/UWP) at the front if available
    if token == "WHATSAPP":
        pfns = find_pfns("*WhatsApp*")
        dynamic_uris = [
            {"uri": f"shell:AppsFolder\\{pfn}!App"} for pfn in pfns
        ]
        # Prepend dynamic tries so valid PFN (if installed) is attempted first
        tries = dynamic_uris + tries
        if dynamic_uris:
            print(f"Detected WhatsApp PFNs: {', '.join(pfns)}")
    elif token == "ARDUINO":
        # Allow user to force a specific executable via env var
        forced = expand(os.environ.get("ARDUINO_EXE", ""))
        injected: list[dict] = []
        if forced:
            injected.append({"exe": forced})
        # Optionally add Start Menu shortcuts first (preferred UX)
        if os.environ.get("ARDUINO_DISABLE_LNK", "0") != "1":
            lnks = find_shortcuts(["arduino", "arduino ide"])  # matches .lnk names
            injected += [{"lnk": p} for p in lnks]
            if lnks:
                print(f"Found Arduino shortcuts: {len(lnks)}")
        # Optionally add MS Store PFNs last
        if os.environ.get("ARDUINO_DISABLE_PFN", "0") != "1":
            pfns = find_pfns("*Arduino*")
            injected += [{"uri": f"shell:AppsFolder\\{pfn}!App"} for pfn in pfns]
            if pfns:
                print(f"Detected Arduino PFNs: {', '.join(pfns)}")
        tries = injected + tries
    # For ARDUINO, filter out obvious driver installers (e.g., dpinst)
    if token == "ARDUINO":
        def bad(e: dict) -> bool:
            for k in ("exe", "lnk"):
                if k in e:
                    path = expand(e[k]).lower()
                    if "dpinst" in path or "driver" in path:
                        return True
            return False
        tries = [e for e in tries if not bad(e)]

    for entry in tries:
        if VERBOSE or token == "ARDUINO":
            print(f"Trying {token}: {_describe_entry(entry)}")
        if launch_entry(entry):
            print(f"Launched {token} via {_describe_entry(entry)}")
            return
    url = spec.get("url") or url_fallback
    if url and url != "about:blank":
        webbrowser.open(url)
        print(f"Opened URL for {token}: {url}")
    else:
        print(f"No app/URL available for {token}")


def handle_generic_action(name: str) -> bool:
    """Best-effort resolution for arbitrary app names:
    1) Try UWP/MSIX PFNs (shell:AppsFolder) using Get-AppxPackage
    2) Try Start Menu/Desktop shortcuts (.lnk) containing the name
    3) Try PATH executables matching the name
    4) Fallback: open a Google search for the name
    """
    original = name
    name = name.strip()
    if not name:
        return
    # PFN-based tries
    pfns = find_pfns(f"*{name}*")
    tries: list[dict] = [ {"uri": f"shell:AppsFolder\\{pfn}!App"} for pfn in pfns ]
    # Shortcut-based tries
    lnks = find_shortcuts([name.lower()])
    tries += [ {"lnk": p} for p in lnks ]
    # PATH executable or common dirs
    exe = which_or_path(name)
    if not exe:
        exe = find_exe_in_common_dirs(name)
    if not exe:
        exe = find_exe_via_registry(name)
    if exe:
        tries.append({"exe": exe})
    # Attempt launches
    for entry in tries:
        if VERBOSE:
            print(f"Trying {original} (generic): {_describe_entry(entry)}")
        if launch_entry(entry):
            print(f"Launched {original} via {_describe_entry(entry)}")
            return True
    # Web fallback: Google search
    url = f"https://www.google.com/search?q={quote_plus(original)}"
    webbrowser.open(url)
    print(f"Opened search for {original}: {url}")
    return False


# ======= Config Loader (optional JSON) =======
def load_config(config_path: str | None = None):
    """Load optional JSON config to extend APPS and ALIASES.
    Structure example:
    {
      "aliases": {"PS": "PHOTOSHOP"},
      "apps": {
        "PHOTOSHOP": {"try": [{"exe": "C:/Path/Photoshop.exe"}], "url": "https://adobe.com"}
      }
    }
    """
    try:
        path = config_path or os.path.join(os.path.dirname(__file__), "control_config.json")
        if not os.path.exists(path):
            return
        with open(path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        # Merge aliases
        for k, v in (cfg.get("aliases") or {}).items():
            ALIASES[k.strip().upper()] = v.strip().upper()
        # Merge apps
        apps = cfg.get("apps") or {}
        for k, v in apps.items():
            K = k.strip().upper()
            # Normalize entries
            tries = v.get("try") or []
            norm_try = []
            for e in tries:
                if not isinstance(e, dict):
                    continue
                # keep only known keys
                entry = {}
                for key in ("exe", "uri", "lnk", "args"):
                    if key in e:
                        entry[key] = e[key]
                if entry:
                    norm_try.append(entry)
            APPS[K] = {
                "try": norm_try,
                "url": v.get("url")
            }
        print(f"Loaded config from {path}")
    except Exception as e:
        print(f"Config load error: {e}")


# ======= Lightweight HTTP Control Server =======
def make_http_handler():
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code=200, body="OK", ctype="text/plain"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            if isinstance(body, (dict, list)):
                body = json.dumps(body)
                ctype = "application/json"
            if isinstance(body, str):
                self.wfile.write(body.encode("utf-8"))
            else:
                try:
                    self.wfile.write(body)
                except Exception:
                    pass

        def do_OPTIONS(self):
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
            self.end_headers()

        def do_GET(self):
            try:
                p = urlparse(self.path)
                if p.path == "/health":
                    return self._send(200, "OK")
                if p.path == "/action":
                    qs = parse_qs(p.query)
                    token = (qs.get("token") or [""])[0]
                    if not token:
                        return self._send(400, "Missing token")
                    print(f"[HTTP] ACTION:{token}")
                    handle_action(token)
                    return self._send(200, "OK")
                return self._send(404, "Not Found")
            except Exception as e:
                return self._send(500, f"Error: {e}")

        def do_POST(self):
            try:
                p = urlparse(self.path)
                if p.path == "/action":
                    length = int(self.headers.get("Content-Length", "0") or "0")
                    body = self.rfile.read(length).decode("utf-8", errors="ignore").strip()
                    token = body or (parse_qs(p.query).get("token") or [""])[0]
                    if not token:
                        return self._send(400, "Missing token")
                    print(f"[HTTP] ACTION:{token}")
                    handle_action(token)
                    return self._send(200, "OK")
                return self._send(404, "Not Found")
            except Exception as e:
                return self._send(500, f"Error: {e}")

    return Handler


def start_http_server(host: str, port: int):
    Handler = make_http_handler()
    server = HTTPServer((host, port), Handler)
    th = threading.Thread(target=server.serve_forever, daemon=True)
    th.start()
    print(f"HTTP control server on http://{host}:{port}  (endpoints: /health, /action?token=NAME)")
    return server



def pick_port() -> str | None:
    ports = list(list_ports.comports())
    if not ports:
        return None
    # Prefer ports with known hints
    for p in ports:
        desc = (p.description or "") + " " + (p.manufacturer or "")
        if any(h.lower() in desc.lower() for h in AUTO_PORT_HINTS):
            return p.device
    return ports[0].device


def main():
    parser = argparse.ArgumentParser(description="Listen to Arduino ACTION:<APP> over serial and launch apps/URLs")
    parser.add_argument("--port", help="COM port (e.g., COM9). If omitted, auto-detect.")
    parser.add_argument("--baud", type=int, default=115200, help="Baud rate (default 115200)")
    parser.add_argument("--config", help="Path to JSON config (overrides/extends apps & aliases)")
    parser.add_argument("--http", nargs="?", const="127.0.0.1:8088", help="Start HTTP control server on host:port (default 127.0.0.1:8088)")
    parser.add_argument("--no-serial", action="store_true", help="Run without serial listening (HTTP-only mode)")
    args = parser.parse_args()

    # Load optional config
    load_config(args.config)

    # Start optional HTTP server
    if args.http:
        try:
            host, port_str = args.http.split(":", 1)
            http_port = int(port_str)
        except Exception:
            host, http_port = "127.0.0.1", 8088
        start_http_server(host, http_port)

    # If HTTP-only mode, skip serial setup entirely
    if args.no_serial:
        print("Running in HTTP-only mode (no serial). Press Ctrl+C to exit.")
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            print("Exiting…")
            return

    port = args.port or pick_port()
    if not port:
        if args.http:
            print("No serial ports found. Continuing in HTTP-only mode. Press Ctrl+C to exit.")
            try:
                while True:
                    time.sleep(3600)
            except KeyboardInterrupt:
                print("Exiting…")
                return
        else:
            print("No serial ports found. Please specify --port COMx")
            sys.exit(1)

    print(f"Listening on {port} @ {args.baud}… Press Ctrl+C to exit")
    if HAS_AUDIO:
        init_audio_endpoint()
        if volume_iface is None:
            print("Warning: Could not init audio endpoint. Volume control disabled.")
    else:
        print("Tip: Install audio deps for volume control: pip install pycaw comtypes")
    if not HAS_BRIGHTNESS:
        print("Tip: Install brightness control: pip install screen-brightness-control")
    try:
        while True:
            try:
                # If port was not specified and device may have moved, re-pick
                if args.port is None:
                    candidate = pick_port()
                    if candidate and candidate != port:
                        print(f"Port changed: {port} -> {candidate}")
                        port = candidate
                # Try to open serial port
                with serial.Serial(port=port, baudrate=args.baud, timeout=1) as ser:
                    # Give board a moment after opening
                    time.sleep(1.0)
                    while True:
                        try:
                            line = ser.readline().decode(errors="ignore").strip()
                            if not line:
                                continue
                            print(f"<- {line}")
                            if line.startswith("ACTION:"):
                                token = line.split(":", 1)[1].strip()
                                handle_action(token)
                            else:
                                # Try to handle system control commands
                                if not handle_system_command(line):
                                    print(f"Unhandled input: {line}")
                        except KeyboardInterrupt:
                            raise
                        except Exception as e:
                            print(f"Error: {e}")
            except serial.SerialException as se:
                msg = str(se).lower()
                # Access denied or busy port hints (English/French)
                if "denied" in msg or "refus" in msg or "winerror(5" in msg or "permission" in msg:
                    print("Serial port busy or access denied. Close any Serial Monitor (Arduino IDE/VS Code/other) and try again.")
                else:
                    print(f"Serial error: {se}")
                # Short backoff before retrying; re-detect port if auto mode
                time.sleep(2.0)
                if args.port is None:
                    np = pick_port()
                    if np and np != port:
                        print(f"Detected new port: {np}")
                        port = np
                continue
            except KeyboardInterrupt:
                raise
    except KeyboardInterrupt:
        print("Exiting…")


if __name__ == "__main__":
    main()
