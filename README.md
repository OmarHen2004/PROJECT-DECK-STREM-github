# ELGATO STREAM DECK MINI – دليل سريع (بالعربية)

هذا المشروع يعرض شبكة أيقونات 4×3 على شاشة TFT مع لمس (ESP32 + XPT2046) وعند الضغط يرسل أمرًا عبر السيريال ليُفتح البرنامج على ويندوز. يمكن أيضًا إضافة إنكودر للتحكم بالصوت/السطوع.

## 1) التوصيلات (Wiring)
### شاشة TFT 2.8" ILI9341 (TFT_eSPI)
- MISO → GPIO 19
- MOSI → GPIO 23
- SCLK → GPIO 18
- CS   → GPIO 15
- DC   → GPIO 2
- RST  → GPIO 4
- VCC  → 3.3V
- LED  → 3.3V
- GND  → GND

### اللمس XPT2046
- T_CS  → GPIO 21 (T_CS_PIN)
- T_IRQ → GPIO 5  (T_IRQ_PIN)
- T_DIN → GPIO 23 (مشترك مع MOSI)
- T_DO  → GPIO 19 (مشترك مع MISO)
- T_CLK → GPIO 18 (مشترك مع SCLK)

### إنكودر دوّار (اختياري)
- CLK → GPIO 14
- DT  → GPIO 13
- SW  → GPIO 12
- VCC → 3.3V
- GND → GND

## 2) إعداد مكتبة TFT_eSPI (User_Setup.h)
فعّل تعريف الشاشة والمخارج:
```
#define ILI9341_DRIVER
#define TFT_MISO 19
#define TFT_MOSI 23
#define TFT_SCLK 18
#define TFT_CS   15
#define TFT_DC    2
#define TFT_RST   4
// لمس XPT2046 (يُستخدم في الكود T_CS_PIN=21, T_IRQ_PIN=5)
```

## 3) Arduino IDE
- أضف حزمة لوحات ESP32
- ثبّت المكتبات: TFT_eSPI, XPT2046_Touchscreen
- افتح `CLEAN_ICONS_GALLERY\CLEAN_ICONS_GALLERY.ino`
- اختر اللوحة والمنفذ ثم Upload

ملاحظة المسارات: لأن `CLEAN_ICONS_GALLERY.ino` داخل مجلد فرعي، ملفات الأيقونات تُضمَّن هكذا: `#include "../chrome_icon.h"`. إن نقلتها لنفس المجلد استبدلها بـ `"chrome_icon.h"`.

## 4) مستمع ويندوز لتشغيل التطبيقات
أغلق Serial Monitor، ثم في PowerShell:
```powershell
cd "C:\Users\omarheni\Desktop\ESP-32\ELGATO STREAM DECK MINI"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install pyserial
python .\public\pc_listener.py --port COM9   # غيّر COM9 حسب منفذك
```
سيُفتح التطبيق المناسب عند لمس الأيقونة، أو موقع بديل إذا تعذّر التشغيل.

### تشغيل Arduino IDE المحدد لديك (بدون متجر)
لضمان فتح IDE المثبّت لديك فقط:
```powershell
$env:ARDUINO_EXE="C:\Program Files\Arduino IDE\Arduino IDE.exe"  # مسارك المفضّل
$env:PC_LISTENER_VERBOSE="1"                                      # عرض المحاولات
# اختياري للتشدد:
# $env:ARDUINO_DISABLE_PFN="1"   # تعطيل متجر Microsoft
# $env:ARDUINO_DISABLE_LNK="1"   # تعطيل اختصارات Start Menu
python .\public\pc_listener.py --port COM9
```
فلتر أمان: يمنع تشغيل مُثبتات تعريفات (dpinst/driver) عن طريق الخطأ.

## 5) ميزات الإنكودر (اختياري على ويندوز)
أوامر تُرسل عبر السيريال:
- الدوران (وضع الصوت): `VOLUME_UP` / `VOLUME_DOWN`
- الدوران (وضع السطوع): `BRIGHTNESS_UP` / `BRIGHTNESS_DOWN`
- ضغط قصير (الصوت): `MUTE_ON` / `MUTE_OFF`
- ضغط قصير (السطوع): `ON` / `OFF`
- ضغط مطوّل (>2ث): تبديل الوضع `MODE: VOLUME` / `MODE: BRIGHTNESS`

لجعل التحكم بالصوت/السطوع يعمل:
```powershell
pip install pycaw comtypes screen-brightness-control
```

## 6) حلول سريعة للمشاكل
- Access denied على COM: أغلق Arduino Serial Monitor أو أي برنامج ماسك للمنفذ.
- لم تُفتح IDE وظهر مُثبت تعريفات: استخدم ARDUINO_EXE كما بالأعلى.
- الأيقونات لا تظهر بشكل صحيح: تأكد من إعدادات TFT_eSPI ومقاس الأيقونة 64×64.
- PFN لمتجر WhatsApp/Arduino: السكربت يكتشف تلقائيًا، ويمكن تعطيله.

بالتوفيق! هذا الدليل المُختصر يغطّي الأساسيات خطوة بخطوة.
