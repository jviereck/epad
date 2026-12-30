/* Decodes the pen data of the XPPen 6 inch PenTablet (28BD:0914). No Arduino code in here, so it also runs in the PC test.

   Full pen mode, 14 bytes: 02 st  Xlo Xhi  Ylo Yhi  Plo Phi  tiltX tiltY  Xtop Ytop  0 0
     tilt, Xtop and Ytop were 0 in every recorded packet
     st = C0        pen left
     st = A0 + bits pen near: 1 tip down, 2 button 1, 4 button 2, 8 eraser
     st = B1        reply to the start command, ignored
     st bit 0x10    tablet's own buttons, bit mask in bytes 2..4
*/
#pragma once
#include <stdint.h>

const int32_t PAD_MAX_X = 32000, PAD_MAX_Y = 20000;   // 160 x 100 mm, 0.005 mm per step
const int32_t PAD_MAX_P = 8191;

enum PenKind : uint8_t { PEN_NONE = 0, PEN_POS, PEN_OUT, PEN_KEYS };
enum PenBits : uint8_t { PEN_TIP = 1, PEN_BTN1 = 2, PEN_BTN2 = 4, PEN_ERASER = 8 };

struct PenEvent {
  PenKind kind;
  uint8_t bits;        // PenBits
  uint32_t us;         // time of arrival
  int32_t x, y, p;     // steps, steps, 0..8191
  int8_t tx, ty;       // degrees
  uint32_t keys;       // tablet buttons
};

inline bool padDecode(const uint8_t *b, uint32_t len, PenEvent &e) {
  if (len < 14 || b[0] != 0x02) return false;
  e = PenEvent();
  if (b[1] == 0xC0) { e.kind = PEN_OUT; return true; }
  if (b[1] == 0xB1) return true;             // kind stays PEN_NONE
  if (b[1] & 0x10) {
    e.kind = PEN_KEYS;
    e.keys = b[2] | (uint32_t)b[3] << 8 | (uint32_t)b[4] << 16;
    return true;
  }
  if ((b[1] & 0xF0) != 0xA0) return false;
  e.kind = PEN_POS;
  e.bits = b[1] & 0x0F;
  e.x = b[2] | b[3] << 8 | (int32_t)b[10] << 16;
  e.y = b[4] | b[5] << 8 | (int32_t)b[11] << 16;
  e.p = b[6] | b[7] << 8;
  e.tx = (int8_t)b[8];
  e.ty = (int8_t)b[9];
  return true;
}
