/* The drawing and the pen: draws, erases, undo, and packing for the files. No Arduino code in here.
   Pen events that belong to the user interface (toolbar, open panel) go into a queue that ui.h reads. */
#pragma once
#include "history.h"

struct Touch { int16_t x, y; bool down; };

class Sketch {
public:
  Canvas canvas;
  bool wantFull = false;                      // a full refresh is due now
  bool needClean = false;                     // the drawing changed since the last full refresh
  bool penNear = false;

  void begin() { canvas.begin(); memset(before, 0, sizeof(before)); history.clear(); }

  // Every pen position, in display pixels. erase: the eraser button is held.
  void pen(int x, int y, bool tip, bool erase) {
    penNear = true;
    const bool inUi = canvas.panelOpen() || y < TOOLBAR_H;
    if (tip && owner == NOBODY) {
      owner = inUi ? UI : DRAWING;
      lastX = x; lastY = y; started = false;
    } else if (!tip) lift();
    canvas.setRing(erase && owner != UI && !inUi && x > -RING_R && x < CW + RING_R && y < CH + RING_R, x, y);
    if (owner == UI) { pushTouch(x, y, true); lastX = x; lastY = y; }
    if (owner != DRAWING || (started && x == lastX && y == lastY && erase == erasing)) return;
    if (erase) line(x, y, 3, [&](int cx, int cy) { erase3mm(cx, cy); });
    else line(x, y, 1, [&](int cx, int cy) { for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) set(cx + dx, cy + dy, true); });
    lastX = x; lastY = y; started = true; erasing = erase;
  }
  void penAway() { lift(); penNear = false; canvas.setRing(false); }

  bool popTouch(Touch &t) { if (tail == head) return false; t = touches[tail++ % QUEUE]; return true; }
  bool moreTouches() const { return head != tail; }

  // ---- history ----
  bool canUndo() const { return history.canUndo(); }
  bool canRedo() const { return history.canRedo(); }
  uint32_t undoBytes() const { return history.bytes(); }
  void undo() { changed(history.undo(before, canvas.ink)); }
  void redo() { changed(history.redo(before, canvas.ink)); }
  void clear() {
    memset(canvas.ink, 0, sizeof(canvas.ink));
    Rect all = wholePage(); history.record(before, canvas.ink, all);
    canvas.touch(all); wantFull = true;       // also removes all shadows
  }
  bool blank() const { for (uint32_t i = 0; i < sizeof(canvas.ink); i++) if (canvas.ink[i]) return false; return true; }

  // ---- files: "EPD1", width, height, packed size, checksum (16 bytes), then the packed drawing ----
  static const int HEADER = 16;
  template <class Put> void save(Put put) const {     // put(byte)
    uint32_t len = 0, sum = SUM0; auto get = [&](uint32_t i) { return canvas.ink[column(i)]; };
    pack(get, sizeof(canvas.ink), [&](uint8_t b) { len++; sum = (sum ^ b) * SUM1; });
    const uint32_t v[4] = {MAGIC, uint32_t(CW) | uint32_t(CH) << 16, len, sum};
    for (uint32_t w : v) for (int i = 0; i < 4; i++) put(uint8_t(w >> 8 * i));
    pack(get, sizeof(canvas.ink), put);
  }
  /* Loading needs no extra memory: between strokes `before` equals the drawing, so the file is unpacked there. The old drawing
     stays untouched until finishLoad(), so it can still be saved. next() gives a byte or -1. */
  template <class Next> bool startLoad(Next next) {
    uint32_t v[4]; bool ok = true;
    for (uint32_t &w : v) { w = 0; for (int i = 0; i < 4; i++) { int b = next(); if (b < 0) ok = false; w |= uint32_t(b & 255) << 8 * i; } }
    ok = ok && v[0] == MAGIC && v[1] == (uint32_t(CW) | uint32_t(CH) << 16);
    if (ok) {
      uint32_t left = v[2], sum = SUM0;
      memset(before, 0, sizeof(before));
      ok = unpack([&]() { if (!left) return -1; left--; int b = next(); sum = (sum ^ uint8_t(b)) * SUM1; return b; }, sizeof(before), [&](uint32_t i, uint8_t b) { before[column(i)] = b; });
      ok = ok && !left && sum == v[3];
    }
    if (!ok) cancelLoad();
    return ok;
  }
  void cancelLoad() { memcpy(before, canvas.ink, sizeof(before)); }
  void finishLoad() {                         // can be undone like a stroke
    for (uint32_t i = 0; i < sizeof(before); i++) { uint8_t b = before[i]; before[i] = canvas.ink[i]; canvas.ink[i] = b; }
    Rect all = wholePage(); history.record(before, canvas.ink, all);
    canvas.touch(all); wantFull = true;
  }

private:
  static const uint32_t MAGIC = 0x31445045, SUM0 = 2166136261u, SUM1 = 16777619u;
  static const uint32_t QUEUE = 64;
  enum Owner : uint8_t { NOBODY, DRAWING, UI };
  uint8_t before[STRIDE * CH];                // the drawing at the last lift of the pen
  History history;
  Rect stroke;                                // changed since then
  Owner owner = NOBODY; bool started = false, erasing = false; int lastX = 0, lastY = 0;
  Touch touches[QUEUE]; uint32_t head = 0, tail = 0;

  static uint32_t column(uint32_t i) { return i % CH * STRIDE + i / CH; }      // files go column by column, like the undo steps
  static Rect wholePage() { Rect r; r.add(0, 0, CW, CH); return r; }
  void changed(const Rect &r) { if (!r.empty()) { canvas.touch(r); needClean = true; } }
  void set(int x, int y, bool on) { if (canvas.setInk(x, y, on)) stroke.add(x, y, x + 1, y + 1); }
  void erase3mm(int cx, int cy) {
    for (int dy = -RING_R; dy <= RING_R; dy++) for (int dx = -RING_R; dx <= RING_R; dx++) if (dx * dx + dy * dy <= RING_R * RING_R + RING_R) set(cx + dx, cy + dy, false);
  }
  template <class Dot> void line(int x, int y, int every, Dot dot) {       // from the last position, a dot every few pixels
    const int dx = x - lastX, dy = y - lastY, ax = dx < 0 ? -dx : dx, ay = dy < 0 ? -dy : dy, len = ax > ay ? ax : ay, n = len ? (len + every - 1) / every : 1;
    auto part = [&](int d, int i) { const int v = 2 * d * i + (d < 0 ? -n : n); return v / (2 * n); };
    for (int i = started ? 1 : 0; i <= n; i++) dot(lastX + part(dx, i), lastY + part(dy, i));
  }
  void lift() {
    if (owner == UI) pushTouch(lastX, lastY, false);
    if (owner == DRAWING) { if (history.record(before, canvas.ink, stroke)) needClean = true; stroke = Rect(); }
    owner = NOBODY; started = false;
  }
  void pushTouch(int x, int y, bool down) {
    Touch t = {int16_t(x < 0 ? 0 : x >= CW ? CW - 1 : x), int16_t(y < 0 ? 0 : y >= CH ? CH - 1 : y), down};
    if (down && head - tail > 1 && touches[(head - 1) % QUEUE].down && touches[(head - 2) % QUEUE].down) { touches[(head - 1) % QUEUE] = t; return; }   // only the newest move
    if (head - tail < QUEUE) touches[head++ % QUEUE] = t;
  }
};
