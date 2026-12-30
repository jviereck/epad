"""Writes emr_driver.kicad_sch.md, the parts library and the placement: the electronics for one to three emr_flat tiles.
  md | place <file> | bom | with KiCad python: blank <pcb> | hand <pcb> | split <pcb> <copy> | merge <pcb> <copy> | zones <pcb>
All analog and power tracks are laid by hand(); freerouting only sees the control and display lines, on a copy with the analog area closed off.
Board corner at (50, 49.2); mm, y down."""
import json, sys
from parts import buy
X0, Y0, W, HGT = 50.0, 49.2, 80.0, 40.8
CX = [68.0, 85.0, 104.0]                                   # sensor connector centres
TOP = "VIN GND +3V3 TX_LOGIC (NC) (NC) (NC) LISTEN (NC) (NC) (NC) (NC) ADC DISP_SCK GND A0 A1 A2 EN_1A EN_1B EN_2A EN_2B EN_3A EN_3B".split()
TOPN = "VIN GND 3V3 23 22 21 20 19 18 17 16 15 14 13 GND 41 40 39 38 37 36 35 34 33".split()
BOT = "GND (NC) (NC) (NC) (NC) (NC) (NC) (NC) DISP_BUSY DISP_RST DISP_DC DISP_CS DISP_MOSI (NC) (NC)".split() + ["(NC)"]*9
BOTN = "GND 0 1 2 3 4 5 6 7 8 9 10 11 12 3V3 24 25 26 27 28 29 30 31 32".split()
PS, R6, C6 = "Connector_PinSocket_2.54mm:PinSocket_1x24_P2.54mm_Vertical", "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric"
act, pins, pas, wire, pos = [], {}, [], [], {}
def A(ref, val, sym, fp, desc, p, x, y, a=0, mpn=""): act.append((ref, val, desc, sym, fp, mpn)); pins[ref] = p; pos[ref] = (x, y, a)
def P(ref, val, n1, n2, x, y, a=0, fp="", sym="", why=""): pas.append((ref, val, fp, sym, why)); wire.append((ref, n1, n2)); pos[ref] = (x, y, a)
CABLE = "+3V3A GND A0 A1 A2 EN_A EN_B VMID BUS VMID".split()   # same order as emr_flat J1
DY = -16.5                                                  # analog parts were laid out for a taller board
for t in range(3):
    n = t + 1
    A(f"J{n}", f"SENSOR {n}", "Connector_Generic_MountingPin:Conn_01x10_MountingPin", "Connector_JST:JST_SH_SM10B-SRSS-TB_1x10-1MP_P1.00mm_Horizontal", f"10-way JST SH socket for sensor board {n}", [(i+1, c, c.replace("EN_", f"EN_{n}")) for i, c in enumerate(CABLE)] + [("MP", "MP", "GND")], CX[t], 52.6, 180, "SM10B-SRSS-TB(LF)(SN)")
