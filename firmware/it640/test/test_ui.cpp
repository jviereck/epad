/* PC test of the drawing, the pulses, undo, the files and the buttons, with a simulated display and pen.
   From firmware/it640, after a normal build has fetched LVGL:   sh test/run_ui.sh [folder for screenshots] */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <map>
#include <string>
#include <vector>
#include "../ui.h"

static int fails = 0;
#define CHECK(c) do { if (!(c)) { printf("FAILED line %d: %s\n", __LINE__, #c); fails++; } } while (0)

struct FakePanel {                            // the display: remembers what it was sent, and moves its pixels
  std::vector<uint8_t> ram = std::vector<uint8_t>(CW * CH), level = std::vector<uint8_t>(CW * CH);
  int x0, y0, x1, y1, y; long sent = 0; bool bad = false;
  void window(int a, int b, int c, int d) { x0 = a; y0 = b; x1 = c; y1 = d; y = b; bad |= a < 0 || b < 0 || c > CW || d > CH || a >= c || b >= d; }
  void row(const uint8_t *p, int n) {
    bad |= n * 4 != x1 - x0 || y >= y1; sent += n;
    for (int x = x0; x < x1; x++) ram[y * CW + x] = p[(x - x0) / 4] >> (6 - 2 * ((x - x0) & 3)) & 3;
    y++;
  }
  void refresh(const Rect &r) {
    for (int i = 0; i < CW * CH; i++) if (ram[i]) {
      if (!r.has(i % CW, i / CW)) bad = true;                           // driven outside of the refreshed area
      if (ram[i] == 1) { if (!level[i]) bad = true; else level[i]--; } // never pushed beyond white
      if (ram[i] == 2) { if (level[i] >= BLACK_PULSES) bad = true; else level[i]++; }
      if (ram[i] == 3) bad = true;
    }
  }
};
struct FakeFiles {
  std::map<std::string, std::vector<uint8_t>> f; bool full = false;
  bool exists(const char *n) { return f.count(n); }
  template <class E> void list(E each) { for (auto &i : f) each(i.first.c_str()); }
  bool save(const Sketch &s, const char *n) { if (full) return false; std::vector<uint8_t> v; s.save([&](uint8_t b) { v.push_back(b); }); f[n] = v; return true; }
  bool startLoad(Sketch &s, const char *n) { auto &v = f[n]; size_t i = 0; return s.startLoad([&]() -> int { return i < v.size() ? v[i++] : -1; }); }
};

static uint32_t now = 0;
static Sketch sk; static FakeFiles files; static Ui<FakeFiles> ui; static FakePanel panel;
static const char *shots = nullptr;

static int step() {                           // one pulse, as on the Teensy: 80 ms
  now += 80; ui.run();
  if (sk.wantFull) { sk.wantFull = false; sk.needClean = false; sk.canvas.full(panel); for (int i = 0; i < CW * CH; i++) { panel.level[i] = panel.ram[i] ? 0 : BLACK_PULSES; panel.ram[i] = 0; } return 1; }
  if (!sk.canvas.active()) return 0;
  Rect r; if (sk.canvas.pulse(panel, r)) panel.refresh(r); return 1;
}
static int settle() { int n = 0, quiet = 0; while (quiet < 5 && n < 400) { if (step()) quiet = 0; else quiet++; n++; } return n - 5; }
static int at(int x, int y) { return sk.canvas.upsideDown ? (CH - 1 - y) * CW + CW - 1 - x : y * CW + x; }
static bool matches() {                       // the display shows exactly what is wanted
  static const int want[3] = {0, GRAY_PULSES, BLACK_PULSES}; long wrong = 0;
  for (int y = 0; y < CH; y++) for (int x = 0; x < CW; x++) { int l = panel.level[at(x, y)]; if (l != want[sk.canvas.shade(x, y)] || l != sk.canvas.level(x, y)) wrong++; }
  if (wrong) printf("  %ld pixels wrong\n", wrong);
  return !wrong && !panel.bad;
}
static void shot(const char *name) {
  if (!shots) return;
  FILE *f = fopen((std::string(shots) + "/" + name + ".pgm").c_str(), "wb"); if (!f) return;
  fprintf(f, "P5 %d %d 255\n", CW, CH);
  for (int y = 0; y < CH; y++) for (int x = 0; x < CW; x++) fputc(255 - (int)(255 * pow(panel.level[at(x, y)] / 8.0, .45)), f);
  fclose(f);
}
static void tap(int x, int y) { sk.pen(x, y, true, false); sk.pen(x + 2, y + 1, true, false); sk.pen(x + 2, y + 1, false, false); settle(); }
static void curve(int x0, int y0, int w, int h, double turns) {
  for (int i = 0; i <= 200; i++) { sk.pen(x0 + w * i / 200, y0 + h / 2 + (int)(h / 2 * sin(turns * 6.283 * i / 200)), true, false); if (i % 16 == 0) step(); }
  sk.pen(x0 + w, y0, false, false);
}
static uint32_t inkHash() { uint32_t h = 7; for (uint8_t b : sk.canvas.ink) h = h * 31 + b; return h; }
static const int SAVE = 90, LOAD = 280, UNDO = 460, REDO = 640, CLEAR = 830, BAR = 36;

