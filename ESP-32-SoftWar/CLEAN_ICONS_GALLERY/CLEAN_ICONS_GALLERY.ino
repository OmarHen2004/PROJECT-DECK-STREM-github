/*
 * معرض الأيقونات الكامل - ESP32 TFT - إصدار نظيف
 * Complete Icons Gallery - ESP32 TFT - Clean Version
 * 
 * ملف واحد شامل يحتوي على 12 أيقونة حقيقية احترافية
 * Single comprehensive file containing 12 real professional icons
 * 
 * المكونات المطلوبة | Required Components:
 * - ESP32
 * - TFT LCD 320×240 RGB
 * - XPT2046 Touch Controller
 */

#include <TFT_eSPI.h>
#include <XPT2046_Touchscreen.h>
#include "../../ICON/chrome_icon.h"
#include "../../ICON/arduino_icon.h"
#include "../../ICON/whatsapp_icon.h"
#include "../../ICON/youtube_icon.h"
#include "../../ICON/instagram_icon.h"
#include "../../ICON/vscode_icon.h"
#include "../../ICON/github_icon.h"
#include "../../ICON/game_icon.h"
#include "../../ICON/performance_icon.h"
#include "../../ICON/spotify_icon.h"
#include "../../ICON/camera_icon.h"
#include "../../ICON/discord_icon.h"

// إعدادات اللمس | Touch Settings
#define T_CS_PIN   21
#define T_IRQ_PIN  5

// ===== إنكودر الدوران للصوت/السطوع | Rotary Encoder (Volume/Brightness) =====
// ملاحظة: استخدمنا أسماء دبابيس مختلفة (ENC_*) لتجنب التعارض
#define ENC_CLK 14
#define ENC_DT  13
#define ENC_SW  12

int encLastStateCLK = HIGH;
unsigned long encLastButtonPress = 0;
bool isMuted = false;
bool isOff = false;
int encoderMode = 0; // 0 = Volume, 1 = Brightness
TFT_eSPI tft = TFT_eSPI();

XPT2046_Touchscreen ts(T_CS_PIN, T_IRQ_PIN);

// متغيرات النظام | System Variables
int selectedIcon = -1;
unsigned long lastClickTime = 0;

// إعلان دالة الإنكودر | Encoder handler prototype
void handleEncoder();

// ========== أيقونة WhatsApp | WhatsApp Icon ==========
void drawWhatsAppIcon(TFT_eSPI &tft, int x, int y, int size) {
  drawWhatsAppIconReal(tft, x, y, size);
}

// ========== أيقونة Chrome | Chrome Icon ==========
void drawChromeIcon(TFT_eSPI &tft, int x, int y, int size) {
  drawChromeIconReal(tft, x, y, size);
}

// ========== أيقونة YouTube | YouTube Icon ==========
void drawYouTubeIcon(TFT_eSPI &tft, int x, int y, int size) {
  drawYouTubeIconReal(tft, x, y, size);
}

// ========== أيقونة Instagram | Instagram Icon ==========
void drawInstagramIcon(TFT_eSPI &tft, int x, int y, int size) {
  drawInstagramIconReal(tft, x, y, size);
}

// ========== أيقونة VS Code | VS Code Icon ==========
void drawVSCodeIcon(TFT_eSPI &tft, int x, int y, int size) {
  drawVSCodeIconReal(tft, x, y, size);
}

// ========== أيقونة GitHub | GitHub Icon ==========
void drawGitHubIcon(TFT_eSPI &tft, int x, int y, int size) {
  drawGitHubIconReal(tft, x, y, size);
}

// ========== أيقونة الألعاب | Games Icon ==========
void drawJeuxIcon(TFT_eSPI &tft, int x, int y, int size) {
  drawGameIconReal(tft, x, y, size);
}

// ========== أيقونة الأداء | Performance Icon ==========
void drawPerformanceIcon(TFT_eSPI &tft, int x, int y, int size) {
  drawPerformanceIconReal(tft, x, y, size);
}

// ========== أيقونة الموسيقى | Music Icon ==========
void drawMusicIcon(TFT_eSPI &tft, int x, int y, int size) {
  drawSpotifyIconReal(tft, x, y, size);
}

