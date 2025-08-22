#pragma once
#include <stdint.h>
#include <pgmspace.h>
#include "icons_common.h"
#include "camera_icon_data.h"

extern const uint16_t camera_icon_64x64[] PROGMEM;

inline void drawCameraIconReal(TFT_eSPI &tft, int x, int y, int size) {
  drawRgb565Icon(tft, camera_icon_64x64, 64, 64, x, y, size);
}
