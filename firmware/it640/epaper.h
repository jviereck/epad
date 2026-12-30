/* Draws with the pen on the e-paper: GDEH0576T81 on a DESPI-C02, wired to SPI1.

   DESPI-C02   3.3V   GND   SDI   SCK   CS   D/C   RES   BUSY       RESE switch: 2.2
   Teensy      3.3V   GND   26    27    7    8     9     10         leave pin 1 open, SPI1 takes it

   The display lies on the tablet at EPD_LEFT_MM, EPD_BOTTOM_MM, both in landscape. The tip draws, the lower pen button clears the
   drawing. Every pen position goes into the drawing, also while the display is busy, so lines appear late but complete.

   EPD_PULSES true:  new pixels darken over PULSES short refreshes (pulse_lut.h), lines grow about every 60 ms.
                     EXPERIMENTAL, not a manufacturer waveform: it can leave marks. A pixel is only ever driven toward
                     black, at most PULSES times between two normal full refreshes.
   EPD_PULSES false: the panel's own partial refresh, one step every 0.4 s, and a ring shows the hovering pen. Also used
                     when the display does not answer to a pulse. */
#pragma once
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <GxEPD2_EPD.h>
#include <gdeh/GxEPD2_576_GDEH0576T81.h>
#include "it640_decode.h"
#include "pulse_lut.h"

const bool EPD_UPSIDE_DOWN = true;            // the display is mounted rotated by 180 degrees
const float EPD_W_MM = 117.668f, EPD_H_MM = 86.972f, PAD_STEP_MM = 0.005f;
const float EPD_LEFT_MM = 5.5f, EPD_BOTTOM_MM = -0.5f;   // from the pen area's lower left corner to the picture's; also in viewer/index.html
const uint8_t CLEAR_BUTTON = PEN_BTN1;        // PEN_BTN2 for the other button
const bool EPD_PULSES = true;
// Seen on this panel: 1 pulse light gray, 2 darker gray, 2 to 6 similar but a full refresh still darkens them.
const int PULSES = 8, PULSE_FRAMES = 4;       // pulses per pixel, frames per pulse at 85 Hz
const uint32_t EPD_SPI_HZ = 16000000;         // the controller allows 20 MHz
const uint8_t EPD_FAST_TEMP = 40;             // the panel's own partial refresh for 40 C: shorter than at room temperature

struct EpaperPanel : GxEPD2_576_GDEH0576T81 {
  using GxEPD2_576_GDEH0576T81::GxEPD2_576_GDEH0576T81;
  void fastWaveform() {                       // call after the library has switched to partial refresh
    _writeCommand(0xE0); _writeData(0x02);
    _writeCommand(0xE6); _writeData(EPD_FAST_TEMP);
    _writeCommand(0xA5); delay(2);
    _waitWhileBusy(nullptr, 100);
  }

