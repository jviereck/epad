/* EMR pen sensor, 1 to 3 emr_flat boards on one emr_driver board. Teensy 4.1, Teensyduino, Serial Monitor with newline.

   Set NT below to the number of sensor boards. One board goes on SENSOR 1.
   Each reading: send on one coil, stop, switch to another coil, listen to the pen ringing.

   COMMANDS (do them in this order the first time)
     o       coil check, no pen needed: every coil must read "ok"
     n       noise check, pen away
     s       sweep 440-570 kHz, pen flat on the middle of the sensor -> finds the pen frequency and uses it
     w       wide sweep 200-900 kHz, if 's' shows no clear peak
     f505000 set the frequency by hand
     r       raw samples from the strongest coil
     t       start / stop tracking: x_mm,y_mm,height_mm,ring_freq_Hz,amplitude,fit_error
     v       start / stop also printing every coil's signal while tracking
     z       store the present ring frequency as "hover"; tracking then prints the shift (pressure)
*/
#define NT 1                          // <<< sensor boards connected: 1, 2 or 3
#include <DMAChannel.h>
#include "dsp.h"
#include "fit.h"

const int PIN_TX = 23, PIN_LISTEN = 19, PIN_ADC = 14, PIN_A[3] = {41, 40, 39}, PIN_EN[6] = {38, 37, 36, 35, 34, 33};
const uint8_t SWITCH_ADDR[5] = {7, 3, 2, 1, 0};   // first..fifth coil on a switch chip = S8 S4 S3 S2 S1
const int NS = 64;                    // samples per reading (~55 us)
float burstUs = 120, f0 = 505000, fHover = 0, noiseFloor = 5;   // f0 is ASSUMED until 's' has been run
float gainCal[NC];                    // per-coil trim, 1 = none

DMAChannel dma(false);
DMAMEM static uint16_t buf[4096] __attribute__((aligned(32)));
float fsTab[4]; int fsSel = 0;

// ---------- ADC: free-running 12-bit ----------
void adcConfig(int adsts) {           // IPG/2 then /2 = 37.5 MHz, high speed, no averaging
  ADC1_GC = 0;
  ADC1_CFG = ADC_CFG_MODE(2) | ADC_CFG_ADHSC | ADC_CFG_ADICLK(1) | ADC_CFG_ADIV(1) | ADC_CFG_ADSTS(adsts) | ADC_CFG_OVWREN;
}
void adcArm(int n) {
  arm_dcache_delete(buf, sizeof(buf));
  dma.disable(); dma.clearComplete();
  dma.source((volatile uint16_t &)ADC1_R0);
  dma.destinationBuffer(buf, n * 2);
  dma.disableOnCompletion();
  dma.triggerAtHardwareEvent(DMAMUX_SOURCE_ADC1);
  ADC1_GC = ADC_GC_ADCO | ADC_GC_DMAEN;
  (void)ADC1_R0;                      // drop any stale result
  dma.enable();
}
static inline void adcGo() { ADC1_HC0 = 7; }       // pin 14 = ADC1 channel 7; writing starts conversions
void adcFinish() {
  elapsedMillis t;
  while (!dma.complete()) if (t > 50) { Serial.println("ADC DMA timeout"); break; }
  ADC1_HC0 = 0x1F; ADC1_GC = 0; dma.clearComplete();
  arm_dcache_delete(buf, sizeof(buf));
}
void measureSampleRates() {
  for (int s = 0; s < 4; s++) {
    adcConfig(s); uint32_t c[2];
    for (int i = 0; i < 2; i++) { adcArm(i ? 4096 : 1024); c[i] = ARM_DWT_CYCCNT; adcGo(); adcFinish(); c[i] = ARM_DWT_CYCCNT - c[i]; }
    fsTab[s] = (4096 - 1024) * (float)F_CPU_ACTUAL / (float)(c[1] - c[0]);    // the difference cancels fixed overhead
  }
}
void setDrive(float f) {
  f0 = f; fsSel = 0;
  for (int s = 1; s < 4; s++) if (aliasMargin(f, fsTab[s]) > aliasMargin(f, fsTab[fsSel])) fsSel = s;
  adcConfig(fsSel);
}

// ---------- coil switches ----------
static inline void coilsOff() { for (int i = 0; i < 6; i++) digitalWriteFast(PIN_EN[i], LOW); }
static inline void coilOn(int k) {    // always call coilsOff() first
  int a = SWITCH_ADDR[k % 5];
  for (int i = 0; i < 3; i++) digitalWriteFast(PIN_A[i], (a >> i) & 1);
  delayNanoseconds(50);
  digitalWriteFast(PIN_EN[k / 5], HIGH);
}
static inline void until(uint32_t t0, uint32_t dt) { while (ARM_DWT_CYCCNT - t0 < dt) {} }

