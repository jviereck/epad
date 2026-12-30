/* Turns raw tablet packets (hex, one per line, "microseconds hex") into the firmware's P/O/K lines.
     c++ -std=c++17 -o /tmp/test_decode test_decode.cpp && /tmp/test_decode < packets.txt
   Check with packets recorded from a 28BD:0914 (no output = passed):
     /tmp/test_decode < packets_0914.txt | diff - expected_0914.txt */
#include <cstdio>
#include "../it640_decode.h"
int main() {
  unsigned long us; char hex[128];
  while (scanf("%lu %127s", &us, hex) == 2) {
    uint8_t b[64]; unsigned n = 0, v;
    while (n < 64 && sscanf(hex + 2 * n, "%2x", &v) == 1) b[n++] = v;
    PenEvent e;
    if (!padDecode(b, n, e)) { printf("# not decoded: %s\n", hex); continue; }
    if (e.kind == PEN_NONE) printf("# ignored\n");
    if (e.kind == PEN_POS) printf("P,%lu,%d,%d,%d,%d,%d,%d\n", us, e.x, e.y, e.p, e.tx, e.ty, e.bits);
    if (e.kind == PEN_OUT) printf("O,%lu\n", us);
    if (e.kind == PEN_KEYS) printf("K,%lu,%u\n", us, e.keys);
  }
}