  // ---- pulses ----
  void bytes(const uint8_t *b, size_t n) { _startTransfer(); _pSPIx->transfer(b, nullptr, n); _endTransfer(); }
  void reg(uint8_t c, std::initializer_list<uint8_t> v) { _writeCommand(c); for (uint8_t b : v) _writeData(b); }
  void enterPulses() {
    powerOff();
    _reset(); _waitWhileBusy(nullptr, 100);   // lets go of the built-in waveform; the voltages stay the panel's own
    reg(0x00, {0x2F, 0x0E}); _waitWhileBusy(nullptr, 100);
    reg(0x06, {0x0F, 0x8B, 0x9C, 0xC1}); reg(0xE7, {0xC1});
    reg(0x50, {0x97});                        // border not driven
    reg(0x61, {WIDTH >> 8, WIDTH & 255, HEIGHT >> 8, HEIGHT & 255});
    reg(0x62, {0x98, 0x98, 0x98, 0x75, 0xCA, 0xB2, 0x98, 0x7E});
    reg(0x65, {0, 0, 0, 0}); reg(0xE9, {0x01});
    uint8_t lut[PULSE_LUT_BYTES]; pulseLut(lut, PULSE_FRAMES);
    _writeCommand(0x20); bytes(lut, sizeof(lut));
    reg(0x30, {0x05});                        // 85 Hz
    _power_is_on = false;
    sendMask(nullptr, 0, 0, WIDTH, HEIGHT);
  }
  void leavePulses() { powerOff(); init(0, false, 10, false); }   // the reset drops the pulse waveform
  // Pixels set in the mask are driven toward black by the next pulses, all others in the area are left alone.
  void sendMask(const uint8_t *mask, int x0, int y0, int x1, int y1) {
    const int xe = x1 - 1, ye = y1 - 1, n = (x1 - x0) / 8;
    reg(0x83, {uint8_t(x0 >> 8), uint8_t(x0), uint8_t(xe >> 8), uint8_t(xe), uint8_t(y0 >> 8), uint8_t(y0), uint8_t(ye >> 8), uint8_t(ye), 1});
    _writeCommand(0x10);
    uint8_t row[WIDTH / 4] = {0};
    _startTransfer();
    for (int y = y0; y < y1; y++) {
      if (mask) for (int i = 0; i < n; i++) {
        uint8_t m = mask[y * (WIDTH / 8) + x0 / 8 + i];
        row[2 * i] = (m & 0x80) | (m & 0x40) >> 1 | (m & 0x20) >> 2 | (m & 0x10) >> 3; m <<= 4;
        row[2 * i + 1] = (m & 0x80) | (m & 0x40) >> 1 | (m & 0x20) >> 2 | (m & 0x10) >> 3;
      }
      _pSPIx->transfer(row, nullptr, 2 * n);
    }
    _endTransfer();
  }
  bool startPulse() {
    if (!_power_is_on) { _writeCommand(0x04); _waitWhileBusy(nullptr, 100); _power_is_on = true; }
    reg(0x12, {0x00});
    for (uint32_t t = micros(); digitalRead(_busy) != _busy_level;) if (micros() - t > 50000) return false;
    return true;
  }
  bool working() { return digitalRead(_busy) == _busy_level; }
};

class Epaper {
  using Panel = EpaperPanel;
  static const int W = Panel::WIDTH, H = Panel::HEIGHT, CS = 7, DC = 8, RST = 9, BUSY = 10;
  static const int R = 14, EDGE = R + 2, MIN_MOVE = 3, INK_R = 1;   // pixels; lines are 2 * INK_R + 1 wide
  struct Mark { bool on = false; int x = 0, y = 0; };
  struct Box {
    int x0 = W, y0 = H, x1 = 0, y1 = 0;       // x1, y1 are just outside
    void add(int x, int y, int r) { x0 = min(x0, x - r); y0 = min(y0, y - r); x1 = max(x1, x + r + 1); y1 = max(y1, y + r + 1); }
    void clip() { x0 = max(x0, 0) & ~7; y0 = max(y0, 0); x1 = min((min(x1, W) + 7) & ~7, W); y1 = min(y1, H); }
    bool empty() const { return x1 <= x0 || y1 <= y0; }
  };
  Panel epd{CS, DC, RST, BUSY};
  GFXcanvas1 now{W, H}, next{W, H}, ink{W, H};   // on the display, wanted on the display, the drawing; 1 = white
  Mark shown, pen;                            // ring on the display, newest pen position (on = over the display)
  Box dirty;                                  // drawing changed here since the last frame
  bool tip = false, button = false, clearAll = false, stroke = false;
  int lastX = 0, lastY = 0;
  // pulse mode: pixels waiting for or receiving pulses, oldest first; [head, active) are in the mask, [active, tail) are new
  static const uint32_t QUEUE = 16384;
  uint32_t queue[QUEUE], head = 0, active = 0, tail = 0; uint8_t left[QUEUE];
  uint8_t mask[W / 8 * H] = {0};
  Box sent;                                   // area of the controller's memory that holds driven pixels
  bool pulses = EPD_PULSES, pulsing = false, resend = false; uint32_t pulseStart = 0;
  uint32_t lastFrame = 0; int sinceClean = 0; bool powered = false, fast = false, pulseReady = false;

