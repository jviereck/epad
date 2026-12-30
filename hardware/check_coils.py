"""KiCad python: check_coils.py <emr_flat.kicad_pcb>
Each coil is one net, so DRC cannot tell its start from its end. Walk the real copper from the switch pin to the net tie:
the shortest way must be the whole coil, otherwise some track bypasses turns."""
import heapq, math, sys, pcbnew as p
sys.path.insert(0, __file__.rsplit("/", 1)[0]); import flat_layout as f
b = p.LoadBoard(sys.argv[1]); mm = p.ToMM; bad = 0; R, _ = f.route()
def on(q, s):                                               # position of q along segment s, or None
    (ax, ay), (bx, by) = s; L = math.dist(*s); t = ((q[0]-ax)*(bx-ax) + (q[1]-ay)*(by-ay)) / L**2 if L else 0; t = min(1, max(0, t))
    return t*L if math.dist(q, (ax+t*(bx-ax), ay+t*(by-ay))) < .12 else None
for c in f.ROWS:
    net = f"/COIL_{c}"; segs, nodes = [], []                # node: (x, y, layers)
    for t in b.GetTracks():
        if t.GetNetname() != net: continue
        s, e = [(mm(q.x), mm(q.y)) for q in (t.GetStart(), t.GetEnd())]
        if t.GetClass() == "PCB_VIA": nodes.append((*s, "FB"))
        else: l = "F" if t.GetLayer() == p.F_Cu else "B"; segs.append((s, e, l)); nodes += [(*s, l), (*e, l)]
    A = {i: [] for i in range(len(nodes))}
    def link(i, j, d): A[i].append((j, d)); A[j].append((i, d))
    for i in range(len(nodes)):
        for j in range(i):
            if math.dist(nodes[i][:2], nodes[j][:2]) < .12 and set(nodes[i][2]) & set(nodes[j][2]): link(i, j, 0)
    for s, e, l in segs:
        k = sorted((o, i) for i, q in enumerate(nodes) if l in q[2] and (o := on(q[:2], (s, e))) is not None)
        for (o1, i), (o2, j) in zip(k, k[1:]): link(i, j, o2 - o1)
    ends = {}
    for fp in b.GetFootprints():
        for d in fp.Pads():
            if d.GetNetname() == net:
                r = d.GetBoundingBox(); ends[fp.GetReference()[0]] = [i for i, q in enumerate(nodes) if "B" in q[2] and r.Contains(p.VECTOR2I(p.FromMM(q[0]), p.FromMM(q[1])))]
    D = {i: 0 for i in ends["U"]}; H = [(0, i) for i in D]; heapq.heapify(H)
    while H:
        d, i = heapq.heappop(H)
        if d > D[i]: continue
        for j, w in A[i]:
            if d + w < D.get(j, 1e9): D[j] = d + w; heapq.heappush(H, (d + w, j))
    got = min((D[i] for i in ends["N"] if i in D), default=0); full = sum(math.dist(a, z) for a, z, _ in R[c][0]); ok = got > .97*full - 4; bad += not ok
    print(f"{c}: switch pin to VMID {got:.0f} mm of {full:.0f} mm coil  {'ok' if ok else 'BYPASSED'}")
sys.exit(bool(bad))
