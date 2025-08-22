#pragma once
#include <stdint.h>
#include <pgmspace.h>
#include "icons_common.h"
#include "discord_icon_data.h"

extern const uint16_t discord_icon_64x64[] PROGMEM;

inline void drawDiscordIconReal(TFT_eSPI &tft, int x, int y, int size) {
  drawRgb565Icon(tft, discord_icon_64x64, 64, 64, x, y, size);
}
