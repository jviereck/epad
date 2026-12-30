"""Coil copper for emr_tile. Vertical runs on F.Cu, horizontal runs on B.Cu, a via at each corner.
  blank <pcb>   (KiCad python) empty board: outline, silkscreen, OSH Park rules
  payloads <dir>  place.json + traces.json for `apcb pcb place` / `edit-traces`
  check         turn-to-turn gaps inside each coil, which DRC cannot see (same net)
Origin = coil centre, at board (100,100); mm, y down."""
import itertools, json, math, sys
OX = OY = 100.0
L, TP, N, TW, VD, VH = 47.5, 0.56, 4, 0.18, 0.59, 0.28
H = L / 2 - 0.71                        # outermost conductor centre; via then clears the edge by 0.415
HX, PX = 12.55, 13.0                    # X coil half width, pitch
WX = 2 * PX + HX
HY = (H - 4.8 - 0.30) / 2; PY = HY + 0.30
A_Y = [WX + 3.5, WX + 6.3, WX + 3.0]      # Y coil half lengths; Y1/Y3 differ so corner vias clear
A_MID = A_Y[1]
X_RET = A_MID + 0.8; X_BUS = X_RET + 1.7; X_JOG = X_BUS + 0.8; X_HDR = X_JOG + 1.5
LEFT, RIGHT = -(A_MID + 0.71), X_HDR + 1.6
pin_y = lambda n: (n - 5) * 2.54
#  coil: centre x, centre y, half width, half height, header pin, lead y, return y
COILS = {f"X{i+1}": ((i - 2) * PX, 0, HX, H - (2.4 if i % 2 else 0)) for i in range(5)}
COILS |= {f"Y{i+1}": (0, (i - 1) * PY, A_Y[i], HY) for i in range(3)}
LEADS = {"X1": (1, -10.16, -10.85), "X2": (2, -6.5, -5.8), "X3": (3, -5.08, -4.4), "Y1": (4, -2.54, -3.2),
         "Y2": (6, 2.54, 3.2), "Y3": (7, 5.08, 4.4), "X4": (8, 6.5, 5.8), "X5": (9, 10.16, 10.85)}
TIE = {c: f"NT{k+1}" for k, c in enumerate(LEADS)}

def coil_path(name):
    """Lead at the header side, 4 turns inwards, return to the net tie. The right side is cut for both."""
    cx, cy, w, h = COILS[name]; pin, ya, yb = LEADS[name]
    p = [(X_JOG if ya != pin_y(pin) else X_HDR, ya), (cx + w, ya)]
    for k in range(N):
        a, b = w - k * TP, h - k * TP
        p += [(cx + a, cy + b), (cx - a, cy + b), (cx - a, cy - b), (cx + a - TP, cy - b)]
    # the last corner column is turn N's; run it to the return
    p += [(cx + w - N * TP, yb), (X_RET, yb)]
    return [(round(x, 4), round(y, 4)) for x, y in p]

def payloads():
    P = lambda q: [round(OX + q[0], 4), round(OY + q[1], 4)]
    add = []
    def seg(a, b, net, layer): add.append(dict(kind="segment", start=P(a), end=P(b), width=TW, layer=layer, net=net))
    def via(a, net): add.append(dict(kind="via", position=P(a), size=VD, drill=VH, net=net))
    place = {"J1": dict(x=OX + X_HDR, y=OY + pin_y(1), angle=0)}
    for c, (pin, ya, yb) in LEADS.items():
        net = f"/COIL_{c}"; p = coil_path(c)
        for a, b in zip(p, p[1:]):
            assert a[0] == b[0] or a[1] == b[1]
            seg(a, b, net, "F.Cu" if a[0] == b[0] else "B.Cu")
        for q in p[1:]: via(q, net)
        if ya != pin_y(pin):
            via(p[0], net); k = (p[0][0], pin_y(pin)); seg(p[0], k, net, "F.Cu"); seg(k, (X_HDR, k[1]), net, "F.Cu")
        place[TIE[c]] = dict(x=round(OX + X_BUS - 0.5, 4), y=OY + yb, angle=0)
        seg((X_RET, yb), (X_BUS - 1, yb), net, "F.Cu")
    ys = sorted([v[2] for v in LEADS.values()] + [0.0])
    for a, b in zip(ys, ys[1:]): seg((X_BUS, a), (X_BUS, b), "/VMID", "F.Cu")
    seg((X_BUS, 0), (X_HDR, 0), "/VMID", "F.Cu")
    return place, dict(add=add)