// ========== أيقونة الكاميرا | Camera Icon ==========
void drawCameraIcon(TFT_eSPI &tft, int x, int y, int size) {
  drawCameraIconReal(tft, x, y, size);
}
// ========== أيقونة Discord | Discord Icon ==========
void drawDiscordIcon(TFT_eSPI &tft, int x, int y, int size) {
  drawDiscordIconReal(tft, x, y, size);
}

// ========== أيقونة Arduino | Arduino Icon ==========
void drawArduinoIcon(TFT_eSPI &tft, int x, int y, int size) {
  drawArduinoIconReal(tft, x, y, size);
}

// تم حذف أيقونة الطقس بعد استبدالها بـ Discord

// ========== أيقونة القالب | Template Icon ==========
void drawTemplateIcon(TFT_eSPI &tft, int x, int y, int size) {
  // الخلفية البنية | Brown background
  uint16_t templateBrown = tft.color565(121, 85, 72);
  tft.fillRoundRect(x, y, size, size, size/8, templateBrown);
  
  // رمز الإضافة | Plus symbol
  int centerX = x + size/2;
  int centerY = y + size/2;
  int plusSize = size/3;
  
  // خط عمودي | Vertical line
  tft.fillRect(centerX - size/24, centerY - plusSize/2, size/12, plusSize, TFT_WHITE);
  
  // خط أفقي | Horizontal line
  tft.fillRect(centerX - plusSize/2, centerY - size/24, plusSize, size/12, TFT_WHITE);
  
  // إطار منقط | Dotted border
  for(int i = 0; i < 4; i++) {
    tft.fillCircle(centerX - plusSize/2 - size/16 + i*(plusSize + size/8)/3, 
                   centerY - plusSize/2 - size/16, size/48, TFT_WHITE);
    tft.fillCircle(centerX - plusSize/2 - size/16 + i*(plusSize + size/8)/3, 
                   centerY + plusSize/2 + size/16, size/48, TFT_WHITE);
  }
}

// ========== معلومات الأيقونات | Icon Information ==========
struct IconInfo {
  const char* name;
  void (*drawFunction)(TFT_eSPI&, int, int, int);
  uint16_t primaryColor;
};

IconInfo icons[] = {
  {"WhatsApp", drawWhatsAppIcon, 0x25D3},
  {"Chrome", drawChromeIcon, 0x4285},
  {"YouTube", drawYouTubeIcon, 0xF800},
  {"Instagram", drawInstagramIcon, 0xE130},
  {"VS Code", drawVSCodeIcon, 0x007A},
  {"GitHub", drawGitHubIcon, 0x1817},
  {"Games", drawJeuxIcon, 0x9C27},
  {"Performance", drawPerformanceIcon, 0xFF98},
  {"Music", drawMusicIcon, 0x1DB9},
  {"Camera", drawCameraIcon, 0x607D},
  {"Discord", drawDiscordIcon, 0x7289},
  {"Arduino", drawArduinoIcon, 0x0999}
};

const int numIcons = sizeof(icons) / sizeof(IconInfo);

// ========== الإعداد الأولي | Initial Setup ==========
void setup() {
  Serial.begin(115200);
  Serial.println("Starting Complete Icons Gallery...");
  Serial.println("بدء تشغيل معرض الأيقونات الكامل...");
  
  // إعداد الشاشة | Display setup
  tft.init();
  tft.setRotation(1); // أفقي | Landscape
  tft.fillScreen(TFT_BLACK);
  
  // إعداد اللمس | Touch setup
  delay(100);
  ts.begin();
  ts.setRotation(1);

  // تهيئة إنكودر الدوران | Init rotary encoder pins
  pinMode(ENC_CLK, INPUT_PULLUP);
  pinMode(ENC_DT,  INPUT_PULLUP);
  pinMode(ENC_SW,  INPUT_PULLUP);
  encLastStateCLK = digitalRead(ENC_CLK);
  
  // اختبار اللمس | Test touch
  Serial.print("Touch controller: ");
  Serial.println(ts.touched() ? "مكتشف | Detected" : "غير مكتشف | Not detected");
  
  // رسم الواجهة | Draw interface
  drawInterface();
  
  Serial.println("Complete Icons Gallery Ready!");
  Serial.println("معرض الأيقونات الكامل جاهز!");
}

