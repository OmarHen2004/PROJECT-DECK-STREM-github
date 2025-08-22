#pragma once
#include <stdint.h>
#include <pgmspace.h>
#include "icons_common.h"
#include "chrome_icon_data.h"

extern const uint16_t chrome_icon_64x64[] PROGMEM;
#define CHROME_ICON_64 1

inline void drawChromeIconReal(TFT_eSPI &tft, int x, int y, int size) {
  drawRgb565Icon(tft, chrome_icon_64x64, 64, 64, x, y, size);
}