// Send on coil tx, listen on coil rx. Everything is timed from the end of the burst so the phase repeats.
Tone ping(int tx, int rx, bool drive = true) {
  const uint32_t us = F_CPU_ACTUAL / 1000000; const float half = F_CPU_ACTUAL / (2 * f0); const int edges = 2 * (int)(burstUs * f0 * 1e-6f);
  digitalWriteFast(PIN_LISTEN, LOW); coilsOff(); coilOn(tx);
  adcArm(NS);
  __disable_irq();                    // ~0.13 ms; USB copes with this
  uint32_t t0 = ARM_DWT_CYCCNT;
  for (int e = 0; e < edges; e++) { until(t0, (uint32_t)(e * half)); if (drive) digitalWriteFast(PIN_TX, !(e & 1)); }
  uint32_t te = (uint32_t)(edges * half); until(t0, te); digitalWriteFast(PIN_TX, LOW);
  until(t0, te + us);        coilsOff(); coilOn(rx);     // coil current is gone after 1 us
  until(t0, te + 4 * us);    digitalWriteFast(PIN_LISTEN, HIGH);
  until(t0, te + 6 * us);    adcGo();
  __enable_irq();
  adcFinish();
  digitalWriteFast(PIN_LISTEN, LOW);
  return toneMeasure(buf, NS, f0, fsTab[fsSel]);
}
float mag(const Tone &t) { return hypotf(t.re, t.im); }
void name(int k) { static const char *N[NCB] = {"X1", "X2", "X3", "Y1", "Y2", "Y3", "X4", "X5", "X6", "X7"}; Serial.printf("board %d %s", k / NCB + 1, N[k % NCB]); }

// Coil check at 100 kHz, listening while sending: a coil nearly shorts the line, a missing coil leaves it swinging.
// Simulated: about 200 counts with a coil, about 2500 without.
float coilLevel(int k) {
  digitalWriteFast(PIN_LISTEN, LOW); coilsOff(); if (k >= 0) coilOn(k);
  adcArm(NS); digitalWriteFast(PIN_LISTEN, HIGH);
  const float half = F_CPU_ACTUAL / 200e3f; __disable_irq(); uint32_t t0 = ARM_DWT_CYCCNT;
  for (int e = 0; e < 36; e++) { until(t0, (uint32_t)(e * half)); digitalWriteFast(PIN_TX, !(e & 1)); if (e == 20) adcGo(); }
  until(t0, (uint32_t)(36 * half)); digitalWriteFast(PIN_TX, LOW); __enable_irq();
  adcFinish(); digitalWriteFast(PIN_LISTEN, LOW); coilsOff();
  Tone t = toneMeasure(buf, NS, 100e3f, fsTab[fsSel]); return hypotf(t.re, t.im);
}
void coilCheck() {
  float open = coilLevel(-1); Serial.printf("no coil connected: %.0f counts (expect well over 1000)\n", open);
  for (int k = 0; k < NC; k++) { float v = coilLevel(k); name(k); Serial.printf("  %.0f  %s\n", v, v > 0.4f * open ? "OPEN: check cable and joints" : "ok"); }
}
void noiseCheck() {
  noiseFloor = 1;
  for (int k = 0; k < NC; k++) {
    float off = 0, on = 0; for (int i = 0; i < 50; i++) { off += mag(ping(k, k, false)) / 50; on += mag(ping(k, k)) / 50; }
    name(k); Serial.printf("  drive off %.1f   drive on %.1f counts\n", off, on); noiseFloor = fmaxf(noiseFloor, on);
  }
  Serial.printf("noise floor set to %.1f\n", noiseFloor);
}
int strongest(float &best) { int b = 0; best = 0; for (int k = 0; k < NC; k++) { float m = mag(ping(k, k)); if (m > best) { best = m; b = k; } } return b; }
void sweep(float lo, float hi, float step) {
  float bf = f0, bm = 0; const int mid = (NT / 2) * NCB; Serial.println("freq_kHz,X4,Y2");
  for (float f = lo; f <= hi; f += step) {
    setDrive(f); float x = 0, y = 0; for (int i = 0; i < 8; i++) { x += mag(ping(mid + 6, mid + 6)) / 8; y += mag(ping(mid + 4, mid + 4)) / 8; }
    Serial.printf("%.1f,%.1f,%.1f\n", f / 1000, x, y); if (x + y > bm) { bm = x + y; bf = f; }
  }
  setDrive(bf); float s = 0; for (int i = 0; i < 32; i++) s += ping(mid + 6, mid + 6).freq / 32;
  Serial.printf("peak %.1f kHz (%.1f counts), pen rings at %.2f kHz%s\n", bf / 1000, bm / 2, s / 1000, bm / 2 < 4 * noiseFloor ? "  WEAK: try 'w', or fit the HIGH GAIN jumper" : "");
}