// ========== الحلقة الرئيسية | Main Loop ==========
void loop() {
  handleTouch();
  handleEncoder();
  updateEffects();
  delay(50);
}

// ========== رسم الواجهة | Draw Interface ==========
void drawInterface() {
  // خلفية متدرجة | Gradient background
  drawGradientBackground();
  
  // شبكة الأيقونات 4×3 | 4×3 Icon grid
  drawIconGrid();
  
  // شريط المعلومات | Info bar
  drawInfoBar();
}

void drawGradientBackground() {
  // تدرج من الأزرق الداكن إلى الأسود | Dark blue to black gradient
  for (int y = 0; y < 240; y++) {
    uint8_t intensity = 40 - (y * 40 / 240);
    uint16_t color = tft.color565(0, 0, intensity);
    tft.drawFastHLine(0, y, 320, color);
  }
  
  // نجوم متلألئة | Twinkling stars
  for (int i = 0; i < 30; i++) {
    int x = random(0, 320);
    int y = random(0, 240);
    uint16_t brightness = random(0x2104, 0x8410);
    tft.fillCircle(x, y, 1, brightness);
  }
}

void drawIconGrid() {
  int iconSize = 65; // أيقونات أكبر | Bigger icons
  int cols = 4;
  int rows = 3;
  int spacingX = 320 / cols;
  int spacingY = 220 / rows; // استخدام كامل الشاشة | Use full screen
  int startX = (spacingX - iconSize) / 2;
  int startY = 15; // بداية أعلى | Start higher
  
  for (int i = 0; i < numIcons && i < 12; i++) {
    int col = i % cols;
    int row = i / cols;
    int x = startX + col * spacingX;
    int y = startY + row * spacingY;
    
    // ظل ناعم | Soft shadow
    drawSoftShadow(x, y, iconSize);
    
    // رسم الأيقونة | Draw icon
    icons[i].drawFunction(tft, x, y, iconSize);
    
    // إطار التحديد | Selection frame
    if (selectedIcon == i) {
      drawSelectionFrame(x, y, iconSize);
    }
    
    // إزالة عرض أسماء الأيقونات | Remove icon names display
    // drawIconLabel(x, y, iconSize, icons[i].name);
  }
}

void drawSoftShadow(int x, int y, int size) {
  // ظل متدرج | Gradient shadow
  for (int i = 0; i < 4; i++) {
    uint16_t shadowColor = tft.color565(i*2, i*2, i*4);
    tft.fillRoundRect(x + 1 + i, y + 1 + i, size - i, size - i, 8 - i, shadowColor);
  }
}

void drawSelectionFrame(int x, int y, int size) {
  // إطار ذهبي | Golden frame
  uint16_t frameColor = tft.color565(255, 215, 0);
  
  for (int i = 0; i < 2; i++) {
    tft.drawRoundRect(x - 2 + i, y - 2 + i, size + 4 - i*2, size + 4 - i*2, 10 - i, frameColor);
  }
  
  // زوايا مضيئة | Bright corners
  tft.fillCircle(x - 2, y - 2, 2, frameColor);
  tft.fillCircle(x + size + 2, y - 2, 2, frameColor);
  tft.fillCircle(x - 2, y + size + 2, 2, frameColor);
  tft.fillCircle(x + size + 2, y + size + 2, 2, frameColor);
}

void drawIconLabel(int x, int y, int size, const char* name) {
  // نص مع ظل | Text with shadow
  tft.setTextColor(0x2104); // ظل | Shadow
  tft.setTextSize(1);
  tft.setCursor(x + (size - strlen(name) * 6) / 2 + 1, y + size + 4 + 1);
  tft.print(name);
  
  tft.setTextColor(TFT_WHITE); // النص الأساسي | Main text
  tft.setCursor(x + (size - strlen(name) * 6) / 2, y + size + 4);
  tft.print(name);
}

void drawInfoBar() {
  // إزالة شريط المعلومات السفلي | Remove bottom info bar
  // لا نحتاج شريط معلومات في الأسفل | No need for bottom info bar
}