  bool answers() {                            // after a reset the display drives BUSY high
    pinMode(RST, OUTPUT); digitalWrite(RST, LOW); delay(10); digitalWrite(RST, HIGH); delay(100);
    pinMode(BUSY, INPUT_PULLDOWN); delay(2); bool high = digitalRead(BUSY);
    pinMode(BUSY, INPUT); return high;
  }
  void compose(const Mark &m) {
    memcpy(next.getBuffer(), ink.getBuffer(), W / 8 * H);
    dirty = Box();                            // what the pen adds from here on belongs to the next frame
    next.drawRect(0, 0, W, H, 0);
    if (m.on) for (int i = 0; i < 3; i++) next.drawCircle(m.x, m.y, R - i, 0);
  }
  void commit(const Mark &m) { memcpy(now.getBuffer(), next.getBuffer(), W / 8 * H); shown = m; lastFrame = millis(); powered = true; }
  void full(const Mark &m) {                  // whole screen, flashes, removes shadows
    if (pulseReady) { epd.leavePulses(); pulseReady = false; }
    head = active = tail; memset(mask, 0, sizeof(mask)); sent = Box(); resend = false; sinceClean = 0;   // this refresh draws them
    compose(m);
    epd.writeImage(next.getBuffer(), 0, 0, W, H);
    epd.refresh(false);
    commit(m); fast = false;
    if (pulses) { epd.enterPulses(); pulseReady = true; }
  }
  void put(int x, int y) {                    // one pixel of ink
    if (x < 0 || y < 0 || x >= W || y >= H) return;
    uint8_t &b = ink.getBuffer()[y * (W / 8) + x / 8], bit = 0x80 >> (x & 7);
    if (!(b & bit)) return;                   // already black: never driven again
    b &= ~bit;
    if (!pulses) return;
    sinceClean++;
    if (tail - head < QUEUE) queue[tail++ % QUEUE] = y * W + x;    // else: the next full refresh draws it
  }
  void inkLine(int x0, int y0, int x1, int y1) {
    const int n = max(max(abs(x1 - x0), abs(y1 - y0)), 1);
    for (int i = 0; i <= n; i++) {
      int x = x0 + lroundf((float)(x1 - x0) * i / n), y = y0 + lroundf((float)(y1 - y0) * i / n);
      for (int dx = -INK_R; dx <= INK_R; dx++) for (int dy = -INK_R; dy <= INK_R; dy++) put(x + dx, y + dy);
    }
  }
  void pulseFailed() {
    Serial.println("# e-paper did not answer to a pulse, using its normal refresh");
    pulses = pulsing = false; full(Mark());
  }
  void pulseDone() {
    for (uint32_t i = head; i != active; i++) left[i % QUEUE]--;
    for (; head != active && !left[head % QUEUE]; head++) { uint32_t p = queue[head % QUEUE]; mask[p / 8] &= ~(0x80 >> (p & 7)); resend = true; }
  }
  void nextPulse() {
    for (; active != tail; active++) {
      uint32_t p = queue[active % QUEUE]; mask[p / 8] |= 0x80 >> (p & 7); left[active % QUEUE] = PULSES; resend = true;
    }
    if (resend) {
      Box now_;
      for (uint32_t i = head; i != active; i++) { uint32_t p = queue[i % QUEUE]; now_.add(p % W, p / W, 0); }
      Box b = now_;                           // also covers the last area, where finished pixels must be released
      b.x0 = min(b.x0, sent.x0); b.y0 = min(b.y0, sent.y0); b.x1 = max(b.x1, sent.x1); b.y1 = max(b.y1, sent.y1);
      b.clip();
      if (!b.empty()) epd.sendMask(mask, b.x0, b.y0, b.x1, b.y1);
      sent = now_; resend = false;
    }
    uint32_t t = millis(); if (t - pulseStart < 1000) frameMs = t - pulseStart;   // time from pulse to pulse
    pulseStart = t; powered = true;
    if (!epd.startPulse()) { pulseFailed(); return; }
    pulsing = true;
  }
  void updatePulses() {
    if (pulsing) {
      if (epd.working()) { if (millis() - pulseStart > 2000) pulseFailed(); return; }
      pulsing = false; frames++; lastFrame = millis(); pulseDone();
    }
    if (clearAll) { clearAll = false; full(Mark()); return; }
    if (head != tail) { nextPulse(); return; }
    uint32_t idle = millis() - lastFrame;
    if (!pen.on && sinceClean > 0 && idle > 2000) full(Mark());   // pen away: the panel's own refresh settles everything
    else if (powered && idle > 10000) { epd.powerOff(); powered = false; }
  }
  void partial(const Mark &m) {
    Box b = dirty;
    if (shown.on) b.add(shown.x, shown.y, EDGE);
    if (m.on) b.add(m.x, m.y, EDGE);
    b.clip();
    if (b.empty()) { dirty = Box(); shown = m; return; }
    uint32_t t = millis();
    if (!fast) {                              // the library picks the normal waveform on its first partial write
      epd.writeNativePart(now.getBuffer(), now.getBuffer(), 0, 0, W, H, 0, 0, 8, 1);
      epd.fastWaveform(); fast = true;
    }
    compose(m);
    epd.writeNativePart(now.getBuffer(), next.getBuffer(), b.x0, b.y0, W, H, b.x0, b.y0, b.x1 - b.x0, b.y1 - b.y0);
    epd.refresh((int16_t)b.x0, (int16_t)b.y0, (int16_t)(b.x1 - b.x0), (int16_t)(b.y1 - b.y0));
    commit(m); sinceClean++; frames++; frameMs = millis() - t;
  }
public:
  bool ok = false; uint32_t frames = 0, frameMs = 0;

