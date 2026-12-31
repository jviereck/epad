"""Writes epad_main.kicad_sch.md, its symbols and footprints, and the placement: one battery board with ESP32-S31, e-paper
driver, pen tablet port, SD card and USB-C.
  md | with KiCad python: blank <pcb> | place <pcb> | hand <pcb> | zones <pcb> | drawing <pcb> <svg>
hand() lays the USB pairs and the converter and booster loops, freerouting does the rest. In1 = GND, In2 = 3.3 V.
Board corner at (50, 50); mm, y down. The top edge points away from the display; the ribbon enters at the bottom edge.
Pin numbers come from the makers' datasheets; check_main.py compares them with a second, separately typed table."""
import sys
from parts import BUY
buy = lambda value: BUY.get(value, ("",)*3)
X0, Y0, W, HGT = 50.0, 50.0, 100.0, 28.0
R6, C6, C8 = "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric", "Capacitor_SMD:C_0805_2012Metric"
act, pins, pas, wire, pos = ACT, PINS, PAS, WIRE, pos = [], {}, [], [], {}
def A(ref, val, sym, fp, desc, p, x, y, a=0): act.append((ref, val, desc, sym, fp)); pins[ref] = p; pos[ref] = (x, y, a)
def P(ref, val, n1, n2, x, y, a=0, fp="", sym="", why=""): pas.append((ref, val, fp, sym, why)); wire.append((ref, n1, n2)); pos[ref] = (x, y, a)
NC = "(NC)"

# ---- processor: module pin, GPIO name, net
ESP = [(1, "GND", "GND"), (2, "3V3", "+3V3"), (3, "EN", "ESP_EN"), (4, "IO2", "WAKE"), (5, "IO3", "CHG_N"), (6, "IO4", "PGOOD_N"), (7, "IO5", "GAUGE_ALRT"),
 (8, "IO0", "CHG_EN1"), (9, "IO1", "CHG_EN2"), (10, "IO6", "I2C_SCL"), (11, "IO7", "I2C_SDA"), (12, "IO35", NC), (13, "IO33", "USB_DM"), (14, "IO34", "USB_DP"),
 (15, "IO20", "SD_D0"), (16, "IO21", "SD_D1"), (17, "IO22", "SD_D2"), (18, "IO23", "SD_D3"), (19, "IO24", "SD_CLK_R"), (20, "IO25", "SD_CMD"), (21, "IO36", NC), (22, "IO37", NC),
 (23, "IO38", "DISP_SCK"), (24, "IO39", "DISP_MOSI"), (25, "IO40", "DISP_CS"), (26, "IO60", NC), (27, "IO61", "BOOT"), (28, "IO42", "DISP_DC"), (29, "IO43", "DISP_RST"), (30, "IO44", "DISP_BUSY"),
 (31, "IO45", "CC1_SENSE"), (32, "IO46", "TAB_5V_EN"), (33, "IO47", "CC2_SENSE"), (34, "IO54", "SD_PWR_EN"), (35, "IO55", "TAB_FAULT_N"), (36, "RXD0", "UART_RX"), (37, "TXD0", "UART_TX"),
 (38, "IO56", "SD_CD"), (39, "IO57", NC), (40, "GND", "GND"), (41, "GND", "GND")] + [(42+i, f"IO{8+i}", NC) for i in range(12)] + [(54, "USB_DM", "TAB_DM"), (55, "USB_DP", "TAB_DP")] + [(56+i, f"IO{48+i}", NC) for i in range(6)]