// ========== التعامل مع اللمس | Touch Handling ==========
void handleTouch() {
  if (ts.touched()) {
    TS_Point p = ts.getPoint();
    
    // تحويل الإحداثيات | Convert coordinates
    int x = map(p.x, 200, 3700, 0, 320);
    int y = map(p.y, 240, 3600, 0, 240);
    
    x = constrain(x, 0, 319);
    y = constrain(y, 0, 239);
    
    // تجنب اللمس المتكرر | Avoid repeated touches
    if (millis() - lastClickTime < 300) return;
    lastClickTime = millis();
    
    // فحص النقر على الأيقونات | Check icon clicks
    int clickedIcon = getClickedIcon(x, y);
    if (clickedIcon >= 0) {
      selectedIcon = clickedIcon;
      playSelectionAnimation(clickedIcon);
      drawInterface();
      
      Serial.print("أيقونة مختارة | Icon selected: ");
      Serial.println(icons[clickedIcon].name);
  // إرسال أمر إلى الحاسوب حسب الأيقونة | Send action command to PC
  sendIconAction(clickedIcon);
    }
  }
}

int getClickedIcon(int touchX, int touchY) {
  int iconSize = 65; // حجم أكبر | Bigger size
  int cols = 4;
  int rows = 3;
  int spacingX = 320 / cols;
  int spacingY = 220 / rows; // استخدام كامل الشاشة | Use full screen
  int startX = (spacingX - iconSize) / 2;
  int startY = 15; // بداية أعلى | Start higher
  
  for (int i = 0; i < numIcons && i < 12; i++) {
    int col = i % cols;
    int row = i / cols;
    int x = startX + col * spacingX;
    int y = startY + row * spacingY;
    
    if (touchX >= x && touchX <= x + iconSize &&
        touchY >= y && touchY <= y + iconSize) {
      return i;
    }
  }
  return -1;
}

void playSelectionAnimation(int iconIndex) {
  if (iconIndex < 0 || iconIndex >= numIcons) return;
  
  // حساب موقع الأيقونة | Calculate icon position
  int iconSize = 65; // حجم أكبر | Bigger size
  int cols = 4;
  int spacingX = 320 / cols;
  int spacingY = 220 / 3; // استخدام كامل الشاشة | Use full screen
  int startX = (spacingX - iconSize) / 2;
  int startY = 15; // بداية أعلى | Start higher
  
  int col = iconIndex % cols;
  int row = iconIndex / cols;
  int x = startX + col * spacingX;
  int y = startY + row * spacingY;
  
  // تأثير نبضة ذهبية | Golden pulse effect
  for (int pulse = 0; pulse < 3; pulse++) {
    for (int glow = 0; glow < 5; glow++) {
      uint16_t glowColor = tft.color565(255, 215 - glow*20, glow*40);
      tft.drawRoundRect(x - glow - 1, y - glow - 1, 
                        iconSize + (glow*2) + 2, iconSize + (glow*2) + 2, 
                        10 + glow, glowColor);
      delay(30);
    }
    
    for (int glow = 4; glow >= 0; glow--) {
      tft.drawRoundRect(x - glow - 1, y - glow - 1, 
                        iconSize + (glow*2) + 2, iconSize + (glow*2) + 2, 
                        10 + glow, 0x0020);
      delay(30);
    }
  }
}

void updateEffects() {
  // تأثيرات دورية | Periodic effects
  static unsigned long lastEffectTime = 0;
  
  if (millis() - lastEffectTime > 5000) { // كل 5 ثواني | Every 5 seconds
    if (selectedIcon >= 0) {
      // وميض للأيقونة المختارة | Blink for selected icon
      int iconSize = 65; // حجم أكبر | Bigger size
      int cols = 4;
      int spacingX = 320 / cols;
      int spacingY = 220 / 3; // استخدام كامل الشاشة | Use full screen
      int startX = (spacingX - iconSize) / 2;
      int startY = 15; // بداية أعلى | Start higher
      
      int col = selectedIcon % cols;
      int row = selectedIcon / cols;
      int x = startX + col * spacingX;
      int y = startY + row * spacingY;
      
      tft.drawRoundRect(x - 1, y - 1, iconSize + 2, iconSize + 2, 9, TFT_WHITE);
      delay(100);
      tft.drawRoundRect(x - 1, y - 1, iconSize + 2, iconSize + 2, 9, 0x0020);
    }
    
    lastEffectTime = millis();
  }
}

