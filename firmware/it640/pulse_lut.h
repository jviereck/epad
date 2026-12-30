/* A short refresh pattern ("pulse") for the SSD2677 display controller: 4 frames at 85 Hz, about 60 ms. One pulse moves a
   pixel only part of the way, so pixels can start at any pulse while earlier ones are still darkening. Not a manufacturer
   waveform. No Arduino code in here, so it can be checked on a PC.

   Table layout and values from SolarOS (https://github.com/nilseuropa/solar_os, src/drivers/epd_ssd2677_waveform.c,
   Copyright 2026 nilseuropa, Apache License 2.0), which took the transport from the FreeInk SDK
   (https://github.com/Free-Ink/freeink-sdk, MIT License). Rewritten here without the inverted variant. */
#pragma once
#include <stdint.h>
#include <string.h>

const int PULSE_LUT_BYTES = 535;

inline void pulseLut(uint8_t *lut, unsigned frames) {     // frames: 1..32
  static const uint8_t header[7] = {0x00, 0x78, 0x78, 0x78, 0x78, 0x2C, 0x08}, bits[6] = {4, 7, 6, 1, 0, 3};
  memset(lut, 0xFF, PULSE_LUT_BYTES);
  memcpy(lut, header, 7);
  uint8_t count = 0xFF;
  for (int i = 0; i < 6; i++) if (frames >> i & 1) count ^= 1 << bits[i];
  for (int g = 0; g < 8; g++) lut[7 + g * 11 + 1] = 0x7F;
  for (int t = 0; t < 6; t++) {                           // VCOM, pixel codes 00, 01, 10, 11, power
    uint8_t *g = lut + 7 + t * 88;
    g[0] = count;
    if (t == 0 || t == 1 || t == 4) g[1] = 0x7F;          // 00 and 11 follow VCOM: not driven
    if (t == 2) g[1] = g[2] = 0xD5;                       // 01: toward white
    if (t == 3) g[1] = g[2] = 0xBA;                       // 10: toward black
    g[9] = g[10] = 0xEF;
  }
}
