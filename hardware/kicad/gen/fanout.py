"""Fan out GND and +3V3 SMD pads to the inner planes: a short track + a through via next to each pad.

Through-hole pads already reach In1 (GND) / In2 (+3V3). The via spot is searched outward from the pad
(away from its own part first) and must keep 0.2 mm from other-net pads, other vias, courtyards of other
parts and the board edge. Pads it can't fan out are listed (the router then connects them on the surface).
Usage: /usr/bin/python3.12 fanout.py KICAD_DIR
"""
import math, os, sys
import pcbnew

KDIR = sys.argv[1]
PCB = os.path.join(KDIR, "CNC_Board.kicad_pcb")
NETS = {"GND", "+3V3"}
VIA_D, VIA_DRILL, TRACK_W, CLR = 0.6, 0.3, 0.3, 0.2
OX, OY, W, H = 100.0, 100.0, 110.0, 80.0

board = pcbnew.LoadBoard(PCB)
mm = pcbnew.ToMM
nm = pcbnew.FromMM


def box(b, grow=0.0):
    return (mm(b.GetX()) - grow, mm(b.GetY()) - grow, mm(b.GetX() + b.GetWidth()) + grow, mm(b.GetY() + b.GetHeight()) + grow)


def seg_box_dist(ax, ay, bx, by, r):
    """distance from segment a-b to rectangle r"""
    best = 1e9
    for t in [i / 20 for i in range(21)]:
        x, y = ax + (bx - ax) * t, ay + (by - ay) * t
        dx = max(r[0] - x, 0, x - r[2]); dy = max(r[1] - y, 0, y - r[3])
        best = min(best, math.hypot(dx, dy))
    return best


pads = []           # (box, netname, footprint ref)
crt = {}            # ref -> courtyard box
for fp in board.GetFootprints():
    ref = fp.GetReference()
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            b = g.GetBoundingBox(); xs += [mm(b.GetX()), mm(b.GetX() + b.GetWidth())]; ys += [mm(b.GetY()), mm(b.GetY() + b.GetHeight())]
    if xs:
        crt[ref] = (min(xs), min(ys), max(xs), max(ys))
    for p in fp.Pads():
        pads.append((box(p.GetBoundingBox()), p.GetNetname(), ref, p))
vias = [(mm(v.GetPosition().x), mm(v.GetPosition().y), v.GetNetname()) for v in board.Tracks() if v.GetClass() == "PCB_VIA"]
trk0 = [(mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), t.GetNetname(), mm(t.GetWidth()), t.GetLayer())
        for t in board.Tracks() if t.GetClass() == "PCB_TRACK"]


def pt_seg(px_, py_, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((px_ - x1) * dx + (py_ - y1) * dy) / L))
    return math.hypot(px_ - (x1 + u * dx), py_ - (y1 + u * dy))
# thermal vias inside pads (RP2350 exposed pad) count as obstacles for others too
done, failed = 0, []

