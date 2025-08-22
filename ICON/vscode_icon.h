#pragma once
#include <stdint.h>
#include <pgmspace.h>
#include "icons_common.h"
#include "vscode_icon_data.h"

extern const uint16_t vscode_icon_64x64[] PROGMEM;

inline void drawVSCodeIconReal(TFT_eSPI &tft, int x, int y, int size) {
  drawRgb565Icon(tft, vscode_icon_64x64, 64, 64, x, y, size);
}
