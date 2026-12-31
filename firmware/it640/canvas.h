/* What the display shows, in three shades, and how to get there in short refreshes ("pulses", pulse_lut.h).
   No Arduino code in here, so the PC test runs it.

   Two layers: the drawing (1 bit per pixel) and the user interface (2 bits), which covers the toolbar and an open panel.
   The eraser's ring lies on top, in inverted color.

   Every pixel has a level = pulses toward black minus pulses toward white since the last full refresh. White is level 0, gray
   GRAY_PULSES, black BLACK_PULSES. A pulse moves a pixel one level, and only pixels that have to change are driven. So a pixel
   never gets more than BLACK_PULSES more pulses in one direction than in the other. Gray is always reached from white,
   because a few pulses back from black give another gray: a black pixel that shall become gray goes to white first. */
#pragma once
#include <stdint.h>
#include <string.h>
#ifndef DMAMEM
#define DMAMEM                                // the Teensy's second memory bank, not cleared at startup
#endif

const int CW = 920, CH = 680, STRIDE = CW / 8, TILE = 8, TX = CW / TILE, TY = CH / TILE;
const int GRAY_PULSES = 2, BLACK_PULSES = 8;  // the level has 4 bits: at most 8
const int TOOLBAR_H = 72;                     // multiple of 8
const int RING_R = 12;                        // eraser radius in pixels of 0.128 mm: 3 mm across
enum Shade : uint8_t { WHITE = 0, GRAY = 1, BLACK = 2 };

struct Rect {                                 // x1, y1 are just outside
  int x0 = CW, y0 = CH, x1 = 0, y1 = 0;
  bool empty() const { return x1 <= x0 || y1 <= y0; }
  bool has(int x, int y) const { return x >= x0 && x < x1 && y >= y0 && y < y1; }
  void add(int ax0, int ay0, int ax1, int ay1) { if (ax0 < x0) x0 = ax0; if (ay0 < y0) y0 = ay0; if (ax1 > x1) x1 = ax1; if (ay1 > y1) y1 = ay1; }
  void add(const Rect &r) { if (!r.empty()) add(r.x0, r.y0, r.x1, r.y1); }
  int area() const { return empty() ? 0 : (x1 - x0) * (y1 - y0); }
};

DMAMEM static uint8_t levels[CW / 2 * CH];    // 0..8: the level. 9..15: level 1..7 on the way down to white, to become gray
DMAMEM static uint8_t uiPixels[CW / 4 * CH];  // Shade, leftmost pixel in the top bits

class Canvas {
public:
  uint8_t ink[STRIDE * CH];                   // the drawing, 1 = black, leftmost pixel in the top bit
  bool upsideDown = false;                    // the display is mounted rotated by 180 degrees

  void begin() {
    memset(levels, 0, sizeof(levels)); memset(uiPixels, 0, sizeof(uiPixels)); memset(ink, 0, sizeof(ink)); memset(flags, 0, sizeof(flags));
    for (int s = 0; s < 3; s++) for (int n = 0; n < 16; n++) step[s][n] = makeStep((Shade)s, n);
    for (int b = 0; b < 256; b++) {
      expand[b] = 0;
      for (int i = 0; i < 8; i++) if (b & 0x80 >> i) expand[b] |= BLACK << (14 - 2 * i);
      swap2[b] = b >> 6 | (b >> 2 & 0x0C) | (b << 2 & 0x30) | b << 6;
    }
  }
  bool active() const { return nActive > 0; }
  void touch(const Rect &r) {                 // something in here may have changed
    for (int ty = lim(r.y0, CH) / TILE; ty * TILE < lim(r.y1, CH); ty++) for (int tx = lim(r.x0, CW) / TILE; tx * TILE < lim(r.x1, CW); tx++) mark(tx, ty);
  }

