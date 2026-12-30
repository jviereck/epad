// Pen position from the SIGNED signals of all coils, for NT emr_flat boards laid edge to edge.
// x runs along a board towards its connector (the display's ribbon side), y from board 1 to board NT; origin = middle of the sensor. mm.
// Geometry matches hardware/flat_layout.py. Pure math, also tested on a PC (firmware/test).
#pragma once
#include <math.h>
#ifndef NT
#define NT 1                                       // sensor boards connected: 1, 2 or 3
#endif
static const int NCB = 10, NC = NT * NCB;          // coils, in connector order X1 X2 X3 Y1 Y2 Y3 X4 X5 X6 X7
static const float TILE = 44.2f, TURN_P = 0.56f;
struct Rect { float cx, cy, w, l; };
static inline Rect coilRect(int k) {
  static const signed char ID[NCB] = {0, 1, 2, -1, -2, -3, 3, 4, 5, 6};
  const float H = 21.29f, E = 50, PX = 12.61f, HX = 12.169f, YT = H - 4.8f, HY = (YT + 3) / 2, PY = YT - HY;
  float oy = (k / NCB - (NT - 1) * 0.5f) * TILE; int i = ID[k % NCB];
  if (i >= 0) return Rect{(i - 3) * PX, oy, HX, H - (i & 1 ? 2.4f : 0.0f)};
  int s = -i; float l = -E + 2.4f * s, r = E - 0.1f - 2.8f * s;
  return Rect{(l + r) / 2, oy + (s - 2) * PY, (r - l) / 2, HY};
}
// Vertical field of a rectangle +-w by +-l at offset (u, v), height h: closed form, arbitrary units.
static inline float rectBz(float u, float v, float h, float w, float l) {
  float s = 0;
  for (int i = 0; i < 2; i++) for (int j = 0; j < 2; j++) {
    float a = i ? w - u : w + u, b = j ? l - v : l + v, r = sqrtf(a * a + b * b + h * h);
    s += a * b / r * (1 / (a * a + h * h) + 1 / (b * b + h * h));
  }
  return s;
}
static inline float coilBz(int k, const float *p) {
  Rect c = coilRect(k); float s = 0;
  for (int t = 0; t < 4; t++) s += rectBz(p[0] - c.cx, p[1] - c.cy, p[2], c.w - t * TURN_P, c.l - t * TURN_P);
  return s;
}
struct Fix { float x, y, h, err; bool ok; };       // err = rms misfit relative to the strongest coil
// V[k] = signed signal of coil k while ONE coil sends, so V = A * field(k); A is solved for.
static inline float misfit(const float *V, const float *p, float &A, float *m) {
  float mv = 0, mm = 0, e = 0;
  for (int k = 0; k < NC; k++) { m[k] = coilBz(k, p); mv += m[k] * V[k]; mm += m[k] * m[k]; }
  A = mv / mm; if (A < 0) A = 0;
  for (int k = 0; k < NC; k++) { float d = V[k] - A * m[k]; e += d * d; }
  return e;
}
static inline Fix fitPen(const float *V, float x0 = NAN, float y0 = NAN, float h0 = 10) {
  const float LX = 50, LY = NT * TILE * 0.5f + 4;
  float m[NC], q[NC], A = 0, vmax = 1e-9f; for (int k = 0; k < NC; k++) vmax = fmaxf(vmax, fabsf(V[k]));
  float p[3] = {x0, y0, h0};
  if (isnan(x0) || isnan(y0)) { float b = 1e30f;
    for (float x = -45; x <= 45; x += 6) for (float y = -LY + 3; y <= LY - 3; y += 6) {
      float s[3] = {x, y, 11}, e = misfit(V, s, A, m); if (e < b) { b = e; p[0] = x; p[1] = y; p[2] = 11; } } }
  float best = misfit(V, p, A, m), lam = 1e-3f;
  for (int it = 0; it < 15; it++) {
    float J[3][NC], N[3][4], mm = 1e-20f; for (int k = 0; k < NC; k++) mm += m[k] * m[k];
    for (int a = 0; a < 3; a++) {
      float s[3] = {p[0], p[1], p[2]}, dot = 0; s[a] += 0.05f;
      for (int k = 0; k < NC; k++) { J[a][k] = A * (coilBz(k, s) - m[k]) / 0.05f; dot += J[a][k] * m[k]; }
      for (int k = 0; k < NC; k++) J[a][k] -= dot / mm * m[k];     // amplitude is free: project it out
    }
    for (int a = 0; a < 3; a++) { for (int b = 0; b < 3; b++) { N[a][b] = 0; for (int k = 0; k < NC; k++) N[a][b] += J[a][k] * J[b][k]; }
      N[a][3] = 0; for (int k = 0; k < NC; k++) N[a][3] += J[a][k] * (V[k] - A * m[k]); N[a][a] = N[a][a] * (1 + lam) + 1e-12f * vmax * vmax; }
    for (int a = 0; a < 3; a++) for (int b = a + 1; b < 3; b++) { float f = N[b][a] / N[a][a]; for (int c = a; c < 4; c++) N[b][c] -= f * N[a][c]; }
    float d[3], t[3]; for (int a = 2; a >= 0; a--) { d[a] = N[a][3]; for (int b = a + 1; b < 3; b++) d[a] -= N[a][b] * d[b]; d[a] /= N[a][a]; }
    for (int a = 0; a < 3; a++) t[a] = p[a] + fmaxf(-3, fminf(3, d[a]));
    t[0] = fmaxf(-LX, fminf(LX, t[0])); t[1] = fmaxf(-LY, fminf(LY, t[1])); t[2] = fmaxf(3, fminf(30, t[2]));
    float An, e = misfit(V, t, An, q);
    if (e < best) { float mv = fabsf(t[0] - p[0]) + fabsf(t[1] - p[1]); for (int a = 0; a < 3; a++) p[a] = t[a];
      best = e; A = An; for (int k = 0; k < NC; k++) m[k] = q[k]; lam *= 0.2f; if (mv < 0.002f) break; }
    else { lam *= 8; if (lam > 1e5f) break; }
  }
  Fix f = {p[0], p[1], p[2], sqrtf(best / NC) / vmax, true};
  f.ok = f.err < 0.05f && fabsf(f.x) < LX - 0.1f && fabsf(f.y) < LY - 0.1f;
  return f;
}
