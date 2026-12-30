# `emr_tile.kicad_sch` — EMR pen sensor tile

One of three identical tiles behind a 4.26" 480x800 e-paper display (55.68 x 92.8 mm active area).
Tiles repeat every 35.5 mm along the display's long side and overlap by 12 mm; the middle tile sits
one board thickness (0.8 mm) lower. Each tile has 5 X coils and 3 Y coils, 4 turns each, one ADG728
per tile. All coil returns join VMID (1.65 V) through net ties, so DRC can tell the coils apart.

The coils are copper drawn by `coil_layout.py`; rebuild everything with `build.sh`.

## Lib imports

| Lib ID | Source |
|---|---|
| `Connector_Generic:Conn_01x09` | `${KS}/Connector_Generic.kicad_sym` |
| `Device:NetTie_2` | `${KS}/Device.kicad_sym` |

### 2.1 Active components and connectors

| Ref | Value | Description | KiCad Symbol | KiCad Footprint |
|---|---|---|---|---|
| J1 | Conn_01x09 | coils to ADG728 S1..S8, VMID | `Connector_Generic:Conn_01x09` | `Connector_PinHeader_2.54mm:PinHeader_1x09_P2.54mm_Vertical` |
| NT1 | NetTie | X1 return to VMID | `Device:NetTie_2` | `NetTie:NetTie-2_SMD_Pad0.5mm` |
| NT2 | NetTie | X2 return to VMID | `Device:NetTie_2` | `NetTie:NetTie-2_SMD_Pad0.5mm` |
| NT3 | NetTie | X3 return to VMID | `Device:NetTie_2` | `NetTie:NetTie-2_SMD_Pad0.5mm` |
| NT4 | NetTie | Y1 return to VMID | `Device:NetTie_2` | `NetTie:NetTie-2_SMD_Pad0.5mm` |
| NT5 | NetTie | Y2 return to VMID | `Device:NetTie_2` | `NetTie:NetTie-2_SMD_Pad0.5mm` |
| NT6 | NetTie | Y3 return to VMID | `Device:NetTie_2` | `NetTie:NetTie-2_SMD_Pad0.5mm` |
| NT7 | NetTie | X4 return to VMID | `Device:NetTie_2` | `NetTie:NetTie-2_SMD_Pad0.5mm` |
| NT8 | NetTie | X5 return to VMID | `Device:NetTie_2` | `NetTie:NetTie-2_SMD_Pad0.5mm` |

### 3.1 Header (J1) — pin-by-pin

| Pin | Name | Net |
|---|---|---|
| 1 | X1 | `COIL_X1` |
| 2 | X2 | `COIL_X2` |
| 3 | X3 | `COIL_X3` |
| 4 | Y1 | `COIL_Y1` |
| 5 | VMID | `VMID` |
| 6 | Y2 | `COIL_Y2` |
| 7 | Y3 | `COIL_Y3` |
| 8 | X4 | `COIL_X4` |
| 9 | X5 | `COIL_X5` |

## Passive wiring

| Ref | Pin 1 | Pin 2 |
|---|---|---|
| NT1 | `COIL_X1` | `VMID` |
| NT2 | `COIL_X2` | `VMID` |
| NT3 | `COIL_X3` | `VMID` |
| NT4 | `COIL_Y1` | `VMID` |
| NT5 | `COIL_Y2` | `VMID` |
| NT6 | `COIL_Y3` | `VMID` |
| NT7 | `COIL_X4` | `VMID` |
| NT8 | `COIL_X5` | `VMID` |

## Stackup

| Copper layer | Copper weight | Purpose |
|---|---|---|
| `F.Cu` | 2 oz | runs along Y |
| `B.Cu` | 2 oz | runs along X |

### Stackup options

| Option | Value |
|---|---|
| Board thickness | 0.8 mm |
| Copper finish | ENIG |

## Net classes

| Class | Track width | Clearance | Via diameter | Via drill | Nets |
|---|---|---|---|---|---|
| `Default` | 0.18 mm | 0.1524 mm | 0.59 mm | 0.28 mm | — |
