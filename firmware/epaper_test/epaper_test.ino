/* Display test: GDEH0576T81 (5.76", 920 x 680, black/white) on a DESPI-C02 adapter and a Teensy 4.1, using SPI1.

   DESPI-C02   3.3V   GND   SDI   SCK   CS   D/C   RES   BUSY       RESE switch: 2.2
   Teensy      3.3V   GND   26    27    7    8     9     10
   SDI and SCK are the fixed SPI1 pins. SPI1 also takes pin 1 (data input, not used here): leave it open.

   Draws the test picture once after start. Serial COMMANDS:  t  test picture    w  white    b  check the BUSY wire */
#include <SPI.h>
#include <GxEPD2_BW.h>

const int PIN_CS = 7, PIN_DC = 8, PIN_RST = 9, PIN_BUSY = 10;
const float PX_PER_MM = 920 / 117.668f;

using Panel = GxEPD2_576_GDEH0576T81;
GxEPD2_BW<Panel, Panel::HEIGHT> display(Panel(PIN_CS, PIN_DC, PIN_RST, PIN_BUSY));
int pictures = 0;

// After a reset the display drives BUSY high (= ready). An open wire follows the Teensy's own weak resistor instead.
bool busyWireOk() {
  pinMode(PIN_RST, OUTPUT);
  digitalWrite(PIN_RST, LOW); delay(10); digitalWrite(PIN_RST, HIGH); delay(100);
  pinMode(PIN_BUSY, INPUT_PULLDOWN); delay(2); bool down = digitalRead(PIN_BUSY);
  pinMode(PIN_BUSY, INPUT_PULLUP); delay(2); bool up = digitalRead(PIN_BUSY);
  pinMode(PIN_BUSY, INPUT);
  Serial.println(down ? "# BUSY: high, display is ready" :
    up ? "# BUSY: OPEN. Check the BUSY wire, 3.3V, GND and the ribbon cable" :
         "# BUSY: stuck low. Check the BUSY and RES wires, 3.3V and the ribbon cable");
  return down;
}

void centered(const char *s, int y, int size) {
  display.setTextSize(size);
  display.setCursor((display.width() - (int)strlen(s) * 6 * size) / 2, y);
  display.print(s);
}

void testPicture() {
  const int W = display.width(), H = display.height();
  display.fillScreen(GxEPD_WHITE);
  display.setTextColor(GxEPD_BLACK);
  display.drawRect(0, 0, W, H, GxEPD_BLACK);              // outermost pixels: all four sides must be visible
  display.drawRect(4, 4, W - 8, H - 8, GxEPD_BLACK);
  display.setTextSize(3);
  display.setCursor(16, 16); display.print("TL");
  display.setCursor(W - 52, 16); display.print("TR");
  display.setCursor(16, H - 40); display.print("BL");
  display.setCursor(W - 52, H - 40); display.print("BR");
  centered("e-paper test", 60, 5);
  centered("GDEH0576T81  920 x 680  SPI1", 115, 2);

  for (int i = 0; i < 5; i++) {                           // checkerboards with 1, 2, 4, 8 and 16 pixel squares
    const int cell = 1 << i, x0 = 80 + i * 158, y0 = 170;
    for (int y = 0; y < 128; y++) for (int x = 0; x < 128; x++)
      if ((x / cell + y / cell) & 1) display.drawPixel(x0 + x, y0 + y, GxEPD_BLACK);
    display.setTextSize(2); display.setCursor(x0, y0 + 138); display.printf("%d px", cell);
  }

  display.fillRect(80, 360, 760, 60, GxEPD_BLACK);
  display.setTextColor(GxEPD_WHITE); centered("white on black", 378, 3); display.setTextColor(GxEPD_BLACK);

  const int x0 = (W - (int)(100 * PX_PER_MM)) / 2;        // 100 mm to check with a ruler
  for (int mm = 0; mm <= 100; mm += 5) display.drawFastVLine(x0 + lroundf(mm * PX_PER_MM), 480, mm % 10 ? 10 : 20, GxEPD_BLACK);
  display.drawFastHLine(x0, 480, lroundf(100 * PX_PER_MM) + 1, GxEPD_BLACK);
  centered("100 mm", 515, 3);

  char s[24]; snprintf(s, sizeof(s), "picture %d", ++pictures);
  centered(s, 590, 3);
}

void show(const char *what) {
  uint32_t t = millis();
  display.display(false);                                 // full refresh; the screen flashes
  t = millis() - t;
  display.hibernate();                                    // high voltage off; the picture stays
  Serial.printf("# %s sent, took %lu ms%s\n", what, t, t < 1000 ? ": TOO FAST, the display did not refresh" : t > 9000 ? ": TOO SLOW, the display stayed busy" : "");
}

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(115200);
  while (!Serial && millis() < 3000) {}
  Serial.println("# e-paper test, commands: t w b");
  busyWireOk();
  display.epd2.selectSPI(SPI1, SPISettings(4000000, MSBFIRST, SPI_MODE0));
  display.init(115200);                                   // prints the library's timing messages too
  display.setRotation(0);
  display.setTextWrap(false);
  testPicture(); show("test picture");
}

void loop() {
  digitalWriteFast(LED_BUILTIN, millis() % 1000 < 100);   // blinks while waiting: pin 13 is free
  if (Serial.available()) switch (Serial.read()) {
    case 't': testPicture(); show("test picture"); break;
    case 'w': display.fillScreen(GxEPD_WHITE); show("white"); break;
    case 'b': busyWireOk(); break;
  }
}