// ========== إنكودر الدوران للصوت/السطوع | Rotary Encoder Handling ==========
void handleEncoder() {
  int currentStateCLK = digitalRead(ENC_CLK);

  // دوران الإنكودر | Detect rotation on rising edge
  if (currentStateCLK != encLastStateCLK && currentStateCLK == HIGH) {
    if (encoderMode == 0) {
      // وضع الصوت | Volume mode
      if (digitalRead(ENC_DT) != currentStateCLK) Serial.println("VOLUME_UP");
      else Serial.println("VOLUME_DOWN");
    } else {
      // وضع السطوع | Brightness mode
      if (digitalRead(ENC_DT) != currentStateCLK) Serial.println("BRIGHTNESS_UP");
      else Serial.println("BRIGHTNESS_DOWN");
    }
  }
  encLastStateCLK = currentStateCLK;

  // زر الضغط القصير | Short press
  if (digitalRead(ENC_SW) == LOW) {
    if (millis() - encLastButtonPress > 300) {
      if (encoderMode == 0) {
        // وضع الصوت | Volume toggle mute
        isMuted = !isMuted;
        if (isMuted) Serial.println("MUTE_ON");
        else Serial.println("MUTE_OFF");
      } else {
        // وضع السطوع | Brightness on/off
        isOff = !isOff;
        if (isOff) Serial.println("OFF");
        else Serial.println("ON");
      }
      encLastButtonPress = millis();
    }
  }

  // ضغط مطوّل لتبديل الوضع | Long press to switch mode
  if (digitalRead(ENC_SW) == LOW && (millis() - encLastButtonPress > 2000)) {
    encoderMode = !encoderMode;
    if (encoderMode == 0) Serial.println("MODE: VOLUME");
    else Serial.println("MODE: BRIGHTNESS");
    delay(500); // تجنب التكرار | debounce long press
    encLastButtonPress = millis();
  }
}

// ========== إرسال أوامر التحكم للحاسوب عبر السيريال | Send Serial Action Commands to PC ==========
// هذه الدالة تطبع سطر نصي واحد يمكن لسكربت Python على الحاسوب قراءته
// ثم فتح رابط أو تشغيل برنامج بناءً على الأيقونة المضغوطة.
void sendIconAction(int iconIndex) {
  if (iconIndex < 0 || iconIndex >= numIcons) return;

  // نستخدم كلمات مفاتيح بسيطة بدون فراغات | Simple keywords (no spaces)
  const char* action = nullptr;
  switch(iconIndex) {
    case 0: action = "WHATSAPP"; break;
    case 1: action = "CHROME"; break;
    case 2: action = "YOUTUBE"; break;
    case 3: action = "INSTAGRAM"; break;
    case 4: action = "VSCODE"; break;
    case 5: action = "GITHUB"; break;
    case 6: action = "GAMES"; break;
    case 7: action = "PERFORMANCE"; break;
    case 8: action = "MUSIC"; break;
    case 9: action = "CAMERA"; break;
  case 10: action = "DISCORD"; break;
  case 11: action = "ARDUINO"; break;
    default: action = "UNKNOWN"; break;
  }

  // صيغة موحدة: ACTION:<KEYWORD>\n | Unified format
  Serial.print("ACTION:");
  Serial.println(action);
}

// ========== النهاية | End ==========
/*
 * إعدادات TFT_eSPI المطلوبة | Required TFT_eSPI Settings:
 * 
 * في User_Setup.h:
 * #define ILI9341_DRIVER
 * #define TFT_MISO 19
 * #define TFT_MOSI 23
 * #define TFT_SCLK 18
 * #define TFT_CS   15
 * #define TFT_DC    2
 * #define TFT_RST   4
 * #define SPI_FREQUENCY  40000000
 * 
 * توصيلات اللمس | Touch Connections:
 * T_CS  -> GPIO 21
 * T_IRQ -> GPIO 5
 * T_DIN -> GPIO 23 (shared with MOSI)
 * T_DO  -> GPIO 19 (shared with MISO)
 * T_CLK -> GPIO 18 (shared with SCLK)
 */
