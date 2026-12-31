"""Checks epad_main against a second pin table typed from the datasheets (not from main_spec.py), and recalculates its settings.
  <kicad python> hardware/check_main.py hardware/epad_main.kicad_pcb"""
import sys, pcbnew as p
b = p.LoadBoard(sys.argv[1]); mm = p.ToMM; bad = []
net = {}
for f in b.GetFootprints():
    for d in f.Pads():
        if d.GetNumber(): net.setdefault((f.GetReference(), d.GetNumber()), set()).add(d.GetNetname() if d.GetNetname().startswith("unconnected") else d.GetNetname().split("/")[-1])
def N(ref, pin): return "/".join(sorted(net.get((ref, str(pin)), {"missing"})))
def ck(ok, msg): print("ok  " if ok else "BAD ", msg); ok or bad.append(msg)
WANT = {
 "U1": "1:GND 2:+3V3 3:ESP_EN 4:WAKE 5:CHG_N 6:PGOOD_N 7:GAUGE_ALRT 8:CHG_EN1 9:CHG_EN2 10:I2C_SCL 11:I2C_SDA 13:USB_DM 14:USB_DP 15:SD_D0 16:SD_D1 17:SD_D2 18:SD_D3 19:SD_CLK_R 20:SD_CMD 23:DISP_SCK 24:DISP_MOSI 25:DISP_CS 27:BOOT 28:DISP_DC 29:DISP_RST 30:DISP_BUSY 31:CC1_SENSE 32:TAB_5V_EN 33:CC2_SENSE 34:SD_PWR_EN 35:TAB_FAULT_N 36:UART_RX 37:UART_TX 38:SD_CD 40:GND 41:GND 54:TAB_DM 55:TAB_DP",
 "U2": "1:CHG_TS 2:VBAT 3:VBAT 4:GND 5:CHG_EN2 6:CHG_EN1 7:PGOOD_N 8:GND 9:CHG_N 10:VSYS 11:VSYS 12:CHG_ILIM 13:VBUS 16:CHG_ISET 17:GND",
 "U3": "1:VSYS 2:GND 3:GND 4:FB_3V3 6:+3V3 7:BB_L2 8:GND 9:BB_L1 10:VSYS", "U4": "1:FB_5V 2:TAB_5V_EN 3:VSYS 4:GND 5:BST_SW 6:+5V",
 "U5": "1:+5V 2:GND 3:TAB_5V_EN 4:TAB_FAULT_N 5:TAB_ILIM 6:+5V_TAB", "U6": "1:GND 2:VBAT 3:VBAT 4:GND 5:GAUGE_ALRT 6:GND 7:I2C_SCL 8:I2C_SDA 9:GND",
 "U7": "1:+3V3 2:GND 3:SD_PWR_EN 5:SD_3V3 6:SD_3V3", "Q1": "1:DISP_GDR 2:DISP_RESE 3:DISP_SW", "D1": "1:DISP_PUMP 2:PREVGL", "D2": "1:GND 2:DISP_PUMP", "D3": "1:PREVGH 2:DISP_SW",
 "J1": "A1:GND A4:VBUS A5:CC1 A6:USBC_DP A7:USBC_DM A9:VBUS A12:GND B1:GND B4:VBUS B5:CC2 B6:USBC_DP B7:USBC_DM B9:VBUS B12:GND", "J2": "1:+5V_TAB 2:TAB_DM 3:TAB_DP 4:GND", "J3": "1:VBAT 2:GND", "J4": "1:WAKE_BTN 2:GND",
 "J5": "2:DISP_GDR 3:DISP_RESE 5:DISP_VSH2 8:GND 9:DISP_BUSY 10:DISP_RST 11:DISP_DC 12:DISP_CS 13:DISP_SCK 14:DISP_MOSI 15:+3V3 16:+3V3 17:GND 18:DISP_VDD 20:DISP_VSH1 21:PREVGH 22:DISP_VSL 23:PREVGL 24:DISP_VCOM",
 "J6": "1:SD_D2 2:SD_D3 3:SD_CMD 4:SD_3V3 5:SD_CLK 6:GND 7:SD_D0 8:SD_D1 9:GND 10:SD_CD", "D4": "1:USBC_DP 2:GND 3:USBC_DM 4:USBC_DM 5:VBUS 6:USBC_DP", "D5": "1:TAB_DP 2:GND 3:TAB_DM 4:TAB_DM 5:+5V_TAB 6:TAB_DP"}
NC = {"U1": [12, 21, 22, 26, 39, *range(42, 54), *range(56, 62)], "U2": [14, 15], "U3": [5], "U7": [4], "J1": ["A8", "B8"], "J5": [1, 4, 6, 7, 19]}
if not b.FindFootprintByReference("U1"):                 # the power board has its own J1, J2 and an STM32G030 (pins: ST datasheet DS12991, figure 4)
    WANT.update({"J1": "1:VBUS 2:GND 3:+5V_TAB", "J2": "1:GND 2:+3V3 3:I2C_SDA 4:I2C_SCL",
     "U8": "1:I2C_SDA 4:+3V3 5:GND 6:NRST 7:GAUGE_ALRT 8:CHG_N 11:PGOOD_N 12:CHG_EN1 13:CHG_EN2 14:TAB_5V_EN 15:TAB_FAULT_N 18:SWDIO 19:SWCLK 20:I2C_SCL"}); NC["U8"] = [2, 3, 9, 10, 16, 17]
