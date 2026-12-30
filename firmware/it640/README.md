# XPPen Deco 640 (IT640) on a Teensy 4.1

Reads the pen through the Teensy's USB host port and shows it in the browser. Not yet tried with a real tablet.

## Wiring
Solder 5 pins to the USB host pads of the Teensy 4.1 and add a USB host cable (USB-A socket).

| Teensy pad | usual wire color |
|---|---|
| 5V | red |
| D- | white |
| D+ | green |
| GND | black |
| GND | black or shield |

Check the colors with a multimeter: swapped 5V and GND can destroy the tablet.
Plug the tablet in with its own USB-C to USB-A cable, and the Teensy into the PC with its Micro USB port.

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
| Not an IT640 | the shown USB ID differs from 28BD:2904, so it is another model or version |
| Standard pen mode only | "Restart pen mode"; pen data still works, but save a log with raw data on |

Debug build, prints every step of the USB library:

    pio run -d firmware/it640 -e debug -t upload
    .venv/bin/python viewer/server.py --record usb_debug.log

## Test through the e-paper
Hold the pen still and note the wobble, first on the bare tablet, then through the unpowered display. Then draw slow
diagonal lines near all four edges of the dashed outline and look for waves, gaps or lost pressure.
