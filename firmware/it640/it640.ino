/* XPPen 6 inch PenTablet (28BD:0914) on the USB host port of a Teensy 4.1. Needs Teensyduino 1.62 or newer.

   Wiring: USB host cable on the 5 host pins of the Teensy, tablet plugged into it with its own USB cable.
   The pen draws on the e-paper, see epaper.h for its wiring. ui.h makes the buttons and panels.
   See README.md. Use viewer/server.py to look at the pen, or any serial monitor.

   OUTPUT, one line each
     P,us,x,y,pressure,tiltX,tiltY,bits   pen position; x,y in 0.005 mm, pressure 0..8191,
                                          bits: 1 tip, 2 button 1, 4 button 2, 8 eraser
     O,us                                 pen left
     K,us,mask                            buttons on the tablet
     S key=value ...                      status, once a second
     R,interface,hex                      raw data (only after 'r')
     # ...                                messages
   COMMANDS
     i  send the start command again      r  raw data on / off      d  describe the last USB device again
*/
#include <USBHost_t36.h>
#include "it640_decode.h"
#include "epaper.h"
#include "store.h"
#include "ui.h"

const uint16_t VID = 0x28BD, PID = 0x0914;
const uint32_t USAGE_FULL = 0xFF0A0001;       // interface 2: full pen mode, silent until started
const uint32_t USAGE_STD = 0x000D0002;        // interface 1: standard pen, used before the start command

// ---------- queue from the USB interrupt to loop() ----------
template <class T, int N> struct Fifo {
  T buf[N]; volatile uint32_t head = 0, tail = 0, lost = 0;
  void push(const T &v) { if (head - tail >= N) { lost++; return; } buf[head % N] = v; asm volatile("dmb"); head++; }
  bool pop(T &v) { if (head == tail) return false; v = buf[tail % N]; asm volatile("dmb"); tail++; return true; }
};
struct Raw { uint8_t itf, len, data[20]; };
Fifo<PenEvent, 256> events;
Fifo<Raw, 64> raws;
volatile bool rawOn = false;
volatile uint32_t nFull = 0, nStd = 0, nUnknown = 0;

void pushRaw(uint8_t itf, const Transfer_t *t) {
  if (!rawOn) return;
  Raw r; r.itf = itf; r.len = t->length < sizeof(r.data) ? t->length : sizeof(r.data);
  memcpy(r.data, t->buffer, r.len); raws.push(r);
}

// ---------- looks at every device that finishes connecting, claims none ----------
class DeviceSpy : public USBDriver {
public:
  DeviceSpy(USBHost &) { driver_ready_for_device(this); }
  volatile bool fresh = false;
  uint16_t vid = 0, pid = 0, len = 0; uint8_t cls = 0, desc[256]; char name[48] = "";
protected:
  bool claim(Device_t *dev, int type, const uint8_t *d, uint32_t n) override {
    if (type != 0) return false;
    vid = dev->idVendor; pid = dev->idProduct; cls = dev->bDeviceClass;
    len = n < sizeof(desc) ? n : sizeof(desc); memcpy(desc, d, len);
    name[0] = 0;
    if (dev->strbuf) strlcpy(name, (const char *)&dev->strbuf->buffer[dev->strbuf->iStrings[strbuf_t::STR_ID_PROD]], sizeof(name));
    fresh = true;
    return false;
  }
  void disconnect() override {}
};