  // ---- drawing ----
  bool setInk(int x, int y, bool on) {        // true if it changed
    if (x < 0 || y < TOOLBAR_H || x >= CW || y >= CH) return false;
    uint8_t &b = ink[y * STRIDE + x / 8], bit = 0x80 >> (x & 7);
    if (!(b & bit) == !on) return false;
    b ^= bit; mark(x / TILE, y / TILE); return true;
  }
  // ---- user interface ----
  void setUi(int x, int y, Shade s) {
    uint8_t &b = uiPixels[y * (CW / 4) + x / 4]; int sh = 6 - 2 * (x & 3);
    if ((b >> sh & 3) == s) return;
    b = (b & ~(3 << sh)) | s << sh; mark(x / TILE, y / TILE);
  }
  void setPanel(const Rect &r) { touch(panel); panel = r; touch(panel); }   // multiples of 8; an empty one closes it
  bool panelOpen() const { return !panel.empty(); }
  void setRing(bool on, int x = 0, int y = 0) {
    if (on == ringOn && (!on || (x == ringX && y == ringY))) return;
    if (ringOn) touch(ringBox());
    ringOn = on; ringX = x; ringY = y;
    if (ringOn) touch(ringBox());
  }

  Shade shade(int x, int y) const { return (Shade)(targets(x / TILE, y) >> (14 - 2 * (x & 7)) & 3); }   // wanted there
  int level(int x, int y) const { int n = levels[(y * CW + x) / 2] >> (x & 1 ? 0 : 4) & 15; return n > 8 ? n - 8 : n; }

  // ---- output ----
  /* Sends the next pulse to out: window(x0, y0, x1, y1) and then row(bytes, n) for each of its rows, in display coordinates.
     2 bits per pixel: 0 leave alone, 1 toward white, 2 toward black. False if nothing has to be driven. `driven` is the area
     with driven pixels. */
  template <class Out> bool pulse(Out &out, Rect &driven) {
    bool any = false; driven = Rect();
    Rect w; int need = 0;                     // tiles; need = tiles inside that must be sent
    for (int ty = 0; ty <= TY; ty++) {
      int a = TX, b = 0;
      if (ty < TY) for (int tx = 0; tx < TX; tx++) if (flags[ty][tx]) { if (tx < a) a = tx; b = tx + 1; }
      Rect joined = w; if (b > a) joined.add(a, ty, b, ty + 1);
      // keep one window as long as it does not send much more than two would
      if (b > a && !w.empty() && joined.area() <= need + (b - a) + 60) { w = joined; need += b - a; continue; }
      if (b <= a && !w.empty() && ty < TY && ty - w.y1 < 2) continue;
      if (!w.empty()) any |= sendWindow(out, w, driven);
      w = Rect(); need = 0;
      if (b > a) { w.add(a, ty, b, ty + 1); need = b - a; }
    }
    return any;
  }
  // The whole picture for the display's own full refresh: 2 bits per pixel, 0 black, 3 white. Gray comes afterwards, in pulses.
  template <class Out> void full(Out &out) {
    out.window(0, 0, CW, CH);
    memset(flags, 0, sizeof(flags)); nActive = 0;
    for (int n = 0; n < CH; n++) {
      const int y = upsideDown ? CH - 1 - n : n;
      for (int tx = 0; tx < TX; tx++) {
        const uint16_t t = targets(tx, y); uint16_t px = 0; uint8_t *lv = levels + (y * CW + tx * TILE) / 2;
        for (int i = 0; i < 8; i++) {
          const int s = t >> (14 - 2 * i) & 3;
          px = px << 2 | (s == BLACK ? 0 : 3);
          put4(lv, i, s == BLACK ? BLACK_PULSES : 0);
          if (s == GRAY) mark(tx, y / TILE);
        }
        store(tx, px);
      }
      out.row(line, sizeof(line));
    }
  }

private:
  enum { ACTIVE = 1, SENT = 2 };              // tile has pixels to move; tile has driven pixels in the controller's memory
  uint8_t flags[TY][TX]; int nActive = 0;
  uint8_t step[3][16];                        // code << 4 | next level
  uint16_t expand[256]; uint8_t swap2[256], line[CW / 4];
  Rect panel; bool ringOn = false; int ringX = 0, ringY = 0;

  static int lim(int v, int hi) { return v < 0 ? 0 : v > hi ? hi : v; }
  void mark(int tx, int ty) { uint8_t &f = flags[ty][tx]; if (!(f & ACTIVE)) { f |= ACTIVE; nActive++; } }
  static void put4(uint8_t *lv, int i, int v) { uint8_t &b = lv[i / 2]; b = i & 1 ? (b & 0xF0) | v : (b & 0x0F) | v << 4; }
  Rect ringBox() const { Rect r; r.add(ringX - RING_R, ringY - RING_R, ringX + RING_R + 1, ringY + RING_R + 1); return r; }