bool tracking = false, verbose = false; int txCoil = -1;
// Signals of all coils with the strongest one sending; the sign comes from the phase relative to that coil.
bool measure(float *v, float &freq, float &amp, bool &clip) {
  if (txCoil < 0) { txCoil = strongest(amp); if (amp < 4 * noiseFloor) { txCoil = -1; return false; } }
  Tone z[NC]; clip = false; int best = txCoil;
  for (int k = 0; k < NC; k++) { z[k] = ping(txCoil, k); clip |= z[k].lo < 40 || z[k].hi > 4055; if (mag(z[k]) > mag(z[best])) best = k; }
  Tone r = z[txCoil]; amp = mag(r); freq = r.freq;
  if (amp < 4 * noiseFloor) { txCoil = -1; return false; }
  for (int k = 0; k < NC; k++) v[k] = (z[k].re * r.re + z[k].im * r.im) / amp * gainCal[k];
  txCoil = best; return true;
}
void setup() {
  for (int p : {PIN_TX, PIN_LISTEN}) { pinMode(p, OUTPUT); digitalWriteFast(p, LOW); }
  for (int p : PIN_A) pinMode(p, OUTPUT);
  for (int p : PIN_EN) { pinMode(p, OUTPUT); digitalWriteFast(p, LOW); }
  for (float &g : gainCal) g = 1;
  Serial.begin(115200); while (!Serial && millis() < 3000) {}
  analogRead(PIN_ADC);                // lets the core disable the pin's keeper
  dma.begin(true); measureSampleRates(); setDrive(f0);
  Serial.printf("%d sensor board(s), drive %.1f kHz, ADC %.1f kSPS, alias margin %.3f\nready: o n s w f<Hz> r t v z\n", NT, f0 / 1000, fsTab[fsSel] / 1000, aliasMargin(f0, fsTab[fsSel]));
}
void loop() {
  static char line[24]; static int len = 0; float v[NC], fr = 0, amp = 0; bool clip = false;
  while (Serial.available()) {
    char c = Serial.read(); if (c != '\n' && c != '\r') { if (len < 23) line[len++] = c; continue; }
    if (!len) continue; line[len] = 0; len = 0;
    switch (line[0]) {
      case 'o': coilCheck(); break;
      case 'n': noiseCheck(); break;
      case 's': tracking = false; sweep(440e3f, 570e3f, 2e3f); break;
      case 'w': tracking = false; sweep(200e3f, 900e3f, 2.5e3f); break;
      case 'f': { float f = atof(line + 1); if (f >= 100e3f && f <= 1e6f) setDrive(f); Serial.printf("drive %.1f kHz\n", f0 / 1000); break; }
      case 'r': { int k = strongest(amp); ping(k, k); for (int i = 0; i < NS; i++) Serial.println(buf[i]); break; }
      case 't': tracking = !tracking; txCoil = -1; break;
      case 'v': verbose = !verbose; break;
      case 'z': if (measure(v, fHover, amp, clip)) Serial.printf("hover %.2f kHz\n", fHover / 1000); break;
    }
  }
  if (!tracking) return;
  static float lx = NAN, ly = NAN, lh = 10;        // last fix; NAN = search everywhere
  if (!measure(v, fr, amp, clip)) { lx = ly = NAN; lh = 10; return; }
  Fix p = fitPen(v, lx, ly, lh);
  if (!p.ok && !isnan(lx)) p = fitPen(v);          // lost it: search again
  if (p.ok) { lx = p.x; ly = p.y; lh = p.h; } else lx = ly = NAN;
  Serial.printf("%.2f,%.2f,%.1f,%.0f,%.0f,%.4f%s", p.x, p.y, p.h, fHover > 0 ? fr - fHover : fr, amp, p.err, clip ? ",CLIPPING: remove HIGH GAIN jumper" : p.ok ? "" : ",no fix");
  if (verbose) for (float a : v) Serial.printf(",%.1f", a);
  Serial.println();
}
