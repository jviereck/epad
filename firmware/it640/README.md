# XPPen 6 inch PenTablet (28BD:0914) on a Teensy 4.1

Reads the pen through the Teensy's USB host port, draws with it on the e-paper and shows it in the browser.

Area 160 x 100 mm in 0.005 mm steps (32000 x 20000), pressure 0..8191, about 200 packets per second, no tilt.

## Wiring the tablet
Solder 5 pins to the USB host pads of the Teensy 4.1 and add a USB host cable (USB-A socket).

| Teensy pad | usual wire color |
|---|---|
| 5V | red |
| D- | white |
| D+ | green |
| GND | black |
| GND | black or shield |

Check the colors with a multimeter: swapped 5V and GND can destroy the tablet.
Plug the tablet in with its own USB cable, and the Teensy into the PC with its Micro USB port.

## Wiring the e-paper
GDEH0576T81 (5.76", 920 x 680) on a DESPI-C02 with its RESE switch at 2.2. It is rotated by 180 degrees and its
picture starts 5.5 mm right of the pen area's lower left corner and 0.5 mm below it (`EPD_LEFT_MM`, `EPD_BOTTOM_MM` in `epaper.h`).

| DESPI-C02 | 3.3V | GND | SDI | SCK | CS | D/C | RES | BUSY |
|---|---|---|---|---|---|---|---|---|
| Teensy | 3.3V | GND | 26 | 27 | 7 | 8 | 9 | 10 |

This is SPI1, which also takes pin 1: leave it open. The `emr_driver` v3 board has other pins on its display header.
`pio run -d firmware/epaper_test -t upload` loads a test picture that checks this wiring.

## Drawing
The tip draws. While the lower pen button is held, a 3 mm ring shows the eraser, and the tip erases. The buttons at the top:

| Button | Does |
|---|---|
| Save | asks for a name and saves the drawing; replaces an existing one after a second press |
| Load | shows the saved drawings; first keeps the current one as `autobackup`, unless the page is empty |
| Undo, Redo | up to 10 steps: strokes, erasing, Clear and Load. Fewer if they are very large (they share 40 KB) |
| Clear | empties the page |

Drawings are kept in the folder `epad` on a microSD card if one is inserted at startup, else in the Teensy's own flash. Loading
new firmware may erase the flash, so use a card for drawings you want to keep. An unsaved drawing is lost without power.

The buttons are gray, because gray needs only 2 short refreshes ("pulses") of 77 ms, the black of the drawing 8. When the pen has
been away for 2 seconds after a change, the display flashes once, which settles the black and removes shadows. **The pulses are
experimental and not from the manufacturer; they could leave permanent marks on the panel.** `pulse_lut.h` names the source and
its license.

| File | Holds |
|---|---|
| `canvas.h` | the three shades and which pixels the next pulse drives |
| `history.h`, `sketch.h` | undo; the pen, eraser and file format |
| `ui.h`, `lv_conf.h` | buttons and panels, made with LVGL 9.6 |
| `store.h`, `epaper.h` | files; the display and its position on the tablet |

`sh test/run_ui.sh [folder]` tests all but the last row on the PC with a simulated display, and saves screenshots to the folder.

## Run (from the project folder)
    pio run -d firmware/it640 -t upload          # load the firmware
    .venv/bin/python viewer/server.py            # opens http://127.0.0.1:8640

Without hardware: `.venv/bin/python viewer/server.py --replay viewer/sample.log`
Save a session: add `--record run.log`, play it back with `--replay run.log`.
Close other serial monitors first; only one program can use the port.

## If a connection step stays open
| Stops at | Try |
|---|---|
| Teensy | a USB cable that carries data; press the button on the Teensy |
| USB device on the Teensy | wiring: 5V, GND, D+ and D- |
| Device does not finish connecting | swap D+ and D-; then load the debug build (below) and save the log |
| Not a 28BD:0914 | the shown USB ID differs, so it is another model or version |
| Standard pen mode only | "Restart pen mode"; pen data still works, but save a log with raw data on |

Debug build, prints every step of the USB library:

    pio run -d firmware/it640 -e debug -t upload
    .venv/bin/python viewer/server.py --record usb_debug.log

## Test through the e-paper
Hold the pen still and note the wobble, first on the bare tablet, then through the unpowered display. Then draw slow
diagonal lines near all four edges of the dashed outline and look for waves, gaps or lost pressure.