int main(int argc, char **argv) {
  if (argc > 1) shots = argv[1];
  sk.begin(); sk.canvas.upsideDown = true; ui.begin(sk, files, []() { return now; });
  sk.wantFull = true; settle(); CHECK(matches()); shot("1_start");

  // ---- drawing, undo, redo ----
  std::vector<uint32_t> h{inkHash()}; std::vector<uint32_t> bytes;
  for (int i = 0; i < 13; i++) { curve(40 + 10 * i, 100 + 40 * i, 780, 60, 3 + i); h.push_back(inkHash()); bytes.push_back(sk.undoBytes()); }
  settle(); CHECK(matches()); shot("2_drawn");
  printf("undo memory for 10 long strokes: %u bytes, a copy of the picture is %d\n", bytes.back(), STRIDE * CH);
  for (int i = 0; i < 10; i++) { tap(UNDO, BAR); CHECK(inkHash() == h[12 - i]); }
  CHECK(!sk.canUndo()); tap(UNDO, BAR); CHECK(inkHash() == h[3]); CHECK(matches()); shot("3_undone");
  for (int i = 0; i < 10; i++) { tap(REDO, BAR); CHECK(inkHash() == h[4 + i]); }
  CHECK(!sk.canRedo()); CHECK(matches());
  tap(UNDO, BAR); curve(100, 600, 300, 30, 2); CHECK(!sk.canRedo()); settle();   // a new stroke ends redo
  tap(CLEAR, BAR); CHECK(sk.blank()); CHECK(matches()); uint32_t full = inkHash();
  tap(UNDO, BAR); CHECK(!sk.blank()); CHECK(inkHash() != full); CHECK(matches());

  // ---- eraser ----
  uint32_t before = inkHash();
  for (int i = 0; i < 20; i++) sk.pen(300 + i, 300, false, true);
  settle(); CHECK(matches()); CHECK(inkHash() == before);                         // hovering shows the ring only
  for (int i = 0; i <= 60; i++) { sk.pen(200 + 8 * i, 200 + 5 * i, true, true); if (i % 8 == 0) step(); }
  settle(); CHECK(matches()); shot("4_erasing"); CHECK(inkHash() != before);
  sk.pen(700, 500, false, false); settle(); CHECK(matches());
  tap(UNDO, BAR); CHECK(inkHash() == before);
  sk.penAway(); settle(); CHECK(matches());

  // ---- save ----
  tap(SAVE, BAR); CHECK(sk.canvas.panelOpen()); CHECK(matches()); shot("5_save");
  uint32_t kept = inkHash(); curve(100, 250, 300, 6, 1); settle(); CHECK(inkHash() == kept);   // no drawing under a panel
  const int px = 24, py = TOOLBAR_H + 24;                                        // the Save panel's corner
  auto key = [&](int col, int row) { tap(px + 20 + (int)((col + .5) * 840 / 12), py + 196 + 32 + 65 * row); };
  key(4, 1); shot("6_typed");
  tap(px + 880 - 16 - 166 - 75, py + 40);
  CHECK(!sk.canvas.panelOpen()); CHECK(files.f.size() == 1); CHECK(matches());
  for (auto &i : files.f) printf("saved as \"%s\", %zu bytes\n", i.first.c_str(), i.second.size());
  std::string first = files.f.begin()->first; CHECK(first == "drawing 1r");
  files.f["drawing 1"] = files.f[first]; files.f["Zebra"] = files.f[first]; files.f["apple"] = files.f[first];

  tap(SAVE, BAR); tap(px + 880 - 16 - 75, py + 40); CHECK(!sk.canvas.panelOpen()); CHECK(files.f.size() == 4);   // Cancel

  // ---- load ----
  tap(CLEAR, BAR); curve(100, 300, 500, 200, 2); settle(); uint32_t other = inkHash();
  const int lx = (CW - 640) / 2 & ~7, load = lx + 640 - 16 - 166 - 75;
  tap(LOAD, BAR); CHECK(sk.canvas.panelOpen()); CHECK(matches());
  tap(load, py + 40); CHECK(sk.canvas.panelOpen());                             // nothing chosen yet
  tap(lx + 200, py + 124 + 28); shot("7_load");
  files.full = true; tap(load, py + 40); CHECK(sk.canvas.panelOpen()); CHECK(inkHash() == other); files.full = false;   // no backup, no load
  tap(load, py + 40); CHECK(!sk.canvas.panelOpen()); CHECK(inkHash() == kept); CHECK(files.exists("autobackup")); CHECK(matches()); shot("8_loaded");
  tap(UNDO, BAR); CHECK(inkHash() == other); tap(REDO, BAR); CHECK(inkHash() == kept);
  tap(LOAD, BAR); tap(lx + 200, py + 124 + 56 + 28); tap(load, py + 40); CHECK(inkHash() == other);   // the backup itself; it now holds the other one
  tap(LOAD, BAR); tap(lx + 200, py + 124 + 56 + 28); tap(load, py + 40); CHECK(inkHash() == kept);

  // ---- damaged files are refused and change nothing ----
  for (int k = 0; k < 300; k++) {
    auto v = files.f["apple"]; if (k % 3 == 0) v.resize(rand() % v.size()); else v[rand() % v.size()] ^= 1 << rand() % 8;
    files.f["bad"] = v; CHECK(!files.startLoad(sk, "bad")); CHECK(inkHash() == kept);
  }
  curve(300, 500, 100, 60, 1); uint32_t extra = inkHash(); tap(UNDO, BAR); CHECK(inkHash() == kept); tap(REDO, BAR); CHECK(inkHash() == extra);

  // ---- many files, names in use, scrolling, repeated opening ----
  files.f.clear(); char n[32]; for (int i = 0; i < 130; i++) { snprintf(n, sizeof(n), "note %03d", i); files.f[n] = {1}; }
  tap(LOAD, BAR); for (int i = 0; i <= 30; i++) { sk.pen(lx + 200, 600 - 10 * i, true, false); step(); } sk.pen(lx + 200, 300, false, false); settle(); CHECK(matches()); shot("9_scrolled");
  tap(lx + 200, 400); tap(load, py + 40); CHECK(sk.canvas.panelOpen()); CHECK(inkHash() == extra);      // not a drawing
  tap(lx + 640 - 16 - 75, py + 40); CHECK(!sk.canvas.panelOpen());
  lv_mem_monitor_t m0, m1; lv_mem_monitor(&m0);
  for (int i = 0; i < 20; i++) { tap(SAVE, BAR); tap(px + 880 - 91, py + 40); tap(LOAD, BAR); tap(lx + 640 - 91, py + 40); }
  lv_mem_monitor(&m1); CHECK(m0.free_size == m1.free_size); CHECK(matches());
  printf("LVGL memory: at most %zu of %zu bytes used\n", (size_t)m1.max_used, (size_t)m1.total_size);
  files.f.clear(); files.f["drawing 1"] = {1};
  tap(SAVE, BAR); for (int i = 0; i < 10; i++) key(11, 0);                       // backspace: empty name
  tap(px + 880 - 257, py + 40); CHECK(sk.canvas.panelOpen()); shot("10_empty_name"); tap(px + 880 - 91, py + 40);

  // ---- random pen movements, buttons and pulses at any time ----
  srand(3); int x = 400, y = 300;
  for (int i = 0; i < 6000; i++) {
    if (rand() % 40 == 0) { x = rand() % CW; y = rand() % CH; }
    x += rand() % 31 - 15; y += rand() % 31 - 15;
    if (rand() % 100 == 0) sk.penAway(); else sk.pen(x, y, i / 50 % 3 != 0, i / 200 % 3 == 0);
    if (rand() % 4 == 0) step();
    if (panel.bad) break;
  }
  sk.penAway(); settle(); CHECK(matches());

  printf(fails ? "%d checks FAILED\n" : "all checks passed\n", fails); return fails != 0;
}
