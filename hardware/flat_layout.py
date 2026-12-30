"""Coil copper for emr_flat (three flat, edge-to-edge tiles behind a 5.76" panel).
Coils: vertical runs on F.Cu, horizontal runs on B.Cu, a via at each corner.
The +x end is the display's RIBBON side: its strip carries two coil switches and the JST SH cable socket on the BACK, clear of the centred display ribbon, the front stays flat.
  md | payloads <dir> | check | with KiCad python: blank <pcb> | split <pcb> <copy> | merge <pcb> <copy>
The router works on a copy that holds only the strip and a stub of each coil START. A coil is one net, so given the whole
coil it may connect the switch to the coil END and bypass it; check_coils.py measures the finished copper for this.
Origin = centre of the active area at board (100,100); mm, y down."""
import itertools, json, math, random, sys
from parts import buy
OX = OY = 100.0
L, TP, N, TW, VD, VH, CL = 44.0, 0.56, 4, 0.18, 0.59, 0.28, 0.1524
AA_X, AA_Y, GAP = 86.972, 117.668, 0.2
H = L / 2 - 0.71
NX, EDGE = 7, 50.0                                        # outer X coil edges at +-EDGE
PX = round(2*EDGE / (NX - 1 + 1.93), 3); HX = round(PX * 0.965, 3)
YT = H - 4.8; HY = (YT + 3.0) / 2; PY = YT - HY          # outer Y coils reach 3 mm past the centre
X0, X1 = -EDGE - 0.71, 60.4                               # board edges
DISP = (-46.116, 53.384)                                  # display glass edges (2.63 mm border, 9.9 mm at the ribbon)
# name: x left, x right, y centre, half height. Y ends are tucked into the gap between the outer two X coils
COILS = {f"X{i+1}": (round((i-3)*PX - HX, 3), round((i-3)*PX + HX, 3), 0.0, H - (2.4 if i % 2 else 0)) for i in range(NX)}
COILS |= {f"Y{i+1}": (-EDGE + 2.4*s, EDGE - 0.1 - 2.8*s, (i-1)*PY, HY) for i, s in enumerate((1, 2, 3))}
ROWS = "X1 X2 X3 Y1 Y2 Y3 X4 X5 X6 X7".split()            # switch order, top to bottom
row_y = lambda i: (i - 4.5) * 2.54
XT, XB, XS = 50.95, 52.6, 53.1                           # net-tie pad, VMID bus, end of the start leads
SPIN = [9, 7, 6, 5, 4]                                    # TMUX1108 pins S8 S4 S3 S2 S1
CABLE = "+3V3A GND A0 A1 A2 EN_A EN_B VMID BUS VMID".split()
r4 = lambda q: (round(q[0], 4), round(q[1], 4))

def free(y):
    """May a horizontal B.Cu lead (with a via) run at y?"""
    for _, _, cy, h in COILS.values():
        for e, s in ((cy + h, -1), (cy - h, 1)):
            lo, hi = sorted((e, e + s*(N-1)*TP))
            if lo - 0.545 < y < hi + 0.545: return False
    return abs(y) < H