A("U1", "ESP32-S31-WROOM-1-N16R16V", "epad_main:ESP32-S31-WROOM-1", "epad_main:ESP32-S31-WROOM-1", "processor, Wi-Fi, Bluetooth; antenna at the left board edge", ESP, 65.3, 64, 90)
P("C_M1", "22uF", "+3V3", "GND", 58.3, 75.4, 0, C8); P("C_M2", "100nF", "+3V3", "GND", 62.4, 74.9)
P("R_EN", "10k", "+3V3", "ESP_EN", 70.6, 51.2); P("C_EN", "1uF", "ESP_EN", "GND", 70.6, 52.9)
A("SW1", "RESET", "Switch:SW_Push", "Button_Switch_SMD:SW_SPST_B3U-1000P", "reset, for development", [(1, "1", "ESP_EN"), (2, "2", "GND")], 58.9, 52.1)
A("SW2", "BOOT", "Switch:SW_Push", "Button_Switch_SMD:SW_SPST_B3U-1000P", "hold while pressing reset to flash", [(1, "1", "BOOT"), (2, "2", "GND")], 66.6, 52.1)
# ---- wake: board button and case button in parallel, on a pin that stays alive in deep sleep
A("SW3", "WAKE", "Switch:SW_Push", "Button_Switch_SMD:SW_SPST_B3U-3000P", "wake, pressed from the board edge", [(1, "1", "WAKE_BTN"), (2, "2", "GND")], 94.9, 51.95)
A("J4", "CASE BUTTON", "Connector_Generic_MountingPin:Conn_01x02_MountingPin", "Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal", "optional wake button in the case", [(1, "1", "WAKE_BTN"), (2, "2", "GND"), ("MP", "MP", "GND")], 87.4, 74.5, 0)
P("R_W1", "1M", "+3V3", "WAKE", 65.6, 74.9, why="3.3 uA only while pressed"); P("R_W2", "1k", "WAKE_BTN", "WAKE", 68.8, 74.9, 180); P("C_W", "100nF", "WAKE", "GND", 62.4, 76.6)
# ---- USB-C: charging, flashing, serial
A("J1", "USB-C", "Connector:USB_C_Receptacle_USB2.0_16P", "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", "charging and flashing", [(k, "GND", "GND") for k in ("A1", "A12", "B1", "B12")] + [(k, "VBUS", "VBUS") for k in ("A4", "A9", "B4", "B9")] + [("A5", "CC1", "CC1"), ("B5", "CC2", "CC2"), ("A6", "D+", "USBC_DP"), ("B6", "D+", "USBC_DP"), ("A7", "D-", "USBC_DM"), ("B7", "D-", "USBC_DM"), ("A8", "SBU1", NC), ("B8", "SBU2", NC), ("SH", "SHIELD", "GND")], 103, 53.675, 180)
ESD = lambda p, n, v: [(1, "I/O1", p), (2, "GND", "GND"), (3, "I/O2", n), (4, "I/O2", n), (5, "VBUS", v), (6, "I/O1", p)]
A("D4", "USBLC6-2SC6", "Power_Protection:USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "static protection of the USB-C data lines", ESD("USBC_DP", "USBC_DM", "VBUS"), 103, 61, 90)
P("R_U1", "22", "USBC_DP", "USB_DP", 74.6, 75.45, 90); P("R_U2", "22", "USBC_DM", "USB_DM", 72.95, 75.45, 90)
P("R_CC1", "5.1k", "CC1", "GND", 107, 60.4); P("R_CC2", "5.1k", "CC2", "GND", 98.7, 60.4, 180)
P("R_CS1", "10k", "CC1", "CC1_SENSE", 107, 62.1); P("R_CS2", "10k", "CC2", "CC2_SENSE", 98.7, 62.1, 180, why="lets the firmware see how much current the supply offers")
# ---- charger, runs the board while charging
A("U2", "BQ24074RGT", "Battery_Management:BQ24074RGT", "Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm", "charger with power path", [(1, "TS", "CHG_TS"), (2, "BAT", "VBAT"), (3, "BAT", "VBAT"), (4, "CE", "GND"), (5, "EN2", "CHG_EN2"), (6, "EN1", "CHG_EN1"), (7, "PGOOD", "PGOOD_N"), (8, "VSS", "GND"), (9, "CHG", "CHG_N"), (10, "OUT", "VSYS"), (11, "OUT", "VSYS"), (12, "ILIM", "CHG_ILIM"), (13, "IN", "VBUS"), (14, "TMR", NC), (15, "ITERM", NC), (16, "ISET", "CHG_ISET"), (17, "EP", "GND")], 114.4, 57.6)
P("C_CI", "10uF 25V", "VBUS", "GND", 115.9, 53.7, 0, C8); P("C_CB", "10uF", "VBAT", "GND", 110.3, 57.5, 180, C8); P("C_CO", "22uF", "VSYS", "GND", 118.8, 57.6, 0, C8)
P("R_IS", "1.8k", "CHG_ISET", "GND", 112.0, 53.6, 180, why="charge current 890/1800 = 0.49 A"); P("R_IL", "1.2k", "CHG_ILIM", "GND", 118.8, 55.6, why="input limit 1.34 A, used only when the firmware selects it")
P("R_TS", "10k", "CHG_TS", "GND", 110.3, 55.5, 180, why="no battery thermistor")
P("R_E1", "100k", "VBUS", "CHG_EN1", 112.4, 61.2, 180, why="EN1 high, EN2 low = 500 mA until the firmware decides"); P("R_E2", "150k", "CHG_EN1", "GND", 112.4, 62.8, why="keeps EN1 at 2.5 V, safe for the processor")
P("R_CH", "100k", "+3V3", "CHG_N", 65.6, 76.6); P("R_PG", "100k", "+3V3", "PGOOD_N", 68.8, 76.6)
# ---- battery and gauge
A("J3", "BATTERY", "Connector_Generic_MountingPin:Conn_01x02_MountingPin", "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal", "protected single-cell LiPo; polarity differs between sellers", [(1, "+", "VBAT"), (2, "-", "GND"), ("MP", "MP", "GND")], 144.7, 55.7, 90)
A("U6", "MAX17048", "epad_main:MAX17048", "Package_DFN_QFN:TDFN-8-1EP_2x2mm_P0.5mm_EP0.8x1.2mm", "battery gauge", [(1, "CTG", "GND"), (2, "CELL", "VBAT"), (3, "VDD", "VBAT"), (4, "GND", "GND"), (5, "ALRT", "GAUGE_ALRT"), (6, "QSTRT", "GND"), (7, "SCL", "I2C_SCL"), (8, "SDA", "I2C_SDA"), (9, "EP", "GND")], 135.4, 58.3)
P("C_G", "1uF", "VBAT", "GND", 135.4, 60.6); P("R_AL", "100k", "+3V3", "GAUGE_ALRT", 79.6, 58.2); P("R_SC", "4.7k", "+3V3", "I2C_SCL", 79.6, 54.8); P("R_SD", "4.7k", "+3V3", "I2C_SDA", 79.6, 56.5)
# ---- 3.3 V, always on
A("U3", "TPS63802DLA", "epad_main:TPS63802DLA", "epad_main:Texas_DLA0010A_VSON-HR-10_2x3mm", "3.3 V from 2.5-5.5 V", [(1, "EN", "VSYS"), (2, "MODE", "GND"), (3, "AGND", "GND"), (4, "FB", "FB_3V3"), (5, "PG", NC), (6, "VOUT", "+3V3"), (7, "L2", "BB_L2"), (8, "GND", "GND"), (9, "L1", "BB_L1"), (10, "VIN", "VSYS")], 125.6, 56.8)
P("L_BB", "0.47uH", "BB_L1", "BB_L2", 129.3, 56.8, 270, "Inductor_SMD:L_Murata_DFE201610P"); P("C_BI", "10uF", "VSYS", "GND", 127.2, 53.6, 0, C8)
P("C_BO1", "22uF", "+3V3", "GND", 127.2, 60.2, 0, C8); P("C_BO2", "22uF", "+3V3", "GND", 131.3, 60.2, 0, C8)
P("R_B1", "511k", "+3V3", "FB_3V3", 122.4, 59.2); P("R_B2", "91k", "FB_3V3", "GND", 122.4, 57.5, 180, why="0.5 V x (1 + 511/91) = 3.31 V")
# ---- 5 V for the tablet, off in sleep
A("U4", "TPS61023DRL", "epad_main:TPS61023DRL", "Package_TO_SOT_SMD:SOT-563", "5 V boost", [(1, "FB", "FB_5V"), (2, "EN", "TAB_5V_EN"), (3, "VIN", "VSYS"), (4, "GND", "GND"), (5, "SW", "BST_SW"), (6, "VOUT", "+5V")], 126, 66.4)
P("L_5V", "1uH", "VSYS", "BST_SW", 129.6, 67.0, 90, "Inductor_SMD:L_Murata_DFE201610P"); P("C_5I", "10uF", "VSYS", "GND", 126.2, 69.3, 180, C8)
P("C_5O1", "22uF", "+5V", "GND", 127.6, 63.3, 0, C8); P("C_5O2", "22uF", "+5V", "GND", 122.4, 63.3, 180, C8)
P("R_51", "732k", "+5V", "FB_5V", 122.4, 65.2, 180); P("R_52", "100k", "FB_5V", "GND", 122.4, 66.9, 180, why="0.6 V x (1 + 732/100) = 4.99 V")
A("U5", "TPS2553DBV", "epad_main:TPS2553DBV", "Package_TO_SOT_SMD:SOT-23-6", "current limit for the tablet, 0.52 A", [(1, "IN", "+5V"), (2, "GND", "GND"), (3, "EN", "TAB_5V_EN"), (4, "FAULT", "TAB_FAULT_N"), (5, "ILIM", "TAB_ILIM"), (6, "OUT", "+5V_TAB")], 88.6, 60.6, 180)
P("C_TI", "10uF", "+5V", "GND", 93.3, 61.8, 0, C8); P("C_TO", "10uF", "+5V_TAB", "GND", 85.0, 60.4, 90, C8); P("R_TL", "49.9k", "TAB_ILIM", "GND", 88.6, 63.4, why="0.52 A")
P("R_TE", "100k", "TAB_5V_EN", "GND", 93.3, 59.8, why="off until the firmware runs"); P("R_TF", "100k", "+3V3", "TAB_FAULT_N", 88.6, 65.0)
A("J2", "TABLET", "Connector_Generic_MountingPin:Conn_01x04_MountingPin", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", "pen tablet USB: 5V D- D+ GND", [(1, "5V", "+5V_TAB"), (2, "D-", "TAB_DM"), (3, "D+", "TAB_DP"), (4, "GND", "GND"), ("MP", "MP", "GND")], 80.4, 74.5, 0)
A("D5", "USBLC6-2SC6", "Power_Protection:USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "static protection of the tablet data lines", ESD("TAB_DP", "TAB_DM", "+5V_TAB"), 80.4, 68.0, 270)
# ---- SD card, power can be switched off
A("J6", "MICROSD", "Connector:Micro_SD_Card_Det_Hirose_DM3AT", "Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5", "microSD card, inserted from the right board edge", [(1, "DAT2", "SD_D2"), (2, "DAT3", "SD_D3"), (3, "CMD", "SD_CMD"), (4, "VDD", "SD_3V3"), (5, "CLK", "SD_CLK"), (6, "VSS", "GND"), (7, "DAT0", "SD_D0"), (8, "DAT1", "SD_D1"), (9, "DET_B", "GND"), (10, "DET_A", "SD_CD"), ("SH", "SHIELD", "GND")], 141.2, 70, 90)
A("U7", "TPS22918DBV", "epad_main:TPS22918DBV", "Package_TO_SOT_SMD:SOT-23-6", "SD card power switch", [(1, "VIN", "+3V3"), (2, "GND", "GND"), (3, "ON", "SD_PWR_EN"), (4, "CT", NC), (5, "QOD", "SD_3V3"), (6, "VOUT", "SD_3V3")], 126.7, 75.6)
P("C_S1", "1uF", "+3V3", "GND", 122.9, 74.6, 180); P("R_SE", "100k", "SD_PWR_EN", "GND", 122.9, 76.4, 180, why="off until the firmware runs"); P("C_S2", "10uF", "SD_3V3", "GND", 130.6, 69.75, 0, C8)
for i, (n, x, y) in enumerate((("SD_D2", 130.6, 71.8), ("SD_D3", 130.6, 73.4), ("SD_CMD", 130.6, 75.0), ("SD_D0", 130.6, 76.6), ("SD_D1", 126.7, 72.6))): P(f"R_S{i+1}", "10k", "SD_3V3", n, x, y)
P("R_CK", "22", "SD_CLK_R", "SD_CLK", 79.6, 60.0)
# ---- e-paper: circuit of the GDEH0576T81 datasheet, section 1.6
FPC = "(NC) DISP_GDR DISP_RESE (NC) DISP_VSH2 (NC) (NC) GND DISP_BUSY DISP_RST DISP_DC DISP_CS DISP_SCK DISP_MOSI +3V3 +3V3 GND DISP_VDD (NC) DISP_VSH1 PREVGH DISP_VSL PREVGL DISP_VCOM".split()
FPCN = "NC GDR RESE NC VSH2 TSCL TSDA BS BUSY RES DC CS SCLK SDI VDDIO VCI VSS VDD VPP VSH1 VGH VSL VGL VCOM".split()
A("J5", "DISPLAY FH34SRJ-24S", "Connector_Generic_MountingPin:Conn_01x24_MountingPin", "epad_main:Hirose_FH34SRJ-24S-0.5SH", "GDEH0576T81 ribbon; contacts on both sides, pin 1 on the right", [(i+1, FPCN[i], FPC[i]) for i in range(24)] + [("MP", "MP", "GND")], 101, 75.9)
P("C_VSH2", "4.7uF 25V", "DISP_VSH2", "GND", 105.0, 71.0, 90, C8); P("C_VCI", "1uF", "+3V3", "GND", 99.3, 71.3, 90); P("C_VDD", "1uF", "DISP_VDD", "GND", 97.6, 71.3, 90)
P("C_VSH1", "4.7uF 25V", "DISP_VSH1", "GND", 95.4, 71.0, 90, C8); P("C_VSL", "4.7uF 25V", "DISP_VSL", "GND", 93.2, 71.0, 90, C8); P("C_VCOM", "1uF", "DISP_VCOM", "GND", 91.2, 71.3, 90)
A("Q1", "Si1308EDL", "Transistor_FET:Si1308EDL", "Package_TO_SOT_SMD:SOT-323_SC-70", "booster switch", [(1, "G", "DISP_GDR"), (2, "S", "DISP_RESE"), (3, "D", "DISP_SW")], 110.4, 73.6)
P("R_GD", "1M", "DISP_GDR", "GND", 109.4, 71.0, why="keeps the switch off"); P("R_RS", "2.2", "DISP_RESE", "GND", 110.0, 76.4, why="matches the driver chip SSD2677")
P("L_D", "47uH", "+3V3", "DISP_SW", 113.5, 69.4, 180, "Inductor_SMD:L_Bourns-SRN4018"); P("C_DI", "4.7uF 25V", "+3V3", "GND", 119.2, 68.9, 0, C8)
P("C_DP", "4.7uF 25V", "DISP_SW", "DISP_PUMP", 114.6, 73.4, 0, C8)
D = lambda r, k, a, x, y, ang, why: A(r, "MBR0530", "Diode:MBR0530", "Diode_SMD:D_SOD-123", why, [(1, "K", k), (2, "A", a)], x, y, ang)
D("D3", "PREVGH", "DISP_SW", 114.2, 76.3, 180, "positive gate supply"); D("D2", "GND", "DISP_PUMP", 118.8, 73.7, 180, "charge pump"); D("D1", "DISP_PUMP", "PREVGL", 118.8, 71.2, 0, "negative gate supply")
P("C_VGH", "4.7uF 25V", "PREVGH", "GND", 118.8, 76.3, 0, C8); P("C_VGL", "4.7uF 25V", "PREVGL", "GND", 123.1, 71.3, 0, C8)
# ---- test points (hole pads, reachable from both sides) and screws
TP = {"GND": (86.8, 67.0), "+3V3": (89.6, 67.2), "+5V_TAB": (84.0, 66.8), "PREVGL": (98.2, 67.1), "PREVGH": (95.0, 67.1), "VSYS": (118.8, 61.6), "VBAT": (132.4, 57.0), "VBUS": (109.6, 51.5), "TAB_DP": (81.65, 63.9), "TAB_DM": (79.15, 63.9), "UART_TX": (73.8, 52.2), "UART_RX": (76.4, 52.2)}
for i, (n, (x, y)) in enumerate(TP.items()): A(f"TP{i+1}", n, "Connector:TestPoint", "TestPoint:TestPoint_THTPad_D1.5mm_Drill0.7mm", "test point", [(1, "1", n)], x, y)
for i, (x, y) in enumerate(((84.5, 53.2), (134.9, 53.0))): A(f"H{i+1}", "M2", "Mechanical:MountingHole", "MountingHole:MountingHole_2.2mm_M2", "mounting", [], x, y)

# ---- the power supply is a sheet of its own (epad_power), shared with the breakout board epad_power_board
POWER = "U2 C_CI C_CB C_CO R_IS R_IL R_TS R_E1 R_E2 R_CH R_PG J3 U6 C_G R_AL R_SC R_SD U3 L_BB C_BI C_BO1 C_BO2 R_B1 R_B2 U4 L_5V C_5I C_5O1 C_5O2 R_51 R_52 U5 C_TI C_TO R_TL R_TE R_TF".split()
PORTS = [("VBUS", "input", "5 V for charging"), ("VSYS", "output", "battery or 5 V input, whichever is present"), ("VBAT", "output", "battery"), ("+3V3", "output", "always on, up to 2 A"), ("+5V_TAB", "output", "switched, limited to 0.52 A"),
 ("TAB_5V_EN", "input", "high = 5 V on; off by default"), ("TAB_FAULT_N", "output", "low = 5 V overloaded"), ("CHG_EN1", "input", "input limit; default 500 mA"), ("CHG_EN2", "input", "input limit"), ("CHG_N", "output", "low = charging"), ("PGOOD_N", "output", "low = 5 V input present"),
 ("I2C_SCL", "bidirectional", "battery gauge"), ("I2C_SDA", "bidirectional", "battery gauge"), ("GAUGE_ALRT", "output", "low = battery alert")]
def power_md():
    return md("epad_power", """battery power supply, shared sheet

GENERATED by main_spec.py: edit that, not this file. Battery plug, charger that also runs the board, battery gauge, 3.3 V
(always on) and 5 V for the pen tablet (switched, current limited). Used by epad_main and by the breakout board epad_power_board.""", [r for r in pos if r in POWER], ports=True)
MAIN_TEXT = """notebook main board with ESP32-S31

GENERATED by main_spec.py: edit that, not this file. One board for the pen notebook: processor with Wi-Fi and Bluetooth,
e-paper driver (GDEH0576T81 plugs into J5), pen tablet port, battery, SD card, USB-C for charging and flashing.
In deep sleep only +3V3 stays on; GPIO2 (WAKE) wakes the pad. +5V and SD_3V3 are off unless the firmware turns them on."""
def md(name="epad_main", text=MAIN_TEXT, refs=None, ports=False):
    refs = refs or [r for r in pos if r not in POWER]; act, pas, pins, wire = [a for a in ACT if a[0] in refs], [p for p in PAS if p[0] in refs], {r: p for r, p in PINS.items() if r in refs}, [w for w in WIRE if w[0] in refs]
    row = lambda *c: "| " + " | ".join(str(x) if x != "" else "—" for x in c) + " |\n"; t = lambda *h: row(*h) + "|---"*len(h) + "|\n"; q = lambda s: f"`{s}`" if s else ""
    s = f"# `{name}.kicad_sch` — {text}\n\n## Lib imports\n\n" + t("Lib ID", "Source")
    for sym in sorted({"Device:R", "Device:C", "Device:L"} | {a[3] for a in act} | {p[3] for p in pas if p[3]}): lib = sym.split(":")[0]; s += row(q(sym), q("epad_main.kicad_sym" if lib == "epad_main" else f"${{KS}}/{lib}.kicad_sym"))
    s += "\n## Defaults\n\n" + t("Refdes prefix", "Lib ID", "Footprint") + row("`R_`", "`Device:R`", q(R6)) + row("`C_`", "`Device:C`", q(C6)) + row("`L_`", "`Device:L`", "`Inductor_SMD:L_Murata_DFE201610P`")
    if ports: s += "\n## 1. Hierarchical interface\n\n" + t("Label", "Direction", "Net on root sheet", "Purpose") + "".join(row(q(n), d, q(n), w) for n, d, w in PORTS)
    else: s += "\n## Sub-sheets\n\n" + t("Sub-sheet", "Description") + row("`epad_power`", "battery, charger, gauge, 3.3 V, 5 V")
    s += "\n### 2.1 Active components and connectors\n\n" + t("Ref", "Value", "Description", "KiCad Symbol", "KiCad Footprint", "MPN", "Manufacturer", "DigiKey")
    for r, v, d, y, f in act: s += row(r, v, d, q(y), q(f), *map(q, buy(v)))
    s += "\n### 2.2 Passives\n\n" + t("Ref", "Value", "Footprint override", "Symbol override", "Function", "MPN", "Manufacturer", "DigiKey")
    for r, v, f, y, w in pas: s += row(r, v, q(f), q(y), w, *map(q, buy(v)))
    for r, p in pins.items():
        if p: s += f"\n### {r} ({r}) — pin-by-pin\n\n" + t("Pin", "Name", "Net") + "".join(row(a, b, n if n == NC else q(n)) for a, b, n in p)
    s += "\n## Passive wiring\n\n" + t("Ref", "Pin 1", "Pin 2") + "".join(row(r, q(a), q(b)) for r, a, b in wire)
    if ports: return s
    s += "\n## Stackup\n\n" + t("Copper layer", "Copper weight", "Purpose") + row("`F.Cu`", "1 oz", "parts, signals") + row("`In1.Cu`", "0.5 oz", "ground") + row("`In2.Cu`", "0.5 oz", "3.3 V") + row("`B.Cu`", "1 oz", "signals, ground")
    s += "\n### Stackup options\n\n" + t("Option", "Value") + row("Board thickness", "1.6 mm") + row("Copper finish", "ENIG")
    s += "\n## Net classes\n\n" + t("Class", "Track width", "Clearance", "Via diameter", "Via drill", "Nets") + row("`Default`", "0.16 mm", "0.13 mm", "0.5 mm", "0.254 mm", "")
    s += row("`Power`", "0.4 mm", "0.13 mm", "0.5 mm", "0.254 mm", ", ".join(q(n) for n in ("/VSYS", "/VBAT", "/VBUS", "/epad_power/+5V", "/+5V_TAB", "/SD_3V3", "/+3V3")))
    return s

def symbol(name, fp, url, left, right):                     # (number, name, type) per side
    n = max(len(left), len(right)); h = 1.27*n + 1.27; e = "(effects (font (size 1.27 1.27))"; w = 12.7
    s = f' (symbol "{name}" (in_bom yes) (on_board yes)\n' + "".join(f'  (property "{k}" "{v}" (at 0 {y:.2f} 0) {e}{" hide" if hid else ""}))\n' for k, v, y, hid in (("Reference", "U", h+3.81, 0), ("Value", name, h+1.27, 0), ("Footprint", fp, -h-1.27, 1), ("Datasheet", url, -h-3.81, 1)))
    s += f'  (symbol "{name}_0_1" (rectangle (start {-w} {h:.2f}) (end {w} {-h:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))\n  (symbol "{name}_1_1"\n'
    for side, x, a in ((left, -w-2.54, 0), (right, w+2.54, 180)):
        for i, (k, m, ty) in enumerate(side): s += f'   (pin {ty} line (at {x:.2f} {1.27*(n-1) - 2.54*i:.2f} {a}) (length 2.54) (name "{m}" {e})) (number "{k}" {e})))\n'
    return s + "  )\n )\n"
def symbols():
    ty = {"GND": "power_in", "3V3": "power_in", "EN": "input"}; esp = [(k, n, ty.get(n, "bidirectional")) for k, n, _ in ESP]; pi, po, i, b, x, oc = "power_in", "power_out", "input", "bidirectional", "passive", "open_collector"
    ti = "https://www.ti.com/lit/ds/symlink/"
    return '(kicad_symbol_lib (version 20231120) (generator "epad")\n' + symbol("ESP32-S31-WROOM-1", "epad_main:ESP32-S31-WROOM-1", "https://www.espressif.com/en/support/documents/technical-documents", esp[:31], esp[31:]) \
     + symbol("MAX17048", "Package_DFN_QFN:TDFN-8-1EP_2x2mm_P0.5mm_EP0.8x1.2mm", "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX17048-MAX17049.pdf", [(1, "CTG", pi), (2, "CELL", i), (3, "VDD", pi), (4, "GND", pi), (9, "EP", pi)], [(8, "SDA", b), (7, "SCL", i), (6, "QSTRT", i), (5, "~{ALRT}", oc)]) \
     + symbol("TPS63802DLA", "epad_main:Texas_DLA0010A_VSON-HR-10_2x3mm", ti + "tps63802.pdf", [(1, "EN", i), (2, "MODE", i), (3, "AGND", pi), (4, "FB", i), (5, "PG", oc)], [(10, "VIN", pi), (9, "L1", x), (8, "GND", pi), (7, "L2", x), (6, "VOUT", po)]) \
     + symbol("TPS61023DRL", "Package_TO_SOT_SMD:SOT-563", ti + "tps61023.pdf", [(1, "FB", i), (2, "EN", i), (3, "VIN", pi)], [(6, "VOUT", po), (5, "SW", x), (4, "GND", pi)]) \
     + symbol("TPS2553DBV", "Package_TO_SOT_SMD:SOT-23-6", ti + "tps2553.pdf", [(1, "IN", pi), (2, "GND", pi), (3, "EN", i)], [(6, "OUT", po), (5, "ILIM", x), (4, "~{FAULT}", oc)]) \
     + symbol("TPS22918DBV", "Package_TO_SOT_SMD:SOT-23-6", ti + "tps22918.pdf", [(1, "VIN", pi), (2, "GND", pi), (3, "ON", i)], [(6, "VOUT", po), (5, "QOD", x), (4, "CT", x)]) + ")\n"

def footprint(name, descr, pads, body, pin1, yard):         # pads: number, x, y, w, h
    f = f'(footprint "{name}" (version 20240108) (generator "epad") (layer "F.Cu")\n (descr "{descr}")\n (attr smd)\n'
    for k, v, l, y in (("Reference", "REF**", "F.SilkS", yard[1]-.9), ("Value", name, "F.Fab", yard[3]+.9)): f += f' (property "{k}" "{v}" (at 0 {y:.2f} 0) (layer "{l}") (effects (font (size 0.8 0.8) (thickness 0.12))))\n'
    for l, r, w in (("F.Fab", body, .1), ("F.CrtYd", yard, .05)): f += f' (fp_rect (start {r[0]} {r[1]}) (end {r[2]} {r[3]}) (stroke (width {w}) (type solid)) (fill none) (layer "{l}"))\n'
    f += f' (fp_circle (center {pin1[0]} {pin1[1]}) (end {pin1[0]+.12} {pin1[1]}) (stroke (width 0.1) (type solid)) (fill solid) (layer "F.SilkS"))\n'
    for k, x, y, w, h in pads: f += f' (pad "{k}" smd roundrect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15))\n'
    return f + ")\n"
def footprints():
    d = "hardware/epad_main.pretty/"
    n = "Texas_DLA0010A_VSON-HR-10_2x3mm"; open(d + n + ".kicad_mod", "w").write(footprint(n, "TPS63802, TI drawing 4223750/D", [(i+1, -.9, -1+.5*i, .6, .25) for i in range(5)] + [(6, .75, 1, .9, .25), (7, .75, .5, .9, .25), (8, .55, 0, 1.3, .25), (9, .75, -.5, .9, .25), (10, .75, -1, .9, .25)], (-1, -1.5, 1, 1.5), (-1.45, -1.0), (-1.45, -1.75, 1.45, 1.75)))
    n = "Hirose_FH34SRJ-24S-0.5SH"; open(d + n + ".kicad_mod", "w").write(footprint(n, "Hirose FH34SRJ-24S-0.5SH(50), contacts on both sides, 0.3 mm ribbon enters from +y, contact 1 at +x", [(i+1, 5.75-.5*i, -1.35, .3, .8) for i in range(24)] + [("MP", s*6.75, 1.15, .4, .8) for s in (-1, 1)], (-7, -1.9, 7, 1.9), (6.35, -1.6), (-7.25, -2.0, 7.25, 2.05)))

def V2(x, y): import pcbnew as p; return p.VECTOR2I(p.FromMM(x), p.FromMM(y))
def pour(b, layer, net, m=.5):
    import pcbnew as p
    mm = p.FromMM; z = p.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net) or b.FindNet("/" + net)); z.SetLocalClearance(mm(.2)); z.SetMinThickness(mm(.2)); z.SetThermalReliefGap(mm(.2)); z.SetThermalReliefSpokeWidth(mm(.25)); z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for x, y in ((X0+m, Y0+m), (X0+W-m, Y0+m), (X0+W-m, Y0+HGT-m), (X0+m, Y0+HGT-m)): o.Append(mm(x), mm(y))
    b.Add(z)
def blank(path, antenna=True):
    import pcbnew as p
    mm = p.FromMM; b = p.NewBoard(path); b.SetCopperLayerCount(4); ds = b.GetDesignSettings()   # OSH Park 4 layers: 5 mil track and space, 10 mil drill, 4 mil ring
    ds.m_TrackMinWidth = mm(.127); ds.m_MinClearance = mm(.127); ds.m_ViasMinSize = mm(.4572); ds.m_MinThroughDrill = mm(.254); ds.m_ViasMinAnnularWidth = mm(.1016)
    ds.m_CopperEdgeClearance = mm(.381); ds.m_HoleToHoleMin = mm(.25); ds.m_HoleClearance = mm(.19); ds.m_MinResolvedSpokes = 1
    r = p.PCB_SHAPE(b, p.SHAPE_T_RECT); e = .2; r.SetStart(V2(X0+e, Y0+e)); r.SetEnd(V2(X0+W-e, Y0+HGT-e)); r.SetLayer(p.Edge_Cuts); r.SetWidth(mm(.1)); b.Add(r)
    if not antenna: p.SaveBoard(path, b); return
    z = p.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName("antenna end"); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    z.SetLayerSet(p.LSET.AllCuMask()); o = z.Outline(); o.NewOutline(); [o.Append(p.FromMM(x), p.FromMM(y)) for x, y in ((X0, Y0), (56.05, Y0), (56.05, Y0+HGT), (X0, Y0+HGT))]; b.Add(z)
    p.SaveBoard(path, b)
def place(path):                                            # not `apcb pcb place`: that leaves a footprint's own keep-out areas behind
    import pcbnew as p
    b = p.LoadBoard(path); have = {f.GetReference() for f in b.GetFootprints()}
    if have != set(pos): sys.exit(f"parts differ: {sorted(have ^ set(pos))}")
    for f in b.GetFootprints(): x, y, a = pos[f.GetReference()]; f.SetOrientationDegrees(a); f.SetPosition(V2(x, y))
    p.SaveBoard(path, b)

T, V = [], []                                               # hand-laid copper: (net, layer, width, points), (net, x, y)
def H(net, w, *pts, l="F"): T.append((net, l, w, pts))
def via(net, *pts): V.extend((net, x, y) for x, y in pts)
def layout():
    # tablet pair: hidden module pads 54/55 -> under the module -> test points -> protection -> plug
    H("TAB_DM", .2, (66.85, 68.1), (66.85, 69.2)); H("TAB_DP", .2, (67.65, 68.1), (67.65, 69.2)); via("TAB_DM", (66.85, 69.2)); via("TAB_DP", (67.65, 69.2))
    H("TAB_DP", .2, (67.65, 69.2), (68.15, 69.7), (70.75, 69.7), (71.25, 69.2), (71.25, 62.85), (72.2, 61.9), (80.75, 61.9), (81.65, 62.8), (81.65, 63.9), l="B"); H("TAB_DM", .2, (66.85, 69.2), (67.7, 70.05), (70.9, 70.05), (71.6, 69.35), (71.6, 63.0), (72.35, 62.25), (78.4, 62.25), (79.15, 63.0), (79.15, 63.9), l="B")
    H("TAB_DP", .2, (81.65, 63.9), (81.35, 64.2), (81.35, 66.86), (81.35, 69.14), (80.9, 70.2), (80.9, 72.5)); H("TAB_DM", .2, (79.15, 63.9), (79.45, 64.2), (79.45, 66.86), (79.45, 69.14), (79.9, 70.2), (79.9, 72.5))
    # flashing pair: USB-C -> protection -> bottom side -> 22 ohm -> module pins 13/14
    H("USBC_DP", .2, (102.25, 57.35), (102.25, 56.45), (103.25, 56.45), (103.25, 57.35)); H("USBC_DM", .2, (102.75, 57.35), (102.75, 58.45), (103.75, 58.45), (103.75, 57.35))
    H("USBC_DP", .2, (102.25, 57.35), (102.25, 59.0), (102.05, 59.2), (102.05, 62.14), (102.05, 63.4)); H("USBC_DM", .2, (103.75, 58.45), (103.95, 58.65), (103.95, 62.14), (103.95, 63.4)); via("USBC_DP", (102.05, 63.4)); via("USBC_DM", (103.95, 63.4))
    H("USBC_DP", .2, (102.05, 63.4), (102.05, 64.5), (101.35, 65.2), (97.6, 65.2), (97.6, 63.7), (95.6, 63.7), (95.6, 65.2), (93.0, 65.2), (92.2, 66.0), (92.2, 75.3), (91.5, 76.0), (75.95, 76.0), (75.75, 76.2), l="B"); H("USBC_DM", .2, (103.95, 63.4), (103.95, 64.0), (102.4, 65.55), (93.15, 65.55), (92.55, 66.15), (92.55, 75.45), (91.65, 76.35), (76.9, 76.35), (76.05, 77.2), (73.0, 77.2), (72.95, 77.25), l="B")
    via("USBC_DP", (75.75, 76.24)); H("USBC_DP", .2, (75.75, 76.24), (74.6, 76.24)); via("USBC_DM", (72.95, 77.25)); H("USBC_DM", .2, (72.95, 77.25), (72.95, 76.27))
    H("USB_DP", .2, (74.6, 74.63), (74.05, 74.0), (74.05, 72.75)); H("USB_DM", .2, (72.95, 74.63), (72.78, 74.3), (72.78, 72.75))
    # 3.3 V converter: input cap, inductor and output cap on the top side only
    H("VSYS", .25, (126.35, 55.8), (126.35, 54.7)); H("VSYS", .6, (126.35, 54.7), (126.25, 53.6)); H("BB_L1", .25, (126.35, 56.3), (127.9, 56.3), (128.4, 56.1)); H("BB_L1", .6, (128.4, 56.1), (129.3, 56.0)); H("BB_L2", .25, (126.35, 57.3), (127.9, 57.3), (128.4, 57.5)); H("BB_L2", .6, (128.4, 57.5), (129.3, 57.6))
    H("+3V3", .25, (126.35, 57.8), (126.35, 59.0)); H("+3V3", .6, (126.35, 59.0), (126.25, 60.2))
    # 5 V booster
    H("BST_SW", .3, (126.71, 66.4), (128.6, 66.4)); H("BST_SW", .6, (128.6, 66.4), (129.6, 66.2)); H("+5V", .3, (126.71, 65.9), (126.71, 64.5)); H("+5V", .6, (126.71, 64.5), (126.65, 63.3))
    H("VSYS", .6, (129.6, 67.8), (128.6, 68.6), (127.15, 69.3)); H("VSYS", .25, (125.29, 66.9), (125.29, 67.6), (126.0, 68.1), (127.0, 68.1), (127.15, 68.3), (127.15, 69.3))
    # display booster
    H("DISP_SW", .5, (111.29, 73.6), (112.2, 73.6), (113.65, 73.4)); H("DISP_SW", .5, (113.65, 73.4), (112.2, 72.0), (112.05, 69.4)); H("DISP_SW", .5, (112.2, 73.6), (112.2, 76.3))
    H("DISP_PUMP", .5, (115.55, 73.4), (117.15, 73.7)); H("DISP_PUMP", .5, (117.15, 73.7), (117.15, 71.2)); H("PREVGH", .4, (115.85, 76.3), (117.85, 76.3)); H("PREVGL", .4, (120.45, 71.2), (122.15, 71.3))
    # ground vias next to the converters, under the charger and under the module
    H("GND", .25, (126.35, 56.8), (127.4, 56.8)); small("GND", (127.4, 56.8)); H("GND", .3, (126.71, 66.9), (127.6, 67.2)); via("GND", (127.6, 67.2))
    for a, *vs in (((128.15, 53.6), (129.6, 53.2), (129.6, 54.0)), ((128.15, 60.2), (127.8, 61.6), (128.5, 61.6)), ((132.25, 60.2), (132.0, 61.6), (132.7, 61.6)), ((128.55, 63.3), (129.9, 63.0), (129.9, 63.7)), ((125.25, 69.3), (125.9, 70.6)), ((120.45, 73.7), (120.45, 72.5)), ((119.75, 76.3), (119.6, 75.0)), ((124.05, 71.3), (124.05, 72.7)), ((119.75, 57.6), (121.0, 58.3)), ((116.85, 53.7), (118.2, 53.4), (118.2, 54.0)), ((109.35, 57.5), (109.0, 58.8))):
        for v in vs: H("GND", .4, a, v); via("GND", v)
    via("GND", *[(114.4+dx, 57.6+dy) for dx in (-.42, .42) for dy in (-.42, .42)], *[(65.3+ly, 64-lx) for lx in (-2.2, -.8) for ly in (-.74, .66)])
    # battery and system supply: 0.8 mm on the bottom side
    H("VBAT", .25, (112.94, 57.35), (111.9, 57.35)); H("VBAT", .25, (112.94, 57.85), (111.9, 57.85)); H("VBAT", .6, (111.25, 57.5), (111.25, 59.0)); H("VBAT", .6, (111.25, 59.0), (111.95, 59.0)); via("VBAT", (111.25, 59.0), (111.95, 59.0))
    H("VBAT", .8, (111.95, 59.0), (111.25, 59.0), (111.25, 52.2), (112.25, 51.2), (137.5, 51.2), (138.9, 52.6), (138.9, 57.4), l="B"); H("VBAT", .8, (141.85, 56.7), (138.9, 56.7), (138.9, 57.4)); via("VBAT", (138.9, 56.7), (138.9, 57.4))
    H("VSYS", .25, (115.86, 57.35), (116.9, 57.35)); H("VSYS", .25, (115.86, 57.85), (116.9, 57.85)); H("VSYS", .6, (117.85, 57.6), (117.85, 59.2)); H("VSYS", .6, (117.85, 59.2), (118.55, 59.2)); via("VSYS", (117.85, 59.2), (118.55, 59.2))
    H("VSYS", .8, (117.85, 59.2), (118.8, 59.2), (124.0, 59.2), (124.0, 54.4), (124.8, 53.6), (124.8, 53.0), l="B"); via("VSYS", (124.8, 53.6), (124.8, 53.0)); H("VSYS", .6, (124.8, 53.0), (124.8, 53.6), (126.25, 53.6))
    H("VSYS", .6, (118.8, 59.2), (118.8, 61.6), l="B"); H("VSYS", .8, (124.0, 59.2), (124.0, 70.2), (125.3, 71.5), (127.7, 71.5), l="B"); H("VSYS", .6, (127.15, 69.3), (127.15, 70.8), (127.0, 71.0)); H("VSYS", .6, (127.0, 71.0), (127.7, 71.0)); H("VSYS", .6, (127.0, 71.0), (127.7, 71.0), (127.7, 71.5), l="B"); via("VSYS", (127.0, 71.0), (127.7, 71.0))
    H("+3V3", .6, (125.2, 60.2), (126.25, 60.2), (126.25, 61.6), (126.95, 61.6)); via("+3V3", (125.2, 60.2), (126.25, 61.6), (126.95, 61.6)); H("+3V3", .6, (130.35, 60.2), (130.35, 61.6)); via("+3V3", (130.35, 61.6))
    H("+3V3", .6, (57.35, 75.4), (57.35, 76.8), (58.05, 76.8)); via("+3V3", (57.35, 76.8), (58.05, 76.8)); H("+3V3", .6, (57.35, 75.4), (58.81, 73.9), (58.81, 72.75))
def small(net, *pts): S.update(pts); via(net, *pts)
S = set()                                                   # vias at OSH Park's smallest size

LABELS = [("TABLET", 84.3, 70.3), ("BTN", 88.4, 70.3), ("WAKE", 94.9, 54.6), ("USB-C", 103, 64.8), ("BATTERY", 143.6, 61.2), ("+", 140.7, 58.5), ("-", 140.7, 52.9), ("SD", 131.9, 67.9), ("RST", 55.0, 52.1), ("BOOT", 62.75, 52.1), ("DISPLAY", 101, 73.1), ("1", 108.4, 74.4), ("EPAD MAIN v1", 87.0, 57.2)]
def tidy(b):                                                # readable silkscreen: plug names and test points; part names go to the drawing layer
    import pcbnew as p
    mm = p.FromMM
    for g in list(b.GetDrawings()):
        if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == p.Edge_Cuts: g.SetStart(V2(X0, Y0)); g.SetEnd(V2(X0+W, Y0+HGT))
        if g.GetClass() == "PCB_TEXT": b.Delete(g)
    def text(t, x, y, z=.8): q = p.PCB_TEXT(b); q.SetText(t); q.SetPosition(V2(x, y)); q.SetTextSize(p.VECTOR2I(mm(z), mm(z))); q.SetTextThickness(mm(.13)); q.SetLayer(p.F_SilkS); b.Add(q)
    for t, x, y in LABELS: text(t, x, y, 1.1 if t in "+-" else .8)
    for n, (x, y) in TP.items(): text({"UART_TX": "TX", "UART_RX": "RX", "PREVGH": "VGH", "PREVGL": "VGL", "+5V_TAB": "5V", "TAB_DP": "D+", "TAB_DM": "D-", "+3V3": "3V3"}.get(n, n), *{"VBUS": (112.3, 51.4), "TAB_DP": (83.5, 63.9), "TAB_DM": (77.2, 63.9)}.get(n, (x, y + 1.6)))
    for f in b.GetFootprints():
        r = f.Reference(); r.SetLayer(p.F_Fab); r.SetPosition(f.GetPosition()); r.SetKeepUpright(True); r.SetTextSize(p.VECTOR2I(mm(.6), mm(.6))); r.SetTextThickness(mm(.08)); r.SetVisible(True)
        if f.GetReference().startswith(("TP", "H")): f.SetAttributes(f.GetAttributes() & ~p.FP_EXCLUDE_FROM_BOM)
def hand(path):
    import pcbnew as p
    layout(); b = p.LoadBoard(path); mm = p.FromMM; net = lambda n: b.FindNet(n) or b.FindNet("/" + n) or b.FindNet("/epad_power/" + n)
    for n, l, w, pts in T:
        for a, c in zip(pts, pts[1:]): t = p.PCB_TRACK(b); t.SetStart(V2(*a)); t.SetEnd(V2(*c)); t.SetWidth(mm(w)); t.SetLayer({"F": p.F_Cu, "B": p.B_Cu, "2": p.In2_Cu}[l]); t.SetNet(net(n)); t.SetLocked(True); b.Add(t)
    for n, x, y in V: t = p.PCB_VIA(b); t.SetPosition(V2(x, y)); t.SetWidth(mm(.4572 if (x, y) in S else .5)); t.SetDrill(mm(.254)); t.SetNet(net(n)); t.SetLocked(True); b.Add(t)
    pour(b, p.In1_Cu, "GND"); pour(b, p.In2_Cu, "+3V3"); p.ZONE_FILLER(b).Fill(b.Zones()); p.SaveBoard(path, b)
def zones(path):
    import pcbnew as p
    b = p.LoadBoard(path)
    tidy(b)
    if len([z for z in b.Zones() if not z.GetIsRuleArea()]) < 4: pour(b, p.F_Cu, "GND"); pour(b, p.B_Cu, "GND")
    p.ZONE_FILLER(b).Fill(b.Zones()); p.SaveBoard(path, b)

def drawing(path, out, name="epad_main v1, parts side", back=False):                                     # placement picture for soldering: pads, outline, name and value of every part
    import pcbnew as p
    b = p.LoadBoard(path); mm = p.ToMM; s = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{X0-2} {Y0-4} {W+4} {HGT+6}" width="2600" font-family="Helvetica, Arial, sans-serif" text-anchor="middle">\n<rect x="{X0-2}" y="{Y0-4}" width="{W+4}" height="{HGT+6}" fill="#fff"/><rect x="{X0}" y="{Y0}" width="{W}" height="{HGT}" fill="#f4f7f4" stroke="#222" stroke-width=".15"/>\n'
    mx = (lambda x: 2*X0 + W - x) if back else (lambda x: x)         # the back is drawn as you see it, mirrored
    for f in b.GetFootprints():
        if f.IsFlipped() != back: continue
        r = f.GetReference(); v = f.GetValue(); box = [1e9, 1e9, -1e9, -1e9]
        for d in f.Pads():
            q = d.GetEffectivePolygon(p.B_Cu if back else p.F_Cu, p.ERROR_INSIDE).Outline(0); pts = [(mx(mm(q.CPoint(i).x)), mm(q.CPoint(i).y)) for i in range(q.PointCount())]
            one = d.GetNumber() in ("1", "A1") and len(f.Pads()) > 2 or v == "MBR0530" and d.GetNumber() == "1"
            s += f'<polygon points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in pts)}" fill="{"#e08a3c" if one else "#c9ced6"}"/>'
            for x, y in pts: box = [min(box[0], x), min(box[1], y), max(box[2], x), max(box[3], y)]
        if r.startswith("H"): continue
        w, h = box[2]-box[0], box[3]-box[1]; cx, cy = (box[0]+box[2])/2, (box[1]+box[3])/2; tp = r.startswith("TP"); up = h > 1.6*w and not tp and w < 3
        s += f'<rect x="{box[0]:.2f}" y="{box[1]:.2f}" width="{w:.2f}" height="{h:.2f}" fill="none" stroke="#667" stroke-width=".05"/>'
        L = max(w, h); lines = [r, v[:26]]; z = min(.62, 1.75*L/max(len(t) for t in lines)) if not tp else .5; z = min(z, .43*max(.9, min(w, h)) if min(w, h) < 2 else .9)
        s += f'<g transform="translate({cx:.2f} {cy:.2f}){" rotate(-90)" if up else ""}" font-size="{z:.2f}"><text y="-.03" font-weight="bold" fill="#103a6b">{lines[0]}</text><text y="{z:.2f}" fill="#111">{lines[1]}</text></g>\n'
    s += f'<text x="{X0}" y="{Y0-1.8}" font-size="1.4" text-anchor="start">{name}. Orange = pin 1 (cathode on diodes).</text></svg>\n'; open(out, "w").write(s)

if __name__ == "__main__":
    c = sys.argv[1]
    if c == "md":
        open("hardware/epad_main.kicad_sch.md", "w").write(md()); open("hardware/epad_power.kicad_sch.md", "w").write(power_md()); open("hardware/epad_main.kicad_sym", "w").write(symbols()); footprints()
        open("hardware/fp-lib-table", "w").write('(fp_lib_table\n  (version 7)\n  (lib (name "epad_main")(type "KiCad")(uri "${KIPRJMOD}/epad_main.pretty")(options "")(descr "parts KiCad lacks"))\n)\n')
    if c in ("blank", "place", "hand", "zones"): globals()[c](sys.argv[2])
    if c == "drawing": drawing(sys.argv[2], sys.argv[3])
