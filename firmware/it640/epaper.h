/* The e-paper: GDEH0576T81 on a DESPI-C02, wired to SPI1. Puts the pen into the drawing (sketch.h) and the drawing and the
   buttons on the display.

   DESPI-C02   3.3V   GND   SDI   SCK   CS   D/C   RES   BUSY       RESE switch: 2.2
   Teensy      3.3V   GND   26    27    7    8     9     10         leave pin 1 open, SPI1 takes it

   The display lies on the tablet at EPD_LEFT_MM, EPD_BOTTOM_MM, both in landscape. Every pen position is used, also while the
   display is busy, so lines appear late but complete.

   Pixels change over several short refreshes (pulse_lut.h), 2 for gray and 8 for black, see canvas.h. EXPERIMENTAL, not a
   manufacturer waveform: it can leave marks. The panel's own full refresh, which flashes, settles everything: after Clear and
   Load, and when the pen has been away for 2 s and the drawing changed. */
#pragma once
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <GxEPD2_EPD.h>
#include <gdeh/GxEPD2_576_GDEH0576T81.h>
#include "it640_decode.h"
#include "pulse_lut.h"
#include "sketch.h"

const bool EPD_UPSIDE_DOWN = true;            // the display is mounted rotated by 180 degrees
const float EPD_W_MM = 117.668f, EPD_H_MM = 86.972f, PAD_STEP_MM = 0.005f;
const float EPD_LEFT_MM = 5.5f, EPD_BOTTOM_MM = -0.5f;   // from the pen area's lower left corner to the picture's; also in viewer/index.html
const uint8_t ERASER_BUTTON = PEN_BTN1;       // PEN_BTN2 for the other button
const int PULSE_FRAMES = 4;                   // frames per pulse at 85 Hz
const uint32_t EPD_SPI_HZ = 16000000;         // the controller allows 20 MHz

struct EpaperPanel : GxEPD2_576_GDEH0576T81 {
  using GxEPD2_576_GDEH0576T81::GxEPD2_576_GDEH0576T81;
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
    const uint8_t none[WIDTH / 4] = {0};
    window(0, 0, WIDTH, HEIGHT); for (int y = 0; y < HEIGHT; y++) row(none, sizeof(none)); close();
  }
  void leavePulses() { powerOff(); init(0, false, 10, false); }   // the reset drops the pulse waveform
  // Canvas sends its picture through these: a window, then its rows. close() after the last one.
  void area(int x0, int y0, int x1, int y1) {
    const int xe = x1 - 1, ye = y1 - 1;
    reg(0x83, {uint8_t(x0 >> 8), uint8_t(x0), uint8_t(xe >> 8), uint8_t(xe), uint8_t(y0 >> 8), uint8_t(y0), uint8_t(ye >> 8), uint8_t(ye), 1});
  }
  void window(int x0, int y0, int x1, int y1) { close(); area(x0, y0, x1, y1); _writeCommand(0x10); _startTransfer(); open = true; }
  void row(const uint8_t *b, int n) { _pSPIx->transfer(b, nullptr, n); }
  void close() { if (open) _endTransfer(); open = false; }
  bool startPulse() {
    if (!_power_is_on) { _writeCommand(0x04); _waitWhileBusy(nullptr, 100); _power_is_on = true; }
    reg(0x12, {0x00});
    for (uint32_t t = micros(); digitalRead(_busy) != _busy_level;) if (micros() - t > 50000) return false;
    return true;
  }
  bool working() { return digitalRead(_busy) == _busy_level; }
private:
  bool open = false;
};

class Epaper {
  static_assert(EpaperPanel::WIDTH == CW && EpaperPanel::HEIGHT == CH, "canvas.h is made for this display");
  static const int CS = 7, DC = 8, RST = 9, BUSY = 10;
  EpaperPanel epd{CS, DC, RST, BUSY};
  Sketch &sk;
  bool pulsing = false, powered = false, pulseReady = false; int failures = 0;
  uint32_t pulseStart = 0, lastFrame = 0;

  bool answers() {                            // after a reset the display drives BUSY high
    pinMode(RST, OUTPUT); digitalWrite(RST, LOW); delay(10); digitalWrite(RST, HIGH); delay(100);
    pinMode(BUSY, INPUT_PULLDOWN); delay(2); bool high = digitalRead(BUSY);
    pinMode(BUSY, INPUT); return high;
  }
  void full() {                               // whole screen, flashes, removes shadows. Gray follows in pulses
    if (pulseReady) epd.leavePulses();
    sk.wantFull = sk.needClean = false;       // the pen goes on drawing meanwhile, that is for the next pulses
    static const uint8_t white = 0xFF;
    epd.writeImage(&white, 0, 0, 8, 1);       // puts the library in the right mode; the whole picture follows
    sk.canvas.full(epd); epd.close();
    epd.refresh(false);
    epd.enterPulses(); pulseReady = true; powered = true; lastFrame = millis();
  }
  void failed() {
    pulsing = false;
    if (++failures < 3) { Serial.println("# e-paper did not answer to a pulse, starting it again"); full(); return; }
    Serial.println("# e-paper failed three times, going on without it"); ok = false;
  }
public:
  bool ok = false; uint32_t frames = 0, frameMs = 0;
  explicit Epaper(Sketch &s) : sk(s) {}

  void begin(void (*whileBusy)(const void *)) {
    ok = answers();
    Serial.println(ok ? "# e-paper ready" : "# e-paper does not answer, going on without it");
    if (!ok) return;
    sk.canvas.upsideDown = EPD_UPSIDE_DOWN;
    epd.selectSPI(SPI1, SPISettings(EPD_SPI_HZ, MSBFIRST, SPI_MODE0));
    epd.init(0);
    epd.setBusyCallback(whileBusy);
    full();
  }

  // Takes every pen position. Quick, and safe to call while the display is busy.
  void add(const PenEvent &e) {
    if (!ok || e.kind == PEN_KEYS || e.kind == PEN_NONE) return;
    if (e.kind != PEN_POS) { sk.penAway(); return; }
    const int x = lroundf((e.x * PAD_STEP_MM - EPD_LEFT_MM) * CW / EPD_W_MM);
    const int y = lroundf((e.y * PAD_STEP_MM - (PAD_MAX_Y * PAD_STEP_MM - EPD_BOTTOM_MM - EPD_H_MM)) * CH / EPD_H_MM);
    sk.pen(x, y, e.bits & PEN_TIP, e.bits & ERASER_BUTTON);
  }

  // Starts at most one refresh.
  void update() {
    if (!ok) return;
    if (pulsing) {
      if (epd.working()) { if (millis() - pulseStart > 2000) failed(); return; }
      pulsing = false; failures = 0; frames++; lastFrame = millis();
    }
    const uint32_t idle = millis() - lastFrame;
    if (sk.wantFull || (sk.needClean && !sk.penNear && !sk.canvas.panelOpen() && !sk.canvas.active() && idle > 2000)) { full(); return; }
    if (sk.canvas.active()) {
      Rect driven; const bool any = sk.canvas.pulse(epd, driven); epd.close();
      if (!any) return;
      epd.area(driven.x0, driven.y0, driven.x1, driven.y1);
      const uint32_t t = millis(); if (t - pulseStart < 1000) frameMs = t - pulseStart;   // time from pulse to pulse
      pulseStart = t; powered = true;
      if (epd.startPulse()) pulsing = true; else failed();
    } else if (powered && idle > 10000) { epd.powerOff(); powered = false; }
  }
};