if b.FindFootprintByReference("SW2") and not b.FindFootprintByReference("U1"):      # two-layer version: other STM32 pins, two buttons
    WANT.update({"U8": "1:I2C_SDA 2:GAUGE_ALRT 4:+3V3 5:GND 6:NRST 7:TAB_FAULT_N 11:TAB_5V_EN 12:CHG_N 13:PGOOD_N 14:CHG_EN1 15:CHG_EN2 18:SWDIO 19:SWCLK 20:I2C_SCL", "SW1": "1:NRST 2:GND", "SW2": "1:BOOT_SW 2:SWCLK", "R_BT": "1:+3V3 2:BOOT_SW"}); NC["U8"] = [3, 8, 9, 10, 16, 17]
HAS = {f.GetReference() for f in b.GetFootprints()}; WANT = {r: t for r, t in WANT.items() if r in HAS}; NC = {r: t for r, t in NC.items() if r in HAS and not (r == "J1" and "U1" not in HAS)}
n = 0
for r, t in WANT.items():
    for pn in t.split():
        k, w = pn.split(":"); n += 1
        if N(r, k) != w: ck(False, f"{r}.{k} is {N(r, k)}, datasheet table says {w}")
for r, ks in NC.items():
    for k in ks:
        n += 1
        if not (N(r, k) == "" or N(r, k).startswith("unconnected")): ck(False, f"{r}.{k} should be open, is {N(r, k)}")
have = {(r, k) for r, k in net if r in WANT and k not in ("SH", "MP")}; seen = {(r, x.split(":")[0]) for r, t in WANT.items() for x in t.split()} | {(r, str(k)) for r, ks in NC.items() for k in ks}
ck(have == seen, f"{n} chip and connector pins compared, none left out {sorted(have ^ seen)}")

def val(ref): v = b.FindFootprintByReference(ref).GetValue(); return float(v.rstrip("kM")) * {"k": 1e3, "M": 1e6}.get(v[-1], 1)
def across(ref, a, c): ck({N(ref, 1), N(ref, 2)} == {a, c}, f"{ref} = {b.FindFootprintByReference(ref).GetValue()} sits between {a} and {c}")
for q in (("R_B1", "+3V3", "FB_3V3"), ("R_B2", "FB_3V3", "GND"), ("R_51", "+5V", "FB_5V"), ("R_52", "FB_5V", "GND"), ("R_IS", "CHG_ISET", "GND"), ("R_IL", "CHG_ILIM", "GND"), ("R_TL", "TAB_ILIM", "GND"), ("R_W1", "+3V3", "WAKE"), ("R_W2", "WAKE_BTN", "WAKE"), ("C_W", "WAKE", "GND"), ("R_TE", "TAB_5V_EN", "GND"), ("R_SE", "SD_PWR_EN", "GND"), ("R_RS", "DISP_RESE", "GND"), ("R_GD", "DISP_GDR", "GND"), ("L_D", "+3V3", "DISP_SW"), ("C_DP", "DISP_SW", "DISP_PUMP")):
    if q[0] in HAS or "U1" in HAS: across(*q)
v = .5*(1+val("R_B1")/val("R_B2")); ck(3.2 < v < 3.4, f"3.3 V supply: {v:.2f} V"); v = .595*(1+val("R_51")/val("R_52")); ck(4.75 < v < 5.25, f"tablet supply: {v:.2f} V")
v = 890/val("R_IS"); ck(.4 < v < .55, f"charge current: {v:.2f} A"); v = 1720/val("R_IL"); ck(v <= 1.5, f"highest USB input current with ILIM selected: {v:.2f} A"); ck(abs(val("R_TL")-49900) < 1, "tablet limit: 49.9k = 0.48-0.57 A (datasheet table)")
v = 5.25*val("R_E2")/(val("R_E1")+val("R_E2")); ck(1.4 < v < 3.3, f"EN1 with USB plugged in: at most {v:.2f} V")

# copper: antenna end free on all layers, every part's own keep-out where the part is
z = [z for z in b.Zones() if z.GetZoneName() == "antenna end"]; "U1" in HAS and ck(len(z) == 1, "antenna keep-out on the board"); x1 = p.FromMM(56.05)
for z in b.Zones():
    if z.GetIsRuleArea() or "U1" not in HAS: continue
    l = z.GetLayerSet().Seq()[0]; poly = z.GetFilledPolysList(l); ck(poly.OutlineCount() > 0 and poly.BBox().GetLeft() >= x1 - 1000, f"{b.GetLayerName(l)} pour filled, starts at x = {mm(poly.BBox().GetLeft()):.2f} (antenna ends at 56.05)")
"U1" in HAS and ck(all(min(t.GetStart().x, t.GetEnd().x) - t.GetWidth(p.F_Cu)/2 >= x1 if t.GetClass() == "PCB_VIA" else min(t.GetStart().x, t.GetEnd().x) - t.GetWidth()/2 >= x1 for t in b.GetTracks()), "no track or via in the antenna end")
for f in b.GetFootprints():
    for z in f.Zones(): ck(f.GetBoundingBox(False).Inflate(p.FromMM(.5)).Contains(z.GetBoundingBox()) if f.GetBoundingBox(False).Inflate(p.FromMM(.5)) else True, f"{f.GetReference()} keep-out sits on the part")
L = {}
for t in b.GetTracks():
    if t.GetClass() != "PCB_VIA": L[t.GetNetname().split("/")[-1]] = L.get(t.GetNetname().split("/")[-1], 0) + mm(t.GetLength())
for a, c in (("TAB_DP", "TAB_DM"), ("USBC_DP", "USBC_DM")): "U1" in HAS and ck(abs(L[a]-L[c]) < 3, f"{a}/{c}: {L[a]:.1f} / {L[c]:.1f} mm of track")
print(f"{len(bad)} problem(s)"); sys.exit(bool(bad))
