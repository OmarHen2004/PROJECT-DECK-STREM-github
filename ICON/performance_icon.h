#pragma once
#include <stdint.h>
#include <pgmspace.h>
#include "icons_common.h"
#include "performance_icon_data.h"

extern const uint16_t performance_icon_64x64[] PROGMEM;

inline void drawPerformanceIconReal(TFT_eSPI &tft, int x, int y, int size) {
  drawRgb565Icon(tft, performance_icon_64x64, 64, 64, x, y, size);
}
