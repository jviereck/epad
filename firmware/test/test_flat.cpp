// PC test: fitPen and toneMeasure against an independent double-precision model.  c++ -O2 -DNT=1 test_flat.cpp
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>
#include <algorithm>
#include "../emr_flat/dsp.h"
#include "../emr_flat/fit.h"
int main() {
  std::mt19937 g(3); std::normal_distribution<double> n; std::uniform_real_distribution<double> u(-1, 1);
  float c0[3] = {0, 0, 10}; double S = 0; for (int t = 0; t < 4; t++) S += rectBz(0, 0, 10, 7.6f - t * .56f, 16.8f - t * .56f); (void)c0;
  // whole chain: pen -> 12-bit samples with 1.5 counts rms noise, ring-down 38 us -> toneMeasure -> sign -> fitPen
  int bad = 0;
  for (double ylim : {NT * 22.1 - 6.0, NT * 22.1}) for (double full : {900., 90.}) {
    std::vector<double> e; int nofix = 0;
    for (int i = 0; i < 1500; i++) {
      float p[3] = {float(43.4 * u(g)), float(std::min(ylim, 58.8) * u(g)), 10.9f}, V[NC], b[NC]; int T = 0;
      for (int k = 0; k < NC; k++) { b[k] = coilBz(k, p) / S; if (b[k] > b[T]) T = k; }
      double fs = 1.15e6, f = 505e3 + 800 * u(g), ph = 3.1 * u(g); Tone z[NC];
      for (int k = 0; k < NC; k++) { uint16_t x[64]; double jit = .16 * u(g) * .5;   // +-half an ADC clock of start jitter
        for (int s = 0; s < 64; s++) x[s] = std::max(0., std::min(4095., std::round(2048 + full * b[T] * b[k] * exp(-s / fs / 38e-6) * cos(2 * M_PI * f * s / fs + ph + jit) + 1.5 * n(g))));
        z[k] = toneMeasure(x, 64, 505e3f, fs); }
      float a = hypotf(z[T].re, z[T].im); for (int k = 0; k < NC; k++) V[k] = (z[k].re * z[T].re + z[k].im * z[T].im) / a;
      Fix q = fitPen(V); if (!q.ok) { nofix++; continue; } e.push_back(hypot(q.x - p[0], q.y - p[1]));
    }
    std::sort(e.begin(), e.end()); double p95 = e[e.size() * 95 / 100];
    printf("NT=%d  |y|<%.0f  signal %.0f counts: median %.3f  95%% %.3f  worst %.2f mm  no fix %d/1500\n", NT, ylim, full, e[e.size() / 2], p95, e.back(), nofix);
    if (full > 500 && ylim < NT * 22 && p95 > .3) bad = 1;
  }
  return bad;
}