for fp in board.GetFootprints():
    ref = fp.GetReference()
    cx, cy = mm(fp.GetPosition().x), mm(fp.GetPosition().y)
    for p in fp.Pads():
        net = p.GetNetname()
        if net not in NETS or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or not p.IsOnLayer(pcbnew.F_Cu):
            continue
        if ref == "U1" and p.GetNumber() == "61":
            continue                                    # exposed pad: has its own thermal vias
        px, py = mm(p.GetPosition().x), mm(p.GetPosition().y)
        pb = box(p.GetBoundingBox())
        base = math.atan2(py - cy, px - cx) if (px, py) != (cx, cy) else 0.0
        found = None
        for dang in (0, 45, -45, 90, -90, 135, -135, 180):
            a = base + math.radians(dang)
            ux, uy = math.cos(a), math.sin(a)
            # distance from pad centre to its edge along this direction
            half = min(abs((pb[2] - pb[0]) / 2 / ux) if abs(ux) > 1e-6 else 1e9,
                       abs((pb[3] - pb[1]) / 2 / uy) if abs(uy) > 1e-6 else 1e9)
            for k in range(0, 18):
                d = half + VIA_D / 2 + 0.15 + 0.1 * k
                vx, vy = px + ux * d, py + uy * d
                if not (OX + 0.8 < vx < OX + W - 0.8 and OY + 0.8 < vy < OY + H - 0.8):
                    continue
                ok = True
                for (b, n2, r2, p2) in pads:
                    if p2 is p:
                        continue
                    same = (n2 == net)
                    dx = max(b[0] - vx, 0, vx - b[2]); dy = max(b[1] - vy, 0, vy - b[3])
                    if math.hypot(dx, dy) < VIA_D / 2 + (0.05 if same else CLR):
                        ok = False; break
                    if not same and seg_box_dist(px, py, vx, vy, b) < TRACK_W / 2 + CLR:
                        ok = False; break
                if not ok:
                    continue
                for (x2, y2, n2) in vias:
                    if math.hypot(x2 - vx, y2 - vy) < VIA_D + CLR:
                        ok = False; break
                if not ok:
                    continue
                for (x1, y1, x2, y2, n2, w2, l2) in trk0:
                    if n2 == net:
                        continue
                    # the via goes through both layers; the stub runs on F.Cu
                    if pt_seg(vx, vy, x1, y1, x2, y2) < VIA_D / 2 + w2 / 2 + CLR:
                        ok = False; break
                    if l2 == pcbnew.F_Cu:
                        steps = [(px + (vx - px) * i / 10, py + (vy - py) * i / 10) for i in range(11)]
                        if min(pt_seg(sx, sy, x1, y1, x2, y2) for sx, sy in steps) < TRACK_W / 2 + w2 / 2 + CLR:
                            ok = False; break
                if not ok:
                    continue
                for r2, cb in crt.items():
                    if r2 != ref and cb[0] - 0.1 < vx < cb[2] + 0.1 and cb[1] - 0.1 < vy < cb[3] + 0.1:
                        ok = False; break
                if ok:
                    found = (vx, vy); break
            if found:
                break
        if not found:
            failed.append(f"{ref}.{p.GetNumber()}({net})")
            continue
        vx, vy = found
        ni = board.FindNet(net)
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(p.GetPosition()); t.SetEnd(pcbnew.VECTOR2I(nm(vx), nm(vy))); t.SetWidth(nm(TRACK_W))
        t.SetLayer(pcbnew.F_Cu); t.SetNet(ni); board.Add(t)
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(nm(vx), nm(vy))); v.SetWidth(nm(VIA_D)); v.SetDrill(nm(VIA_DRILL))
        v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(ni); board.Add(v)
        vias.append((vx, vy, net))
        pads.append(((vx - VIA_D / 2, vy - VIA_D / 2, vx + VIA_D / 2, vy + VIA_D / 2), net, ref, None))
        done += 1

# second pass: a straight track to the nearest same-net copper (pad or fan-out via) that it can reach cleanly
tracks = [(mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), t.GetNetname())
          for t in board.Tracks() if t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.F_Cu]
tracks += [(mm(v.GetPosition().x), mm(v.GetPosition().y), mm(v.GetPosition().x), mm(v.GetPosition().y), v.GetNetname())
           for v in board.Tracks() if v.GetClass() == "PCB_VIA"]


def seg_seg_dist(a, b, c, d):
    best = 1e9
    for t in [i / 20 for i in range(21)]:
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        for u in [i / 20 for i in range(21)]:
            x2, y2 = c[0] + (d[0] - c[0]) * u, c[1] + (d[1] - c[1]) * u
            best = min(best, math.hypot(x - x2, y - y2))
    return best


still = []
padobj = {f"{r}.{p.GetNumber()}": p for (_, _, r, p) in pads if p is not None}
for name in failed:
    key = name.split("(")[0]
    p = padobj[key]; net = p.GetNetname()
    px, py = mm(p.GetPosition().x), mm(p.GetPosition().y)
    targets = []
    for (b, n2, r2, p2) in pads:
        if n2 == net and p2 is not p:
            tx, ty = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            if p2 is not None and p2.GetParent().GetReference() == "U1" and p2.GetNumber() == "61":
                tx, ty = min(max(px, b[0] + 0.3), b[2] - 0.3), min(max(py, b[1] + 0.3), b[3] - 0.3)   # nearest point of the exposed pad
            targets.append((math.hypot(tx - px, ty - py), tx, ty))
    targets.sort()
    ok_t = None
    for dist, tx, ty in targets:
        if dist > 4.0:
            break
        ok = True
        for (b, n2, r2, p2) in pads:
            if n2 == net or p2 is p:
                continue
            if seg_box_dist(px, py, tx, ty, b) < 0.25 / 2 + 0.15:
                ok = False; break
        if ok:
            for (x1, y1, x2, y2, n2) in tracks:
                if n2 != net and seg_seg_dist((px, py), (tx, ty), (x1, y1), (x2, y2)) < 0.25 / 2 + VIA_D / 2 + 0.15:
                    ok = False; break
        if ok:
            ok_t = (tx, ty); break
    if not ok_t:
        still.append(name); continue
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(p.GetPosition()); t.SetEnd(pcbnew.VECTOR2I(nm(ok_t[0]), nm(ok_t[1]))); t.SetWidth(nm(0.25))
    t.SetLayer(pcbnew.F_Cu); t.SetNet(board.FindNet(net)); board.Add(t)
    tracks.append((px, py, ok_t[0], ok_t[1], net))
    done += 1

board.Save(PCB)
print(f"connected {done} pads to the planes; left for the router: {len(still)} {' '.join(still)}")