// ---------- full pen mode ----------
class FullPen : public USBHIDInput {
public:
  FullPen(USBHost &) { USBHIDParser::driver_ready_for_hid_collection(this); }
  volatile uint32_t since = 0;                // millis when found
  bool start(bool viaControl) {               // "02 B0 04" padded to the 14 bytes the tablet declares
    static uint8_t cmd[14] = {0x02, 0xB0, 0x04};
    USBHIDParser *p = parser;
    if (!p) return false;
    if (viaControl || !p->outSize()) return p->sendControlPacket(0x21, 9, 0x0202, p->interfaceNumber(), sizeof(cmd), cmd);
    return p->sendPacket(cmd, min((int)sizeof(cmd), (int)p->outSize()));
  }
  uint16_t outSize() { USBHIDParser *p = parser; return p ? p->outSize() : 0; }
protected:
  hidclaim_t claim_collection(USBHIDParser *drv, Device_t *dev, uint32_t usage) override {
    if (dev->idVendor != VID || dev->idProduct != PID || usage != USAGE_FULL || mydevice) return CLAIM_NO;
    mydevice = dev; parser = drv; since = millis();
    return CLAIM_INTERFACE;
  }
  void disconnect_collection(Device_t *) override { mydevice = nullptr; parser = nullptr; }
  bool hid_process_in_data(const Transfer_t *t) override {
    pushRaw(2, t);
    PenEvent e;
    if (padDecode((const uint8_t *)t->buffer, t->length, e)) {
      if (e.kind != PEN_NONE) { e.us = micros(); nFull++; events.push(e); }
    }
    else nUnknown++;
    return true;
  }
private:
  USBHIDParser *volatile parser = nullptr;
};

// ---------- standard pen, decoded by the library from the tablet's own description ----------
class StdPen : public USBHIDInput {
public:
  StdPen(USBHost &) { USBHIDParser::driver_ready_for_hid_collection(this); }
protected:
  hidclaim_t claim_collection(USBHIDParser *, Device_t *dev, uint32_t usage) override {
    if (dev->idVendor != VID || dev->idProduct != PID || usage != USAGE_STD || mydevice) return CLAIM_NO;
    mydevice = dev; near = false;
    return CLAIM_REPORT;
  }
  void disconnect_collection(Device_t *) override { mydevice = nullptr; }
  bool hid_process_in_data(const Transfer_t *t) override { pushRaw(1, t); e = PenEvent(); inRange = true; return false; }
  void hid_input_begin(uint32_t, uint32_t, int, int hi) override { top = hi; }
  void hid_input_data(uint32_t usage, int32_t v) override {
    switch (usage) {
      case 0x10030: e.x = scale(v, PAD_MAX_X); break;
      case 0x10031: e.y = scale(v, PAD_MAX_Y); break;
      case 0xD0030: e.p = scale(v, PAD_MAX_P); break;
      case 0xD003D: e.tx = v; break;
      case 0xD003E: e.ty = v; break;
      case 0xD0032: inRange = v; break;
      case 0xD0042: if (v) e.bits |= PEN_TIP; break;
      case 0xD0044: if (v) e.bits |= PEN_BTN1; break;
      case 0xD005A: if (v) e.bits |= PEN_BTN2; break;
      case 0xD0045: if (v) e.bits |= PEN_BTN2; break;     // this tablet reports button 2 as "eraser"
    }
  }
  void hid_input_end() override {
    if (!inRange && !near) return;
    near = inRange; e.kind = inRange ? PEN_POS : PEN_OUT; e.us = micros(); nStd++; events.push(e);
  }
private:
  int32_t scale(int32_t v, int32_t full) { return top > 0 ? (int64_t)v * full / top : v; }
  PenEvent e; int top = 0; bool inRange = false, near = false;
};

USBHost usb;
DeviceSpy spy(usb);                           // must stay first, so that it sees every device
USBHub hub1(usb), hub2(usb);                  // in case the tablet contains a hub
USBHIDParser hid1(usb), hid2(usb), hid3(usb), hid4(usb);
FullPen fullPen(usb);
StdPen stdPen(usb);
Sketch sketch;
Store store;
Ui<Store> ui;
Epaper epaper(sketch);

bool started = false; int tries = 0; uint32_t tryAt = 0, stdAtTry = 0, fullAtTry = 0;

void sendStart() {
  bool viaControl = tries & 1;                // alternate between the two ways to send it
  bool ok = fullPen.start(viaControl);
  Serial.printf("# start command %d sent by %s: %s\n", tries + 1, viaControl || !fullPen.outSize() ? "control request" : "data pipe", ok ? "queued" : "FAILED");
  started = true; tries++; tryAt = millis(); stdAtTry = nStd; fullAtTry = nFull;
}

