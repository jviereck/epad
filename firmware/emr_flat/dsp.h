// Pure math, no hardware: also compiled and tested on a PC (firmware/test).
#pragma once
#include <math.h>
#include <stdint.h>
#include <stddef.h>
struct Tone { float re, im, freq; int lo, hi; };   // amplitude in ADC counts with phase; measured frequency in Hz; raw extremes

// Correlate n samples with a tone at f0. f0 may exceed fs/2: the reference folds to the same alias.
// Sampling starts at a fixed moment after the transmit burst, so the phase is repeatable from ping to ping.
static inline Tone toneMeasure(const volatile uint16_t *x, size_t n, float f0, float fs) {
  float mean = 0; int lo = 4095, hi = 0;
  for (size_t i = 0; i < n; i++) { int v = x[i]; mean += v; if (v < lo) lo = v; if (v > hi) hi = v; }
  mean /= n;
  const float w = 2.0f * (float)M_PI * (f0 / fs), cw = cosf(w), sw = sinf(w);
  float c = 1, s = 0, I[2] = {0, 0}, Q[2] = {0, 0};
  const size_t h = n / 2;
  for (size_t i = 0; i < 2 * h; i++) {
    float v = x[i] - mean; int k = i >= h;
    I[k] += v * c;  Q[k] -= v * s;
    float t = c * cw - s * sw;  s = s * cw + c * sw;  c = t;
  }
  float re = I[1] * I[0] + Q[1] * Q[0], im = Q[1] * I[0] - I[1] * Q[0];
  return Tone{(I[0] + I[1]) / h, (Q[0] + Q[1]) / h, f0 + atan2f(im, re) / (2.0f * (float)M_PI) * fs / h, lo, hi};
}
// Distance of f from the nearest multiple of fs/2, as a fraction of fs (0 = blind, 0.25 = best).
static inline float aliasMargin(float f, float fs) { float a = f / fs * 2.0f; return fabsf(a - roundf(a)) * 0.5f; }