  static uint8_t makeStep(Shade s, int n) {
    const bool toGray = n > 8; const int l = toGray ? n - 8 : n;
    const int hold = n, up = 0x20 | (l + 1), down = 0x10 | (l - 1);
    if (s == BLACK) return l < BLACK_PULSES ? up : hold;
    if (s == WHITE) return l > 0 ? down : hold;
    if (!toGray && l <= GRAY_PULSES) return l < GRAY_PULSES ? up : hold;
    return l > 1 ? 0x10 | (8 + l - 1) : 0x10;
  }
  uint16_t targets(int tx, int y) const {     // Shades of the 8 pixels of a tile in row y
    const int x = tx * TILE; uint16_t t;
    if (y < TOOLBAR_H || panel.has(x, y)) { const uint8_t *u = uiPixels + y * (CW / 4) + tx * 2; t = u[0] << 8 | u[1]; }
    else t = expand[ink[y * STRIDE + tx]];
    const int dy = y - ringY;
    if (ringOn && dy >= -RING_R && dy <= RING_R && x + 7 >= ringX - RING_R && x <= ringX + RING_R) for (int i = 0; i < 8; i++) {
      const int dx = x + i - ringX, d = dx * dx + dy * dy, sh = 14 - 2 * i;
      if (d > RING_R * RING_R + RING_R || d <= (RING_R - 2) * (RING_R - 2) + RING_R - 2) continue;
      t = (t & ~(3 << sh)) | ((t >> sh & 3) == WHITE ? GRAY : WHITE) << sh;
    }
    return t;
  }
  void store(int tx, uint16_t px) {           // into the output line, turned if the display is
    if (upsideDown) { line[2 * (TX - 1 - tx)] = swap2[px & 255]; line[2 * (TX - 1 - tx) + 1] = swap2[px >> 8]; }
    else { line[2 * tx] = px >> 8; line[2 * tx + 1] = px & 255; }
  }
  template <class Out> bool sendWindow(Out &out, const Rect &w, Rect &driven) {
    bool any = false;
    const int first = upsideDown ? TX - w.x1 : w.x0, n = w.x1 - w.x0;
    out.window(first * TILE, (upsideDown ? TY - w.y1 : w.y0) * TILE, (first + n) * TILE, (upsideDown ? TY - w.y0 : w.y1) * TILE);
    for (int k = 0; k < w.y1 - w.y0; k++) {
      const int ty = upsideDown ? w.y1 - 1 - k : w.y0 + k;
      uint8_t more[TX] = {0}, drove[TX] = {0};
      for (int r = 0; r < TILE; r++) {
        const int y = ty * TILE + (upsideDown ? TILE - 1 - r : r);
        for (int tx = w.x0; tx < w.x1; tx++) {
          uint16_t px = 0;
          if (flags[ty][tx] & ACTIVE) {
            const uint16_t t = targets(tx, y); uint8_t *lv = levels + (y * CW + tx * TILE) / 2;
            for (int i = 0; i < 8; i++) {
              const uint8_t *st = step[t >> (14 - 2 * i) & 3];
              const uint8_t s = st[lv[i / 2] >> (i & 1 ? 0 : 4) & 15];
              px = px << 2 | s >> 4;
              if (s >> 4) { put4(lv, i, s & 15); more[tx] |= st[s & 15] >> 4; }
            }
            drove[tx] |= px != 0;
          }
          store(tx, px);
        }
        out.row(line + first * 2, n * 2);
      }
      for (int tx = w.x0; tx < w.x1; tx++) {
        uint8_t &f = flags[ty][tx];
        if (f & ACTIVE && !more[tx]) nActive--;
        f = (more[tx] ? ACTIVE : 0) | (drove[tx] ? SENT : 0);
        if (drove[tx]) { any = true; const int dx = upsideDown ? TX - 1 - tx : tx, dy = upsideDown ? TY - 1 - ty : ty; driven.add(dx * TILE, dy * TILE, (dx + 1) * TILE, (dy + 1) * TILE); }
      }
    }
    return any;
  }
};