def leads():
    """20 lead heights in header order, as close to their pins as the coil bands allow."""
    tgt = [row_y(i//2) + 1.27*(i % 2) for i in range(20)]
    ys = [round(-15 + .01*k, 2) for k in range(3001)]; ok = [free(y) for y in ys]; INF = 1e9
    best = [[INF]*len(ys)]; back = []
    prev = [0.0]*len(ys)
    for i, t in enumerate(tgt):
        _, _, cy, h = COILS[ROWS[i//2]]; lim = h - (N-1)*TP - 0.6
        cur, bk, run, arg = [INF]*len(ys), [-1]*len(ys), INF, -1
        for k, y in enumerate(ys):
            j = k - 57 if i else k
            if j >= 0 and prev[j] < run: run, arg = prev[j], j
            if ok[k] and abs(y - cy) < lim and run < INF: cur[k] = run + abs(y-t) + (0.3 if abs(y-t) > 1e-6 else 0); bk[k] = arg
        prev = cur; back.append(bk)
    k = min(range(len(ys)), key=lambda k: prev[k]); assert prev[k] < INF, "no room for leads"
    out = []
    for bk in reversed(back): out.append(ys[k]); k = bk[k]
    return out[::-1], tgt

def seg_d(s, t):
    g = lambda i: max(0, min(s[0][i], s[1][i]) - max(t[0][i], t[1][i]), min(t[0][i], t[1][i]) - max(s[0][i], s[1][i]))
    return math.hypot(g(0), g(1))

def route():
    """{coil: (segments [(a, b, layer)], vias)}, return lead heights"""
    ly, _ = leads(); out = {}
    for r, c in enumerate(ROWS):
        x0, x1, cy, h = COILS[c]; S = []; ys, ye = ly[2*r], ly[2*r+1]
        p = [(XS, ys), (x1, ys)]
        for k in range(N): a, b = k*TP, h - k*TP; p += [(x1 - a, cy + b), (x0 + a, cy + b), (x0 + a, cy - b), (x1 - a - TP, cy - b)]
        p += [(x1 - N*TP, ye), (XT, ye)]; p = [r4(q) for q in p]
        for a, b in zip(p, p[1:]):
            assert a[0] == b[0] or a[1] == b[1]; S.append((a, b, "F.Cu" if a[0] == b[0] else "B.Cu"))
        out[c] = (S, sorted(set(p[1:-1])))
    return out, [ly[2*r+1] for r in range(10)]

def payloads():
    R, ret = route(); P = lambda q: [round(OX+q[0], 4), round(OY+q[1], 4)]; add = []
    for c, (S, V) in R.items():
        add += [dict(kind="segment", start=P(a), end=P(b), width=TW, layer=l, net=f"/COIL_{c}") for a, b, l in S]
        add += [dict(kind="via", position=P(v), size=VD, drill=VH, net=f"/COIL_{c}") for v in V]
    add.append(dict(kind="segment", start=P((XB, min(ret))), end=P((XB, max(ret))), width=0.5, layer="F.Cu", net="/VMID"))
    add += [dict(kind="segment", start=P((XT + 1, y)), end=P((XB, y)), width=0.3, layer="B.Cu", net="/VMID") for y in ret]
    add += [dict(kind="via", position=P((XB, y)), size=VD, drill=VH, net="/VMID") for y in ret]
    place = {f"NT{r+1}": dict(x=OX+XT+0.5, y=round(OY+y, 4), angle=0, layer="B.Cu") for r, y in enumerate(ret)}
    for ref, x, y, a in PARTS: place[ref] = dict(x=OX+x, y=OY+y, angle=a, layer="B.Cu")
    place |= {f"H{i+1}": dict(x=OX+57.2, y=OY+y, angle=0) for i, y in enumerate((-19.4, 5.1))}
    return place, dict(add=add)
PARTS = [("U1", 56.4, -11.6, 90), ("U2", 56.4, -2.75, 90), ("J1", 57.2, 14.5, 270), ("C_1", 54.4, -16.4, 0), ("R_1", 57.8, -16.4, 0), ("C_2", 54.4, 1.95, 0), ("R_2", 57.8, 1.95, 0)]

def md():
    t = lambda rows: "".join("| " + " | ".join(str(c) for c in r) + " |\n" + ("|---"*len(r) + "|\n" if i == 0 else "") for i, r in enumerate(rows)) + "\n"; q = lambda x: f"`{x}`"
    s = """# `emr_flat.kicad_sch` — flat EMR pen sensor tile for the 5.76" GDEH0576T81

GENERATED by flat_layout.py: edit that, not this file. Three identical boards lie edge to edge, 44.2 mm apart, behind the display.
7 X coils and 3 Y coils, 4 turns each. The strip on the display's ribbon side has two coil switches and a 10-way JST SH socket on the back.
Each coil starts at a switch input and returns to VMID through a net tie. Fully rebuilt by build_flat.sh.

## Lib imports

"""
    s += t([("Lib ID", "Source")] + [(q(x), q("${KS}/" + x.split(":")[0] + ".kicad_sym")) for x in ("Connector_Generic_MountingPin:Conn_01x10_MountingPin", "Analog_Switch:TMUX1108PW", "Device:NetTie_2", "Mechanical:MountingHole")])
    s += "## Defaults\n\n" + t([("Refdes prefix", "Lib ID", "Footprint"), ("`R_`", "`Device:R`", "`Resistor_SMD:R_0603_1608Metric`"), ("`C_`", "`Device:C`", "`Capacitor_SMD:C_0603_1608Metric`")])
    act = ([("Ref", "Value", "Description", "KiCad Symbol", "KiCad Footprint", "MPN", "Manufacturer", "DigiKey"), ("J1", "TO DRIVER", "10-way JST SH socket", "`Connector_Generic_MountingPin:Conn_01x10_MountingPin`", "`Connector_JST:JST_SH_SM10B-SRSS-TB_1x10-1MP_P1.00mm_Horizontal`")]
        + [(f"U{i}", "TMUX1108PW", "coil switch", "`Analog_Switch:TMUX1108PW`", "`Package_SO:TSSOP-16_4.4x5mm_P0.65mm`") for i in (1, 2)] + [(f"NT{i+1}", "NetTie", f"end of coil {c}", "`Device:NetTie_2`", "`NetTie:NetTie-2_SMD_Pad0.5mm`") for i, c in enumerate(ROWS)]
        + [(f"H{i}", "M2", "plate screw", "`Mechanical:MountingHole`", "`MountingHole:MountingHole_2.2mm_M2`") for i in (1, 2)])
    s += "### 2.1 Active components and connectors\n\n" + t(act[:1] + [(*x, *(q(m) if m else "—" for m in buy(x[1], x[4]))) for x in act[1:]])
    s += "### 2.2 Passives\n\n" + t([("Ref", "Value", "Footprint override", "Symbol override", "Function", "MPN", "Manufacturer", "DigiKey")] + [(f"C_{i}", "100nF", "—", "—", "switch supply", *map(q, buy("100nF"))) for i in (1, 2)] + [(f"R_{i}", "100k", "—", "—", "switch off when unplugged", *map(q, buy("100k"))) for i in (1, 2)])
    s += "### J1 (J1) — pin-by-pin\n\n" + t([("Pin", "Name", "Net")] + [(i+1, n, q(n)) for i, n in enumerate(CABLE)] + [("MP", "MP", "`GND`")])
    for i, e in enumerate(("EN_A", "EN_B")):
        s += f"### U{i+1} (U{i+1}) — pin-by-pin\n\n" + t([("Pin", "Name", "Net")] + [(k, n, q(n)) for k, n in ((1, "A0"), (2, e), (3, "GND"), (8, "BUS"), (10, "GND"), (11, "GND"), (12, "GND"), (13, "+3V3A"), (14, "GND"), (15, "A2"), (16, "A1"))] + [(SPIN[j], "S", q(f"COIL_{ROWS[5*i+j]}")) for j in range(5)])
    for i, c in enumerate(ROWS): s += f"### NT{i+1} (NT{i+1}) — pin-by-pin\n\n" + t([("Pin", "Name", "Net"), (1, "coil", q(f"COIL_{c}")), (2, "return", "`VMID`")])
    s += "## Passive wiring\n\n" + t([("Ref", "Pin 1", "Pin 2"), ("C_1", "`+3V3A`", "`GND`"), ("C_2", "`+3V3A`", "`GND`"), ("R_1", "`EN_A`", "`GND`"), ("R_2", "`EN_B`", "`GND`")])
    s += "## Stackup\n\n" + t([("Copper layer", "Copper weight", "Purpose"), ("`F.Cu`", "1 oz", "runs along Y"), ("`B.Cu`", "1 oz", "runs along X, parts")]) + "### Stackup options\n\n" + t([("Option", "Value"), ("Board thickness", "1.6 mm"), ("Copper finish", "ENIG")])
    s += "## Net classes\n\n" + t([("Class", "Track width", "Clearance", "Via diameter", "Via drill", "Nets"), ("`Default`", "0.18 mm", "0.1524 mm", "0.59 mm", "0.28 mm", "—"), ("`Power`", "0.3 mm", "0.1524 mm", "0.59 mm", "0.28 mm", "`/VMID`, `/BUS`, `/+3V3A`, `GND`")])
    return s

def check():
    """Shorted turns are invisible to DRC (same net), so check spacing inside each coil here."""
    R, _ = route(); bad = 0
    for c, (S, V) in R.items():
        touch = lambda s, t: any(p == q for p in s[:2] for q in t[:2])
        near = lambda v, s: any(v in u[:2] and touch(u, s) and math.dist(u[0], u[1]) < 0.6 for u in S)
        tt = min(seg_d(s, t) - TW for s, t in itertools.combinations(S, 2) if s[2] == t[2] and not touch(s, t))
        vt = min(seg_d((v, v), s) - TW/2 - VD/2 for v in V for s in S if v not in s[:2] and not near(v, s))
        vv = min(math.dist(a, b) - VD for a, b in itertools.combinations(V, 2)); deg = {}
        for a, b, _ in S: deg[a] = deg.get(a, 0) + 1; deg[b] = deg.get(b, 0) + 1
        ends = sorted((k for k, d in deg.items() if d == 1), key=lambda k: k[0]); path = len(S) == len(deg) - 1 and max(deg.values()) == 2 and [e[0] for e in ends] == [XT, XS]
        lay = {q: {s[2] for s in S if q in s[:2]} for q in deg}; path = path and all((len(lay[q]) == 2) <= (q in V) for q in deg)
        ln = sum(math.dist(a, b) for a, b, _ in S); ok = min(tt, vt, vv) >= CL - 1e-6 and path; bad += not ok
        print(f"{c}: track {tt:.3f} via-track {vt:.3f} via-via {vv:.3f} single path {path}  {ln:.0f} mm  {1.72e-5*ln/(TW*.035):.1f} ohm  {'ok' if ok else 'BAD'}")
    print(f"tile {X1-X0:.2f} x {L:.2f} mm, 3 copies ${5*(X1-X0)*L/645.16:.2f}, assembled {X1-X0:.1f} x {3*L+2*GAP:.1f} mm, past the display glass: {DISP[0]-X0:.1f} mm top, {X1-DISP[1]:.1f} mm ribbon side"); return bad

def blank(path):
    import pcbnew as p
    x0, x1 = X0, X1
    mm = p.FromMM; b = p.NewBoard(path); b.SetCopperLayerCount(2); ds = b.GetDesignSettings()
    ds.m_TrackMinWidth = mm(.1524); ds.m_MinClearance = mm(.1524); ds.m_ViasMinSize = mm(.508); ds.m_MinThroughDrill = mm(.254)
    ds.m_ViasMinAnnularWidth = mm(.127); ds.m_CopperEdgeClearance = mm(.381); ds.m_HoleToHoleMin = mm(.25); ds.m_HoleClearance = mm(.2)
    V = lambda x, y: p.VECTOR2I(mm(OX+x), mm(OY+y))
    r = p.PCB_SHAPE(b, p.SHAPE_T_RECT); r.SetStart(V(x0, -L/2)); r.SetEnd(V(x1, L/2)); r.SetLayer(p.Edge_Cuts); r.SetWidth(mm(.1)); b.Add(r)
    def line(*q):
        s = p.PCB_SHAPE(b, p.SHAPE_T_SEGMENT); s.SetStart(V(*q[:2])); s.SetEnd(V(*q[2:])); s.SetLayer(p.F_SilkS); s.SetWidth(mm(.15)); b.Add(s)
    def text(t, x, y, z=1.0, ang=0, back=False):
        q = p.PCB_TEXT(b); q.SetText(t); q.SetPosition(V(x, y)); q.SetTextSize(p.VECTOR2I(mm(z), mm(z))); q.SetTextThickness(mm(.15)); q.SetTextAngleDegrees(ang); q.SetLayer(p.B_SilkS if back else p.F_SilkS); q.SetMirrored(back); b.Add(q)
    for s in (-1, 1): line(s*AA_X/2, -L/2 + 1, s*AA_X/2, L/2 - 1)
    line(-2, 0, 2, 0); line(0, -2, 0, 2)
    y = AA_Y/2 - (L + GAP)                                  # end of the active area, on the two outer boards
    for s in (-1, 1): line(-AA_X/2, s*y, -AA_X/2 + 5, s*y); line(AA_X/2 - 5, s*y, AA_X/2, s*y)
    text("PEN SIDE  EMR FLAT v3", 0, -4); text("ACTIVE AREA", -AA_X/2 + 1.5, 0, .8, 90); text("DISPLAY RIBBON SIDE", 56.5, 0, 1, 90)
    line(DISP[1], -L/2 + 1, DISP[1], L/2 - 1); text("EMR FLAT v3  BACK", 0, -4, 1, 0, True)
    p.SaveBoard(path, b)

CUT = 52.3                                                # the router only sees copper right of this
def split(path, copy):
    import pcbnew as p
    b = p.LoadBoard(path); mm = p.FromMM; x = mm(OX + CUT)
    for t in list(b.GetTracks()):
        lo, hi = sorted((t.GetStart().x, t.GetEnd().x))
        if hi <= x: b.Delete(t)
        elif lo < x: y = t.GetStart().y; t.SetStart(p.VECTOR2I(x, y)); t.SetEnd(p.VECTOR2I(hi, y))
    for q in b.GetFootprints():
        if q.GetReference().startswith("NT"):
            for d in q.Pads(): d.SetNetCode(0)
    def zone(x0, y0, x1, y1, tracks=True, layers=(p.F_Cu, p.B_Cu)):
        z = p.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowTracks(tracks); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        l = p.LSET(); [l.AddLayer(k) for k in layers]; z.SetLayerSet(l); o = z.Outline(); o.NewOutline()
        for u, v in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): o.Append(mm(OX+u), mm(OY+v))
        b.Add(z)
    k = .38                                                 # apcb grows every area by this much
    for i in range(11): zone(CUT-1.5+k, -22+4*i, CUT-.15-k, -22+4*i+4)
    zone(X1-.06, -22, X1-.01, 22)
    p.SaveBoard(copy, b)

def merge(path, copy):
    import pcbnew as p
    b = p.LoadBoard(path); c = p.LoadBoard(copy); x = p.FromMM(OX + CUT) + 2000; n = 0
    key = lambda t: (t.GetClass(), t.GetLayer(), *sorted(((t.GetStart().x//2000, t.GetStart().y//2000), (t.GetEnd().x//2000, t.GetEnd().y//2000))))
    have = {key(t) for t in b.GetTracks()}
    for t in c.GetTracks():
        if key(t) in have: continue
        if t.GetClass() == "PCB_VIA": q = p.PCB_VIA(b); q.SetPosition(t.GetPosition()); q.SetWidth(p.FromMM(VD)); q.SetDrill(p.FromMM(VH))
        else: q = p.PCB_TRACK(b); q.SetStart(t.GetStart()); q.SetEnd(t.GetEnd()); q.SetWidth(max(t.GetWidth(), p.FromMM(.155))); q.SetLayer(t.GetLayer())
        q.SetNet(b.FindNet(t.GetNetname())); b.Add(q); n += 1
    p.SaveBoard(path, b); print("router items merged:", n)

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "check": sys.exit(check())
    if cmd == "md": open("hardware/emr_flat.kicad_sch.md", "w").write(md())
    if cmd == "blank": blank(sys.argv[2])
    if cmd in ("split", "merge"): globals()[cmd](sys.argv[2], sys.argv[3])
    if cmd == "payloads":
        for n, d in zip(("place", "traces"), payloads()): json.dump(d, open(f"{sys.argv[2]}/{n}.json", "w"), indent=1)