  void begin(void (*whileBusy)(const void *)) {
    ok = answers();
    Serial.println(ok ? "# e-paper ready" : "# e-paper does not answer, going on without it");
    if (!ok) return;
    epd.selectSPI(SPI1, SPISettings(EPD_SPI_HZ, MSBFIRST, SPI_MODE0));
    epd.init(0);
    epd.setBusyCallback(whileBusy);
    ink.fillScreen(1);
    full(Mark());
  }

  // Takes every pen position. Quick, and safe to call while the display is busy.
  void add(const PenEvent &e) {
    if (!ok || e.kind == PEN_KEYS || e.kind == PEN_NONE) return;
    if (e.kind != PEN_POS) { pen.on = tip = button = stroke = false; return; }
    int x = lroundf((e.x * PAD_STEP_MM - EPD_LEFT_MM) * W / EPD_W_MM);
    int y = lroundf((e.y * PAD_STEP_MM - (PAD_MAX_Y * PAD_STEP_MM - EPD_BOTTOM_MM - EPD_H_MM)) * H / EPD_H_MM);
    if (EPD_UPSIDE_DOWN) { x = W - 1 - x; y = H - 1 - y; }
    pen.x = x; pen.y = y; pen.on = x > -R && x < W + R && y > -R && y < H + R;
    tip = e.bits & PEN_TIP;
    bool b = e.bits & CLEAR_BUTTON;
    if (b && !button) { ink.fillScreen(1); clearAll = true; stroke = false; }
    button = b;
    if (!tip || button) { stroke = false; return; }
    if (stroke && x == lastX && y == lastY) return;
    if (!stroke) { lastX = x; lastY = y; }
    inkLine(lastX, lastY, x, y);
    if (pen.on) { dirty.add(lastX, lastY, INK_R); dirty.add(x, y, INK_R); }
    lastX = x; lastY = y; stroke = true;
  }

  // Draws at most one frame.
  void update() {
    if (!ok) return;
    if (pulses) { updatePulses(); return; }
    if (clearAll) { clearAll = false; full(Mark()); return; }
    Mark m = pen; m.on = pen.on && !tip;
    bool moved = m.on && (abs(m.x - shown.x) >= MIN_MOVE || abs(m.y - shown.y) >= MIN_MOVE);
    if (m.on != shown.on || moved || !dirty.empty()) { partial(m); return; }
    uint32_t idle = millis() - lastFrame;
    if (!pen.on && sinceClean > 0 && idle > 2000) full(m);    // pen away: remove all shadows, flashes once
    else if (powered && idle > 2000) { epd.powerOff(); powered = false; }
  }
};