void describe() {
  if (!spy.vid) { Serial.println("# no USB device has finished connecting yet"); return; }
  Serial.printf("# device %04X:%04X class %02X \"%s\"%s\n", spy.vid, spy.pid, spy.cls, spy.name,
    spy.vid == VID && spy.pid == PID ? " = pen tablet" : spy.cls == 9 ? " = hub" : " (not a 28BD:0914)");
  for (int i = 0; i + 1 < spy.len && spy.desc[i] >= 2 && i + spy.desc[i] <= spy.len; i += spy.desc[i]) {
    const uint8_t *d = spy.desc + i;
    if (d[1] == 4 && d[0] >= 9) Serial.printf("#   interface %d: class %02X/%02X/%02X, %d endpoints\n", d[2], d[5], d[6], d[7], d[4]);
    if (d[1] == 5 && d[0] >= 7) Serial.printf("#     endpoint %02X: %d bytes, interval %d\n", d[2], d[4] | d[5] << 8, d[6]);
  }
}

void status() {
  uint32_t port = USB2_PORTSC1; bool there = port & 1;
  static const char *speeds[4] = {"12", "1.5", "480", "?"};
  const char *mode = nFull != fullAtTry ? "full" : nStd != stdAtTry ? "standard" : "none";
  Serial.printf("S port=%d speed=%s dev=%04X:%04X full=%d std=%d mode=%s packets=%lu unknown=%lu lost=%lu epd=%d frames=%lu framems=%lu undobytes=%lu store=%s\n",
    there, there ? speeds[(port >> 26) & 3] : "0", there ? spy.vid : 0, there ? spy.pid : 0,
    (bool)fullPen, (bool)stdPen, mode, nFull + nStd, nUnknown, events.lost + raws.lost, epaper.ok, epaper.frames, epaper.frameMs, sketch.undoBytes(), store.where);
}

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(115200);
  while (!Serial && millis() < 2000) {}
  Serial.println("# pen tablet reader, waiting for the tablet");
  usb.begin();
  sketch.begin();
  store.begin();
  Serial.printf("# drawings are kept on: %s\n", store.where);
  ui.begin(sketch, store, []() -> uint32_t { return millis(); });
  epaper.begin([](const void *) { service(); });
}

void loop() {
  service();
  ui.run();
  epaper.update();
}

// Everything except drawing. Also runs while the display is busy.
void service() {
  usb.Task();

  if (!(USB2_PORTSC1 & 1)) spy.vid = spy.pid = 0;
  if (spy.fresh) { spy.fresh = false; describe(); }

  // Start full pen mode shortly after connecting; again only if the pen still talks the standard way.
  if (!fullPen) { started = false; tries = 0; }
  else if (!started) { if (millis() - fullPen.since > 200) sendStart(); }
  else if (nFull == fullAtTry && nStd - stdAtTry > 20 && tries < 6 && millis() - tryAt > 1000) sendStart();

  PenEvent e;
  for (int n = 0; n < 32 && events.pop(e); n++) {
    epaper.add(e);
    digitalWriteFast(LED_BUILTIN, e.kind == PEN_POS);
    if (e.kind == PEN_POS) Serial.printf("P,%lu,%ld,%ld,%ld,%d,%d,%d\n", e.us, e.x, e.y, e.p, e.tx, e.ty, e.bits);
    if (e.kind == PEN_OUT) Serial.printf("O,%lu\n", e.us);
    if (e.kind == PEN_KEYS) Serial.printf("K,%lu,%lu\n", e.us, e.keys);
  }
  Raw r;
  for (int n = 0; n < 16 && raws.pop(r); n++) {
    Serial.printf("R,%d,", r.itf);
    for (int i = 0; i < r.len; i++) Serial.printf("%02X", r.data[i]);
    Serial.println();
  }

  static elapsedMillis sinceStatus;
  if (sinceStatus >= 1000) { sinceStatus = 0; status(); }

  if (Serial.available()) switch (Serial.read()) {
    case 'i': if (fullPen) sendStart(); else Serial.println("# no 28BD:0914 connected"); break;
    case 'r': rawOn = !rawOn; Serial.printf("# raw data %s\n", rawOn ? "on" : "off"); break;
    case 'd': describe(); break;
  }
}