A("J4", "TEENSY ANALOG SIDE", "Connector_Generic:Conn_01x24", PS, "Teensy 4.1, VIN..33 row", [(i+1, TOPN[i], TOP[i]) for i in range(24)], 54, 71.5, 90)
A("J5", "TEENSY DIGITAL SIDE", "Connector_Generic:Conn_01x24", PS, "Teensy 4.1, GND..32 row", [(i+1, BOTN[i], BOT[i]) for i in range(24)], 54, 86.74, 90)
A("J6", "DISPLAY", "Connector_Generic:Conn_01x08", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", "jumper wires to the DESPI-C02", list(zip(range(1, 9), "3V3 GND SDI SCK CS DC RST BUSY".split(), "+3V3 GND DISP_MOSI DISP_SCK DISP_CS DISP_DC DISP_RST DISP_BUSY".split())), 118.5, 69)
A("U7", "SN74AC244PW", "74xx:74LS244", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm", "transmit driver", [(1, "1OE", "GND"), (19, "2OE", "+3V3"), (10, "GND", "GND"), (20, "VCC", "+3V3")] + [(k, "1A", "TX_LOGIC") for k in (2, 4, 6, 8)] + [(k, "2A", "GND") for k in (11, 13, 15, 17)] + [(k, "1Y", f"TX{i+1}") for i, k in enumerate((18, 16, 14, 12))] + [(k, "2Y", "(NC)") for k in (3, 5, 7, 9)], 61, 80, 0, "SN74AC244PWR")
A("U8", "TMUX1119DBV", "epad:TMUX1119DBV", "Package_TO_SOT_SMD:SOT-23-6", "amplifier input: VMID while sending, BUS while listening", [(1, "SEL", "LISTEN"), (2, "VDD", "+3V3A"), (3, "GND", "GND"), (4, "S1", "VMID"), (5, "D", "AMP_IN"), (6, "S2", "BUS")], 83.5, 79, 0, "TMUX1119DBVR")
for u, i, m, o, x in (("U9", "AMP_IN", "FB1", "AMP1", 91), ("U10", "AMP1", "FB2", "AMP2", 100)):
    A(u, "OPA354DBV", "Amplifier_Operational:OPA365xxDBV", "Package_TO_SOT_SMD:SOT-23-5", "100 MHz amplifier (OPA365 also fits)", [(1, "OUT", o), (2, "V-", "GND"), (3, "+IN", i), (4, "-IN", m), (5, "V+", "+3V3A")], x, 79, 0, "OPA354AIDBVR")
A("JP1", "HIGH GAIN", "Connector_Generic:Conn_01x02", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "fitted = x36, open = x12", [(1, "a", "GAIN_LO"), (2, "b", "VMID")], 108.6, 83.44, 180)
for i in range(4): P(f"R_TX{i+1}", "270", f"TX{i+1}", "TX_SUM", 68, 76.6 + 2*i, why="four in parallel = 68 ohm; shares the load between driver outputs")
P("L_TX", "22uH", "TX_SUM", "TX_LC", 73.2, 79.6, 0, "Inductor_SMD:L_1210_3225Metric", "Device:L", ">= 100 mA, < 2 ohm")
P("C_TX", "3.9nF C0G", "TX_LC", "BUS", 77.8, 79.6, 0, "Capacitor_SMD:C_0805_2012Metric")
P("C_U7", "100nF", "+3V3", "GND", 60, 75.2); P("R_PD1", "100k", "TX_LOGIC", "GND", 61, 85); P("R_PD2", "100k", "LISTEN", "GND", 74, 85)
P("C_U8", "100nF", "+3V3A", "GND", 81.6, 75.6, 180); P("C_U9", "100nF", "+3V3A", "GND", 91, 75.6, 180); P("C_U10", "100nF", "+3V3A", "GND", 100, 75.6, 180)
P("R_F1", "1.1k", "AMP1", "FB1", 91, 82.2); P("R_G1", "220", "FB1", "VMID", 91, 84.2, 180)
P("R_F2", "1.1k", "AMP2", "FB2", 100, 82.2); P("R_G2", "1k", "FB2", "VMID", 100, 84.2, 180); P("R_G3", "270", "FB2", "GAIN_LO", 103.6, 84.2)
P("R_ADC", "47", "AMP2", "ADC", 104.9, 81.5, 0); P("C_ADC", "220pF C0G", "ADC", "GND", 84.5, 85.0, 180)
P("R_V1", "1k", "+3V3A", "VMID", 113, 75.8, 180); P("R_V2", "1k", "VMID", "GND", 113, 77.4); P("C_V1", "22uF", "VMID", "GND", 113, 79.5, 0, "Capacitor_SMD:C_0805_2012Metric"); P("C_V3", "1uF", "VMID", "GND", 85.3, 82.8, 180, why="local VMID reservoir at the amplifier input"); P("C_V2", "100nF", "VMID", "GND", 113, 81.5)
P("FB1", "600R@100MHz", "+3V3", "+3V3A", 57.2, 73.4, 0, "Inductor_SMD:L_0603_1608Metric", "Device:FerriteBead"); P("C_P1", "10uF", "+3V3", "GND", 54.2, 82.6, 0, "Capacitor_SMD:C_0805_2012Metric"); P("C_P2", "10uF", "+3V3A", "GND", 95.5, 75.75, 0, "Capacitor_SMD:C_0805_2012Metric")
TPS = ((121.5, 78.5), (112.0, 84.1), (75.2, 76.0), (103.9, 78.7))
for i, n in enumerate(("GND", "VMID", "BUS", "AMP2")): A(f"TP{i+1}", n, "Connector:TestPoint", "TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm", "scope point", [(1, "1", n)], *TPS[i])
for i, (x, y) in enumerate(((53.2, 53.2), (126.8, 53.2), (126.8, 86.8))): A(f"H{i+1}", "M2.5", "Mechanical:MountingHole", "MountingHole:MountingHole_2.7mm_M2.5", "mounting", [], x, y)

for r, (x, y, a) in list(pos.items()):                      # move the analog block up
    if not r.startswith("H") and r not in ("J1", "J2", "J3", "J4", "J5", "J6"): pos[r] = (x, round(y + DY, 3), a)

def md():
    row = lambda *c: "| " + " | ".join(str(x) if x != "" else "—" for x in c) + " |\n"; t = lambda *h: row(*h) + "|---"*len(h) + "|\n"; q = lambda s: f"`{s}`" if s else ""
    s = """# `emr_driver.kicad_sch` — electronics for one to three flat pen sensor boards

GENERATED by driver_spec.py: edit that, not this file. A Teensy 4.1 plugs into J4/J5. One transmitter and one amplifier
share the `BUS` net; the two TMUX1108 that choose the coil are on each sensor board. One to three sensor boards plug into J1-J3.
Cycle: send on coil A, stop, switch to coil B, raise LISTEN, sample the pen's ringing.

## Lib imports

""" + t("Lib ID", "Source")
    for sym in sorted({a[3] for a in act} | {p[3] for p in pas if p[3]}): lib = sym.split(":")[0]; s += row(q(sym), q("epad.kicad_sym" if lib == "epad" else f"${{KS}}/{lib}.kicad_sym"))
    s += "\n## Defaults\n\n" + t("Refdes prefix", "Lib ID", "Footprint") + row("`R_`", "`Device:R`", q(R6)) + row("`C_`", "`Device:C`", q(C6)) + row("`FB`", "`Device:FerriteBead`", "`Inductor_SMD:L_0603_1608Metric`") + row("`L_`", "`Device:L`", "`Inductor_SMD:L_1210_3225Metric`")
    s += "\n### 2.1 Active components and connectors\n\n" + t("Ref", "Value", "Description", "KiCad Symbol", "KiCad Footprint", "MPN", "Manufacturer", "DigiKey")
    for r, v, d, y, f, m in act: s += row(r, v, d, q(y), q(f), *map(q, buy(v, f)))
    s += "\n### 2.2 Passives\n\n" + t("Ref", "Value", "Footprint override", "Symbol override", "Function", "MPN", "Manufacturer", "DigiKey")
    for r, v, f, y, w in pas: s += row(r, v, q(f), q(y), w, *map(q, buy(v)))
    for r, p in pins.items():
        if p: s += f"\n### {r} ({r}) — pin-by-pin\n\n" + t("Pin", "Name", "Net") + "".join(row(a, b, n if n == "(NC)" else q(n)) for a, b, n in p)
    s += "\n## Passive wiring\n\n" + t("Ref", "Pin 1", "Pin 2") + "".join(row(r, q(a), q(b)) for r, a, b in wire)
    s += "\n## Stackup\n\n" + t("Copper layer", "Copper weight", "Purpose") + row("`F.Cu`", "1 oz", "signals") + row("`B.Cu`", "1 oz", "ground, some signals") + "\n### Stackup options\n\n" + t("Option", "Value") + row("Board thickness", "1.6 mm") + row("Copper finish", "ENIG")
    s += "\n## Net classes\n\n" + t("Class", "Track width", "Clearance", "Via diameter", "Via drill", "Nets") + row("`Default`", "0.2 mm", "0.16 mm", "0.6 mm", "0.3 mm", "") + row("`Power`", "0.4 mm", "0.16 mm", "0.6 mm", "0.3 mm", "`/VMID`, `/BUS`, `/+3V3`, `/+3V3A`, `GND`")
    return s
SYM = '''(kicad_symbol_lib (version 20231120) (generator "epad")
 (symbol "TMUX1119DBV" (in_bom yes) (on_board yes)
  (property "Reference" "U" (at 0 8.89 0) (effects (font (size 1.27 1.27))))
  (property "Value" "TMUX1119DBV" (at 0 6.35 0) (effects (font (size 1.27 1.27))))
  (property "Footprint" "Package_TO_SOT_SMD:SOT-23-6" (at 0 -8.89 0) (effects (font (size 1.27 1.27)) hide))
  (property "Datasheet" "https://www.ti.com/lit/ds/symlink/tmux1119.pdf" (at 0 -11.43 0) (effects (font (size 1.27 1.27)) hide))
  (symbol "TMUX1119DBV_0_1" (rectangle (start -7.62 5.08) (end 7.62 -5.08) (stroke (width 0.254) (type default)) (fill (type background))))
  (symbol "TMUX1119DBV_1_1"
''' + "".join(f'   (pin {t} line (at {x} {y} {a}) (length 2.54) (name "{n}" (effects (font (size 1.27 1.27)))) (number "{k}" (effects (font (size 1.27 1.27)))))\n' for k, n, t, x, y, a in
  ((1, "SEL", "input", -10.16, 2.54, 0), (2, "VDD", "power_in", -10.16, 0, 0), (3, "GND", "power_in", -10.16, -2.54, 0), (4, "S1", "passive", 10.16, -2.54, 180), (5, "D", "passive", 10.16, 0, 180), (6, "S2", "passive", 10.16, 2.54, 180))) + "  )\n )\n)\n"

def blank(path):
    import pcbnew as p
    mm = p.FromMM; b = p.NewBoard(path); b.SetCopperLayerCount(2); ds = b.GetDesignSettings()
    ds.m_TrackMinWidth = mm(.1524); ds.m_MinClearance = mm(.1524); ds.m_ViasMinSize = mm(.508); ds.m_MinThroughDrill = mm(.254)
    ds.m_ViasMinAnnularWidth = mm(.127); ds.m_CopperEdgeClearance = mm(.381); ds.m_HoleToHoleMin = mm(.25); ds.m_HoleClearance = mm(.2)
    ds.m_MinResolvedSpokes = 1                              # every ground pad is also tied by a routed track
    V = lambda x, y: p.VECTOR2I(mm(x), mm(y)); r = p.PCB_SHAPE(b, p.SHAPE_T_RECT); e = 0.2           # routed inside a smaller outline, zones() restores the real one
    r.SetStart(V(X0+e, Y0+e)); r.SetEnd(V(X0+W-e, Y0+HGT-e)); r.SetLayer(p.Edge_Cuts); r.SetWidth(mm(.1)); b.Add(r)
    def text(t, x, y, z=1.0):
        q = p.PCB_TEXT(b); q.SetText(t); q.SetPosition(V(x, y)); q.SetTextSize(p.VECTOR2I(mm(z), mm(z))); q.SetTextThickness(mm(.15)); q.SetLayer(p.F_SilkS); b.Add(q)
    text("TEENSY 4.1", 84, 77.5, 1.5); text("< USB THIS END", 62, 80); text("EMR DRIVER v3", 100, 81)
    for i, x in enumerate(CX): text(f"SENSOR {i+1}", x + 1.6, 57.2, .8)
    for i, n in enumerate("3V3 GND SDI SCK CS DC RST BUSY".split()): text(n, 122.6, 69 + 2.54*i, .9)
    text("DISPLAY", 114.8, 89, .8); text("HIGH GAIN", 108.0, 58.9, .8)
    for i, n in enumerate(("GND", "VMID", "BUS", "AMP")): text(n, *((121.5, 59.9), (114.9, 67.9), (75.2, 57.2), (106.6, 61.4))[i], .8)
    p.SaveBoard(path, b)

# Hand-laid copper, board mm. (net, layer, width, points); H(...) also takes vias as V.append((net, x, y)).
T, V = [], []
def H(net, w, *pts, l="F"): T.append((net, l, w, pts))
def via(net, *pts): V.extend((net, x, y) for x, y in pts)
def layout():
    # BUS (top) runs right above VMID (bottom) so the coil current's loop stays small
    H("BUS", .4, (CX[0]-3.5, 58.1), (CX[2]-3.5, 58.1)); H("VMID", .4, (CX[0]-4.5, 58.1), (CX[2]-2.5, 58.1), l="B")
    for c in CX:                                             # JST SH: opening at the board edge, pin 1 on the right
        H("BUS", .4, (c-3.5, 54.6), (c-3.5, 58.1))
        for x in (c-4.5, c-2.5): H("VMID", .4, (x, 54.6), (x, 56.7)); H("VMID", .4, (x, 56.7), (x, 58.1), l="B"); via("VMID", (x, 56.7))
        H("+3V3A", .4, (c+4.5, 54.6), (c+4.5, 52.1)); H("GND", .4, (c+3.5, 54.6), (c+3.5, 52.95)); via("GND", (c+3.5, 52.95))
    # transmitter
    H("+3V3", .4, (59.08, 71.5), (59.08, 69.8), (53.95, 69.8), (53.25, 69.1), (53.25, 58.7), (56.41, 58.7), (59.23, 58.7), (59.23, 59.65), (63.86, 59.65), (63.86, 61.23)); H("+3V3", .4, (56.41, 56.9), (56.41, 58.7))
    H("GND", .4, (55.15, 66.1), (56.58, 66.1), (56.9, 66.42), (58.14, 66.42)); H("GND", .4, (56.9, 60.58), (58.14, 60.58)); H("GND", .4, (60.77, 58.7), (62.2, 58.7)); via("GND", (56.9, 66.42), (56.9, 60.58), (62.2, 58.7), (61.6, 63.83), (61.6, 65.12), (63.3, 68.5))
    H("GND", .3, (62.6, 62.52), (62.6, 66.42)); H("GND", .4, (61.83, 68.5), (63.3, 68.5))
    for y in (62.52, 63.83, 65.12, 66.42): H("GND", .3, (63.86, y), (61.6 if y in (63.83, 65.12) else 62.6, y))
    for y in (61.23, 62.52, 63.83, 65.12): H("TX_LOGIC", .2, (58.14, y), (59.5, y))
    H("TX_LOGIC", .2, (59.5, 61.23), (59.5, 67.83), (60.17, 68.5), (60.17, 69.4), (61.62, 70.85), (61.62, 71.5))
    for n, y, r in ((1, 61.88, 60.1), (2, 63.18, 62.1), (3, 64.47, 64.1), (4, 65.78, 66.1)): d = abs(y-r); H(f"TX{n}", .2, (63.86, y), (67.17-d, y), (67.17, r))
    H("TX_SUM", .3, (68.83, 60.1), (68.83, 66.1)); H("TX_SUM", .4, (68.83, 64.1), (70.8, 64.1), (71.8, 63.1)); H("TX_LC", .4, (74.6, 63.1), (76.85, 63.1)); H("BUS", .4, (78.75, 63.1), (78.75, 58.1)); H("BUS", .4, (75.2, 59.5), (75.2, 58.1))
    # input switch
    H("LISTEN", .2, (71.78, 71.5), (71.78, 69.89), (73.17, 68.5), (73.17, 67.0), (79.4, 67.0), (80.9, 65.5), (80.9, 61.55), (82.36, 61.55)); H("GND", .4, (74.83, 68.5), (76.2, 68.5)); via("GND", (76.2, 68.5))
    H("BUS", .4, (84.64, 61.55), (85.4, 61.55), (85.6, 61.35), (85.6, 58.1)); H("GND", .4, (82.36, 63.45), (82.36, 64.75)); via("GND", (82.36, 64.75))
    H("AMP_IN", .2, (84.64, 62.5), (86.0, 62.5), (86.95, 63.45), (89.86, 63.45))
    H("VMID", .4, (84.64, 63.45), (86.09, 64.9), (87.4, 64.9), (87.4, 68.9), (111.3, 68.9), (112.0, 68.2), (112.0, 67.6), (112.17, 65.0), (112.05, 63.0), (112.17, 60.9), (112.17, 59.3)); H("VMID", .4, (87.4, 58.1), (87.4, 64.9), l="B"); via("VMID", (87.4, 64.9)); H("VMID", .4, (86.08, 66.3), (87.4, 66.3)); H("GND", .4, (84.52, 66.3), (83.2, 66.3)); via("GND", (83.2, 66.3))
    H("VMID", .4, (87.4, 67.7), (90.17, 67.7)); H("VMID", .4, (99.17, 67.7), (99.17, 68.9)); H("VMID", .4, (108.6, 64.4), (110.65, 64.4), (112.05, 63.0))
    # two amplifier stages, same shape
    for x, out in ((91, "AMP1"), (100, "AMP2")):
        fb = "FB1" if x == 91 else "FB2"
        H(out, .2, (x-1.14, 61.55), (x, 61.55), (x, 64.45)); H(out, .2, (x, 64.45), (x, 64.87), (x-.83, 65.7)); via(out, (x, 64.45), (x+2.4, 64.45)); H(out, .2, (x, 64.45), (x+2.4, 64.45), l="B")
        H(fb, .2, (x+1.14, 63.45), (x+1.14, 65.39), (x+.83, 65.7), (x+.83, 67.7)); H("GND", .3, (x-1.14, 62.5), (x-2.3, 62.5), (x-2.4, 62.4)); via("GND", (x-2.4, 62.4))
        H("+3V3A", .4, (x+1.14, 61.55), (x+1.14, 60.35)); H("+3V3A", .4, (x+.78, 59.1), (x+.78, 60.35))
    H("AMP1", .2, (93.4, 64.45), (97.4, 64.45), (98.4, 63.45), (98.86, 63.45)); H("AMP2", .2, (102.4, 64.45), (103.52, 64.45), (104.07, 65.0)); H("AMP2", .2, (103.52, 64.45), (103.9, 64.07), (103.9, 62.2))
    H("FB2", .2, (100.83, 67.7), (102.77, 67.7)); H("GAIN_LO", .2, (104.43, 67.7), (107.84, 67.7), (108.6, 66.94))
    H("ADC", .2, (105.73, 65.0), (106.3, 65.57), (106.3, 66.1)); H("ADC", .2, (106.3, 66.1), (106.3, 69.9), l="B"); via("ADC", (106.3, 66.1), (106.3, 69.9)); H("ADC", .2, (106.3, 69.9), (85.98, 69.9), (85.28, 69.2), (85.28, 68.5)); H("ADC", .2, (84.48, 71.5), (84.48, 70.0), (85.28, 69.2)); H("GND", .4, (83.72, 68.5), (82.3, 68.5)); via("GND", (82.3, 68.5))
    # filtered supply: under the sensor connectors, down at the right, back along the amplifiers
    H("+3V3A", .4, (57.99, 56.9), (57.99, 52.7), (58.59, 52.1), (109.5, 52.1), (109.5, 60.35), (86.4, 60.35)); H("+3V3A", .4, (86.4, 60.35), (84.3, 60.35), l="B"); via("+3V3A", (86.4, 60.35), (84.3, 60.35))
    H("+3V3A", .4, (82.38, 59.1), (82.38, 60.35), (84.3, 60.35)); H("+3V3A", .3, (83.5, 60.35), (83.5, 62.5), (82.36, 62.5)); H("+3V3A", .4, (109.5, 57.5), (113.23, 57.5), (113.83, 58.1), (113.83, 59.3)); H("+3V3A", .4, (94.55, 59.25), (94.55, 60.35))
    H("GND", .4, (80.82, 59.1), (79.9, 59.1)); H("GND", .4, (90.22, 59.1), (89.0, 59.1)); H("GND", .4, (96.45, 59.25), (97.75, 59.25), (97.9, 59.1), (99.22, 59.1)); H("GND", .4, (113.83, 60.9), (113.95, 63.0), (113.78, 65.0), (113.9, 66.5))
    via("GND", (79.9, 59.1), (89.0, 59.1), (97.75, 59.25), (113.9, 66.5), (76.5, 51.0), (94.5, 51.0), (95.5, 62.4), (95.5, 66.8), (70.4, 67.6), (78.6, 65.4))

ANALOG = [(50.6, 56.2, 61.5, 70.4), (61.5, 58.4, 114.5, 70.4)]        # x0, y0, x1, y1: closed to the router on both layers

def hand(path):
    import pcbnew as p
    layout(); b = p.LoadBoard(path); mm = p.FromMM; P2 = lambda q: p.VECTOR2I(mm(q[0]), mm(q[1])); net = lambda n: b.FindNet(n) or b.FindNet("/" + n)
    for n, l, w, pts in T:
        for a, c in zip(pts, pts[1:]):
            t = p.PCB_TRACK(b); t.SetStart(P2(a)); t.SetEnd(P2(c)); t.SetWidth(mm(w)); t.SetLayer(p.F_Cu if l == "F" else p.B_Cu); t.SetNet(net(n)); t.SetLocked(True); b.Add(t)
    for n, x, y in V:
        t = p.PCB_VIA(b); t.SetPosition(P2((x, y))); t.SetWidth(mm(.6)); t.SetDrill(mm(.3)); t.SetNet(net(n)); t.SetLocked(True); b.Add(t)
    p.SaveBoard(path, b)

def split(path, copy):                                      # board for the router: only the nets it must route, everything else closed off
    import pcbnew as p
    b = p.LoadBoard(path); mm = p.FromMM
    layout(); mine = {n for n, *_ in T} | {"GND"}         # finished nets: the router sees them only as obstacles
    for t in list(b.GetTracks()): b.Delete(t)
    for f in b.GetFootprints():
        for d in f.Pads():
            if d.GetNetname().lstrip("/") in mine and not (d.GetNetname() == "/+3V3" and f.GetReference() in ("J4", "J6")): d.SetNetCode(0)
    boxes = []
    for x0, y0, x1, y1 in ((a+.38, b+.38, c-.38, d-.38) for a, b, c, d in ANALOG):   # apcb grows them by 0.38; small overlapping tiles: the router ignored one big area on F.Cu
        nx, ny = round((x1-x0)/3), round((y1-y0)/3); dx, dy = (x1-x0)/nx, (y1-y0)/ny
        boxes += [(x0+i*dx, y0+j*dy, min(x1, x0+(i+1)*dx+.2), min(y1, y0+(j+1)*dy+.2)) for i in range(nx) for j in range(ny)]
    boxes = [(q, "FB") for q in boxes] + [((x-.15, y-.15, x+.15, y+.15), "FB") for n, x, y in V if y < 58.4] + [((50.6, 49.6, 114.0, 53.0), "B")]   # last one: unbroken ground strip along the top edge
    for n, l, w, pts in T:
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if min(ya, yb) < 58.4: boxes.append(((min(xa, xb)-.02, min(ya, yb)-.02, max(xa, xb)+.02, max(ya, yb)+.02), l))
    for (x0, y0, x1, y1), sides in boxes:
        z = p.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        s = p.LSET(); [s.AddLayer(p.F_Cu if q == "F" else p.B_Cu) for q in sides]; z.SetLayerSet(s); o = z.Outline(); o.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): o.Append(mm(x), mm(y))
        b.Add(z)
    p.SaveBoard(copy, b)

def merge(path, copy):                                      # bring back only what the router added
    import pcbnew as p
    layout(); mine = {n for n, *_ in T} - {"+3V3"}; b = p.LoadBoard(path); c = p.LoadBoard(copy); n = 0; bad = set()
    have = {(t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y) for t in b.GetTracks()}
    for t in c.GetTracks():
        name = t.GetNetname()
        if name.lstrip("/") in mine or (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y) in have: continue
        if t.GetClass() == "PCB_VIA": q = p.PCB_VIA(b); q.SetPosition(t.GetPosition()); q.SetWidth(mm := p.FromMM(.6)); q.SetDrill(t.GetDrillValue())
        elif t.GetLength() < p.FromMM(.02): continue
        else: q = p.PCB_TRACK(b); q.SetStart(t.GetStart()); q.SetEnd(t.GetEnd()); q.SetWidth(t.GetWidth()); q.SetLayer(t.GetLayer())
        for k in range(21):
            x, y = (p.ToMM(getattr(t.GetStart(), a) + (getattr(t.GetEnd(), a) - getattr(t.GetStart(), a))*k/20) for a in "xy")
            if any(x0+.4 < x < x1-.4 and y0+.4 < y < y1-.4 for x0, y0, x1, y1 in ANALOG): bad.add(name)
        q.SetNet(b.FindNet(name)); b.Add(q); n += 1
    p.SaveBoard(path, b); print("router items merged:", n)
    if bad: sys.exit(f"router tracks inside the analog area: {sorted(bad)}")

def zones(path):
    import pcbnew as p
    b = p.LoadBoard(path); mm = p.FromMM; b.GetDesignSettings().m_MinResolvedSpokes = 1; net = b.FindNet("GND")
    for g in b.GetDrawings():
        if g.GetLayer() == p.Edge_Cuts: g.SetStart(p.VECTOR2I(mm(X0), mm(Y0))); g.SetEnd(p.VECTOR2I(mm(X0+W), mm(Y0+HGT)))
    b.FindFootprintByReference("J4").FindPadByNumber("15").SetLocalZoneConnection(p.ZONE_CONNECTION_FULL)   # sits in a small ground pocket
    for l in () if len(b.Zones()) else (p.F_Cu, p.B_Cu):
        z = p.ZONE(b); z.SetLayer(l); z.SetNet(net); z.SetLocalClearance(mm(.2)); z.SetMinThickness(mm(.2)); z.SetThermalReliefGap(mm(.2)); z.SetThermalReliefSpokeWidth(mm(.25)); z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS)
        o = z.Outline(); o.NewOutline(); m = .5
        for x, y in ((X0+m, Y0+m), (X0+W-m, Y0+m), (X0+W-m, Y0+HGT-m), (X0+m, Y0+HGT-m)): o.Append(mm(x), mm(y))
        b.Add(z)
    for t in b.GetTracks():                                 # the router may neck a short stub below the minimum width
        if t.GetClass() != "PCB_VIA" and t.GetWidth() < mm(.155): t.SetWidth(mm(.155))
    for f in b.GetFootprints():                             # readable labels: small, always just above the part
        r = f.Reference(); n = f.GetReference()
        if n.startswith(("TP", "H", "J6", "J1", "J2", "J3")): r.SetVisible(False); continue
        if n[0] in "RCLF" or n in ("U7", "U8", "U9", "U10"):
            x, y, _ = pos[n]; up = {"L": 2.0, "U": 2.25}.get(n[0], 1.35 if "0805" in f.GetFPIDAsString() else 1.0); up = 3.75 if n == "U7" else up
            r.SetKeepUpright(True); r.SetTextAngleDegrees(0); r.SetTextSize(p.VECTOR2I(mm(.8), mm(.8))); r.SetTextThickness(mm(.12)); r.SetPosition(p.VECTOR2I(mm(x), mm(y - (-1.35 if n.startswith("R_EN") else 1.5 if n == "FB1" else up))))
    p.ZONE_FILLER(b).Fill(b.Zones()); p.SaveBoard(path, b)

if __name__ == "__main__":
    c = sys.argv[1]
    if c == "md": open("hardware/emr_driver.kicad_sch.md", "w").write(md()); open("hardware/epad.kicad_sym", "w").write(SYM)
    if c == "bom":                                          # driver board parts
        g = {}
        for r, v, f, note in [(a[0], a[1], a[4], a[5] or a[2]) for a in act if not a[0].startswith(("H", "TP"))] + [(q[0], q[1], q[2] or (R6 if q[0][0] == "R" else C6), q[4]) for q in pas]: g.setdefault((v if not v.startswith("SENSOR") else "SENSOR connector", f.split(":")[1]), []).append((r, note))
        print("value,footprint,qty,refs,note")
        for (v, f), rs in g.items(): print(f'{v},{f},{len(rs)},{" ".join(r for r, _ in rs)},"{rs[0][1]}"')
    if c == "place": json.dump({r: dict(x=x, y=y, angle=a) for r, (x, y, a) in pos.items()}, open(sys.argv[2], "w"), indent=1)
    if c == "blank": blank(sys.argv[2])
    if c in ("hand", "zones"): globals()[c](sys.argv[2])
    if c in ("split", "merge"): globals()[c](sys.argv[2], sys.argv[3])
