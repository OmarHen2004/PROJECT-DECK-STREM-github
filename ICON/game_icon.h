#pragma once
#include <stdint.h>
#include <pgmspace.h>
#include "icons_common.h"
#include "game_icon_data.h"

extern const uint16_t game_icon_64x64[] PROGMEM;

inline void drawGameIconReal(TFT_eSPI &tft, int x, int y, int size) {
  drawRgb565Icon(tft, game_icon_64x64, 64, 64, x, y, size);
}