def check():
    def d(s, t):
        g = lambda i: max(0, min(s[0][i], s[1][i]) - max(t[0][i], t[1][i]), min(t[0][i], t[1][i]) - max(s[0][i], s[1][i]))
        return math.hypot(g(0), g(1))
    bad = 0
    for c in COILS:
        p = coil_path(c); S = list(zip(p, p[1:])); V = p[1:]
        vert = lambda s: s[0][0] == s[1][0]
        tt = min(d(S[i], S[j]) - TW for i, j in itertools.combinations(range(len(S)), 2) if vert(S[i]) == vert(S[j]))
        vt = min(d((V[k], V[k]), S[i]) - TW/2 - VD/2 for k in range(len(V)) for i in range(len(S)) if i not in (k, k + 1))
        vv = min(d((a, a), (b, b)) - VD for a, b in itertools.combinations(V, 2))
        ln = sum(math.dist(*s) for s in S); ok = min(tt, vt, vv) >= 0.1524; bad += not ok
        print(f"{c}: track gap {tt:.3f}  via-track {vt:.3f}  via-via {vv:.3f}  length {ln:.0f} mm  R(2oz) {1.72e-5*ln/(TW*.07):.2f} ohm  {'ok' if ok else 'BAD'}")
    print(f"tile {RIGHT-LEFT:.2f} x {L:.2f} mm, 3 copies ${5*(RIGHT-LEFT)*L/645.16:.2f}")
    return bad

def blank(path):
    import pcbnew as p
    mm = p.FromMM; b = p.NewBoard(path); b.SetCopperLayerCount(2); ds = b.GetDesignSettings()
    ds.SetBoardThickness(mm(0.8)); ds.m_TrackMinWidth = mm(.1524); ds.m_MinClearance = mm(.1524)
    ds.m_ViasMinSize = mm(.508); ds.m_MinThroughDrill = mm(.254); ds.m_ViasMinAnnularWidth = mm(.127)
    ds.m_CopperEdgeClearance = mm(.381); ds.m_HoleToHoleMin = mm(.25); ds.m_HoleClearance = mm(.2)
    V = lambda x, y: p.VECTOR2I(mm(OX + x), mm(OY + y))
    r = p.PCB_SHAPE(b, p.SHAPE_T_RECT); r.SetStart(V(LEFT, -L/2)); r.SetEnd(V(RIGHT, L/2)); r.SetLayer(p.Edge_Cuts); r.SetWidth(mm(.1)); b.Add(r)
    def line(x0, y0, x1, y1):
        s = p.PCB_SHAPE(b, p.SHAPE_T_SEGMENT); s.SetStart(V(x0, y0)); s.SetEnd(V(x1, y1)); s.SetLayer(p.F_SilkS); s.SetWidth(mm(.15)); b.Add(s)
    def text(t, x, y, z=1.0, ang=0):
        q = p.PCB_TEXT(b); q.SetText(t); q.SetPosition(V(x, y)); q.SetTextSize(p.VECTOR2I(mm(z), mm(z))); q.SetTextThickness(mm(.15))
        q.SetTextAngleDegrees(ang); q.SetLayer(p.F_SilkS); b.Add(q)
    for s in (-1, 1):
        line(s*27.84, -L/2 + 1, s*27.84, L/2 - 1)               # display active-area edges
        line(LEFT + 1, s*(L/2 - 12), -29, s*(L/2 - 12))         # neighbour tile's edge when overlapped
    line(-2, 0, 2, 0); line(0, -2, 0, 2)
    text("PEN SIDE  EMR TILE v1", 0, -4); text("ACTIVE AREA EDGE", -29.2, 0, .8, 90); text("NEXT TILE EDGE", -36, -L/2 + 10.8, .8); text("NEXT TILE EDGE", -36, L/2 - 10.8, .8)
    text("1:X1 2:X2 3:X3 4:Y1 5:VMID", X_HDR - 11, -L/2 + 2, .8) ; text("6:Y2 7:Y3 8:X4 9:X5", X_HDR - 11, L/2 - 2, .8)
    p.SaveBoard(path, b)

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "check": sys.exit(check())
    if cmd == "blank": blank(sys.argv[2])
    if cmd == "payloads":
        for n, d in zip(("place", "traces"), payloads()): json.dump(d, open(f"{sys.argv[2]}/{n}.json", "w"), indent=1)
