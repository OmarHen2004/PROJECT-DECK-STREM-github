#pragma once
#include <stdint.h>
#include <pgmspace.h>

// Forward declare helper; implemented in .ino
class TFT_eSPI;

// Draw a 64x64 RGB565 icon stored in PROGMEM at (x,y) with optional scale
inline void drawRgb565Icon(TFT_eSPI &tft, const uint16_t *data, int w, int h, int x, int y, int size) {
  if (size <= 0) return;
  float scale = size / (float)w;
  for (int j = 0; j < h; ++j) {
    for (int i = 0; i < w; ++i) {
      uint16_t c = pgm_read_word(&data[j * w + i]);
      if (c == 0x0000) continue; // treat 0 as transparent
      int xx = x + (int)(i * scale);
      int yy = y + (int)(j * scale);
      int ps = (int)scale; if (ps < 1) ps = 1;
      if (ps == 1) tft.drawPixel(xx, yy, c);
      else tft.fillRect(xx, yy, ps, ps, c);
    }
  }
}
