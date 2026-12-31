/* Undo and redo without copies of the picture, and the packed form of saved drawings. No Arduino code in here.

   A step stores only which pixels a pen stroke flipped, inside the rectangle it touched. Flipping them once more undoes it, and
   again redoes it, so one record serves both. The records are packed: most bytes are zero and only their count is kept.
   The bytes are taken column by column, because the 8 pixels of a byte stay the same or similar from row to row. All
   steps share one block of memory; if a new one does not fit, the oldest go. */
#pragma once
#include "canvas.h"

const int UNDO_STEPS = 10; const uint32_t UNDO_BYTES = 40 * 1024;

// ---- packing: (number of zero bytes) (n << 1 | same) (n bytes, or one byte that is repeated n times) ... ----
template <class Get, class Put> void pack(Get get, uint32_t size, Put put) {
  auto num = [&](uint32_t v) { for (; v > 127; v >>= 7) put(uint8_t(v | 128)); put(uint8_t(v)); };
  for (uint32_t i = 0; i < size;) {
    uint32_t z = i; while (z < size && !get(z)) z++;
    num(z - i); i = z;
    if (i == size) return;
    const uint8_t v = get(i); uint32_t e = i + 1; while (e < size && get(e) == v) e++;
    if (e - i >= 4) { num((e - i) << 1 | 1); put(v); i = e; continue; }
    for (e = i; e < size; e++) {              // up to two zeros or a run of four
      if (!get(e) && (e + 1 == size || !get(e + 1))) break;
      if (e > i && e + 3 < size && get(e) == get(e + 1) && get(e) == get(e + 2) && get(e) == get(e + 3)) break;
    }
    num((e - i) << 1); for (; i < e; i++) put(get(i));
  }
}
// next() gives a byte or -1 at the end; out(i, byte) gets the bytes that are not zero. False if the data is damaged.
template <class Next, class Out> bool unpack(Next next, uint32_t size, Out out) {
  bool ok = true;
  auto num = [&]() { uint32_t v = 0; for (int s = 0; s < 32; s += 7) { int b = next(); if (b < 0) break; v |= uint32_t(b & 127) << s; if (b < 128) return v; } ok = false; return uint32_t(0); };
  for (uint32_t i = 0; i < size;) {
    const uint32_t z = num(); if (!ok || z > size - i) return false;
    i += z; if (i == size) return true;
    const uint32_t c = num(), n = c >> 1; if (!ok || !n || n > size - i) return false;
    int b = 0;
    for (uint32_t k = 0; k < n; k++, i++) { if (!k || !(c & 1)) b = next(); if (b < 0) return false; if (b) out(i, uint8_t(b)); }
  }
  return true;
}

class History {
public:
  void clear() { n = at = 0; }
  bool canUndo() const { return at > 0; }
  bool canRedo() const { return at < n; }
  uint32_t bytes() const { return n ? steps[n - 1].off + steps[n - 1].len : 0; }

  // Records what changed inside box between before and now, then makes them equal there. False if nothing changed.
  bool record(uint8_t *before, const uint8_t *now, Rect box) {
    if (box.x0 < 0) box.x0 = 0; if (box.y0 < 0) box.y0 = 0; if (box.x1 > CW) box.x1 = CW; if (box.y1 > CH) box.y1 = CH;
    if (box.empty()) return false;
    Step s; s.x = box.x0 / 8; s.w = (box.x1 + 7) / 8 - s.x; s.y = box.y0; s.h = box.y1 - box.y0;
    auto diff = [&](uint32_t i) { const uint32_t p = s.pos(i); return uint8_t(before[p] ^ now[p]); };
    bool any = false; for (uint32_t i = 0; i < s.size() && !any; i++) any = diff(i);
    if (!any) return false;
    s.len = 0; pack(diff, s.size(), [&](uint8_t) { s.len++; });
    n = at;                                   // a new step ends the steps that could be redone
    if (s.len > UNDO_BYTES) clear();          // too large to undo, and older steps do not fit it any more
    else {
      while (n && (n == UNDO_STEPS || bytes() + s.len > UNDO_BYTES)) dropOldest();
      s.off = bytes(); uint8_t *p = pool + s.off;
      pack(diff, s.size(), [&](uint8_t b) { *p++ = b; });
      steps[n++] = s; at = n;
    }
    for (int y = s.y; y < s.y + s.h; y++) memcpy(before + y * STRIDE + s.x, now + y * STRIDE + s.x, s.w);
    return true;
  }
  Rect undo(uint8_t *before, uint8_t *now) { return canUndo() ? flip(steps[--at], before, now) : Rect(); }
  Rect redo(uint8_t *before, uint8_t *now) { return canRedo() ? flip(steps[at++], before, now) : Rect(); }

private:
  struct Step { int x, y, w, h; uint32_t off, len; uint32_t size() const { return w * h; } uint32_t pos(uint32_t i) const { return (y + i % h) * STRIDE + x + i / h; } };
  Step steps[UNDO_STEPS]; int n = 0, at = 0;  // steps[0, at) can be undone, [at, n) redone
  uint8_t pool[UNDO_BYTES];

  void dropOldest() {
    const uint32_t cut = steps[0].len;
    memmove(pool, pool + cut, bytes() - cut);
    n--; at--;
    for (int i = 0; i < n; i++) { steps[i] = steps[i + 1]; steps[i].off -= cut; }
  }
  Rect flip(const Step &s, uint8_t *before, uint8_t *now) {
    uint32_t p = s.off;
    unpack([&]() { return p < s.off + s.len ? pool[p++] : -1; }, s.size(), [&](uint32_t i, uint8_t b) { now[s.pos(i)] ^= b; before[s.pos(i)] ^= b; });
    Rect r; r.add(s.x * 8, s.y, (s.x + s.w) * 8, s.y + s.h); return r;
  }
};
