"""Parts to buy, shared by both boards: value -> (MPN, manufacturer, DigiKey number). Checked with `apcb digikey` on 2026-12-24."""
BUY = {
 "TMUX1108PW": ("TMUX1108PWR", "Texas Instruments", "296-53256-1-ND"),
 "TMUX1119DBV": ("TMUX1119DBVR", "Texas Instruments", "296-TMUX1119DBVRCT-ND"),
 "SN74AC244PW": ("SN74AC244PWR", "Texas Instruments", "296-SN74AC244PWRCT-ND"),
 "OPA354DBV": ("OPA354AIDBVR", "Texas Instruments", "296-26279-1-ND"),          # replaces OPA365: same pinout, in stock
 "JST SH": ("SM10B-SRSS-TB", "JST", "455-SM10B-SRSS-TBCT-ND"),
 "TEENSY": ("PPTC241LFBN-RC", "Sullins", "S7022-ND"),
 "DISPLAY": ("61300811121", "Wurth Elektronik", "732-5321-ND"),
 "HIGH GAIN": ("PRPC002SAAN-RC", "Sullins", "35-PRPC002SAAN-RC-ND"),
 "270": ("ERJ-3EKF2700V", "Panasonic", "P270HCT-ND"),
 "220": ("RC0603FR-07220RL", "YAGEO", "311-220HRCT-ND"),
 "47": ("RC0603FR-0747RL", "YAGEO", "311-47.0HRCT-ND"),
 "1k": ("RC0603FR-101KL", "YAGEO", "13-RC0603FR-101KLCT-ND"),
 "1.1k": ("RC0603FR-071K1L", "YAGEO", "311-1.10KHRCT-ND"),
 "100k": ("CRCW0603100KFKEA", "Vishay Dale", "541-100KHCT-ND"),
 "100nF": ("CC0603KRX7R9BB104", "YAGEO", "311-1344-1-ND"),
 "1uF": ("CGA3E1X7R1C105K080AC", "TDK", "445-12539-1-ND"),
 "10uF": ("C0805C106K8RAC3123", "KEMET", "399-C0805C106K8RAC3123CT-ND"),
 "22uF": ("C2012X5R1A226M125AE", "TDK", "445-C2012X5R1A226M125AECT-ND"),
 "220pF C0G": ("CL10C221JB8NNNC", "Samsung", "1276-1048-1-ND"),
 "3.9nF C0G": ("GRM2165C1H392JA01D", "Murata", "490-3045-1-ND"),
 "22uH": ("CBC3225T220KR", "Taiyo Yuden", "587-3067-1-ND"),
 "600R@100MHz": ("BLM18AG601SN1D", "Murata", "490-1014-1-ND"),
}
def buy(value, footprint=""):
    """(MPN, manufacturer, DigiKey number), or blanks for things that are not bought (screw holes, test points, net ties)."""
    return BUY["JST SH"] if "JST_SH" in footprint else BUY["TEENSY"] if value.startswith("TEENSY") else BUY.get(value, ("",)*3)

# Not on a board: (value of BUY or a full tuple, quantity, what for)
EXTRAS = [
 (("20359", "SparkFun", "1568-20359-ND"), 1, "Teensy 4.1 without Ethernet, no pins fitted"),
 (("PRPC024SAAN-RC", "Sullins", "35-PRPC024SAAN-RC-ND"), 2, "24-pin strips to solder on the Teensy"),
 (("A10SR10SR30K152A", "JST", "455-3727-ND"), 3, "10-pin sensor cable 152 mm, wired 1 to 1 (the ...B version is reversed)"),
 (("QPC02SXGN-RC", "Sullins", "S9337-ND"), 1, "jumper for HIGH GAIN"),
] + [(BUY[v], n, "spares") for v, n in (("270", 5), ("220", 4), ("47", 4), ("1k", 5), ("1.1k", 5), ("100k", 4), ("100nF", 5), ("1uF", 3), ("220pF C0G", 4), ("3.9nF C0G", 2), ("22uH", 1), ("600R@100MHz", 2))]
if __name__ == "__main__":                                  # order CSV of the extras, in apcb's column layout
    import csv, sys
    w = csv.writer(open(sys.argv[1], "w", newline="")); w.writerow("Digi-Key Part Number,Quantity,Manufacturer Part Number,Manufacturer,Customer Reference,Description,Value,Footprint".split(","))
    for (m, f, d), n, why in EXTRAS: w.writerow([d, n, m, f, "spare" if why == "spares" else "extra", why, "", ""])
