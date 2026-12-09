"""Finish the routing that Freerouting left: plane pads that need a via, and leftover signal gaps.

Obstacles are rasterised (0.05 mm) from KiCad's own copper shapes, grown by clearance + half the track width.
- GND / +3V3 pads not yet reaching their plane: route on F.Cu to the nearest spot where a via fits, add the via.
- Other unconnected pairs (from KiCad's DRC): route between the two items on F.Cu/B.Cu, with vias allowed.
- Outer GND pours drop islands that touch nothing.
Usage: /usr/bin/python3.12 finish_route.py KICAD_DIR
"""
import heapq, math, os, re, sys
import numpy as np
import pcbnew
from PIL import Image, ImageDraw

KDIR = sys.argv[1]
PCB = os.path.join(KDIR, "CNC_Board.kicad_pcb")
RES = 0.025                      # mm per cell
OX, OY, W, H = 100.0, 100.0, 110.0, 80.0
NX, NY = int(W / RES) + 1, int(H / RES) + 1
TW, CLR, VD, VDR = 0.15, 0.16, 0.5, 0.25   # track, clearance (+0.02 margin), via
PLANES = {"GND", "+3V3"}
KEEP = ("XIN", "XOUT", "VREG", "USB", "QSPI", "+1V1", "RUN")   # never ripped up
board = pcbnew.LoadBoard(PCB)
for z in [z for z in board.Zones()]:   # outer pours only made islands; In1/In2 planes do the job
    if z.GetLayerSet().Contains(pcbnew.F_Cu) or z.GetLayerSet().Contains(pcbnew.B_Cu):
        board.Delete(z)


def cell(x_nm, y_nm):
    return int(round((pcbnew.ToMM(x_nm) - OX) / RES)), int(round((pcbnew.ToMM(y_nm) - OY) / RES))


def poly_cells(item, layer, grow_mm):
    out = []
    if item.GetClass() in ("PCB_TRACK", "PCB_VIA", "PCB_ARC"):
        # tracks/vias: thick segment approximated as a polygon (ERROR_LOC enum is not exported in KiCad 7)
        a, b = item.GetStart(), item.GetEnd()
        w = item.GetWidth() if item.GetClass() != "PCB_VIA" else item.GetWidth()
        r = pcbnew.ToMM(w) / 2 + grow_mm
        ax, ay = pcbnew.ToMM(a.x), pcbnew.ToMM(a.y); bx, by = pcbnew.ToMM(b.x), pcbnew.ToMM(b.y)
        dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy)
        pts = []
        ang0 = math.atan2(dy, dx) if L > 1e-6 else 0.0
        for k in range(13):                       # half circle around b then around a
            t = ang0 - math.pi / 2 + math.pi * k / 12
            pts.append((bx + r * math.cos(t), by + r * math.sin(t)))
        for k in range(13):
            t = ang0 + math.pi / 2 + math.pi * k / 12
            pts.append((ax + r * math.cos(t), ay + r * math.sin(t)))
        return [[(int(round((x - OX) / RES)), int(round((y - OY) / RES))) for x, y in pts]]
    sps = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(sps, layer, pcbnew.FromMM(grow_mm), pcbnew.FromMM(0.005))
    for i in range(sps.OutlineCount()):
        ol = sps.Outline(i)
        out.append([cell(ol.CPoint(k).x, ol.CPoint(k).y) for k in range(ol.PointCount())])
    return out


def items_on(layer):
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.IsOnLayer(layer):
                yield p
    for t in board.Tracks():
        if t.GetClass() == "PCB_VIA" or t.GetLayer() == layer:
            yield t


def mask(layer, net, grow, own=False):
    """grow-inflated copper of other nets (own=False) or the net's own copper (own=True) on a layer"""
    img = Image.new("1", (NX, NY), 0)
    d = ImageDraw.Draw(img)
    for it in items_on(layer):
        if (it.GetNetname() == net) != own:
            continue
        for poly in poly_cells(it, layer, 0 if own else grow):
            if len(poly) > 2:
                d.polygon(poly, fill=1)
    m = np.array(img, dtype=bool)
    if not own:
        e = int(math.ceil((grow + 0.3) / RES))         # board edge keep-out
        m[:e, :] = m[-e:, :] = True; m[:, :e] = m[:, -e:] = True
    return m


def hole_mask():
    img = Image.new("1", (NX, NY), 0); d = ImageDraw.Draw(img)
    holes = [(t.GetPosition(), pcbnew.ToMM(t.GetDrill()) / 2) for t in board.Tracks() if t.GetClass() == "PCB_VIA"]
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetDrillSize().x > 0:
                holes.append((p.GetPosition(), pcbnew.ToMM(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2))
    for pos, r in holes:
        R = (r + VDR / 2 + 0.27) / RES
        cx, cy = cell(pos.x, pos.y)
        d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=1)
    return np.array(img, dtype=bool)


def add_track(path, layer, net, width=TW):
    ni = board.FindNet(net)
    # merge straight runs
    pts = [path[0]]
    for i in range(1, len(path) - 1):
        a, b, c = path[i - 1], path[i], path[i + 1]
        if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            pts.append(b)
    pts.append(path[-1])
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(OX + a[0] * RES), pcbnew.FromMM(OY + a[1] * RES)))
        t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(OX + b[0] * RES), pcbnew.FromMM(OY + b[1] * RES)))
        t.SetWidth(pcbnew.FromMM(width)); t.SetLayer(layer); t.SetNet(ni); board.Add(t)


def add_via(c, net):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(OX + c[0] * RES), pcbnew.FromMM(OY + c[1] * RES)))
    v.SetWidth(pcbnew.FromMM(VD)); v.SetDrill(pcbnew.FromMM(VDR)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(board.FindNet(net)); board.Add(v)


N8 = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]


def astar(starts, is_goal, free, heur, window, via_ok=None, via_cost=80):
    """starts: [(x,y,l)], free[l][y,x] walkable, is_goal(x,y,l); returns list of (x,y,l)"""
    x0, y0, x1, y1 = window
    openq = [(heur(s), 0.0, s) for s in starts]
    heapq.heapify(openq)
    came = {s: None for s in starts}; g = {s: 0.0 for s in starts}
    while openq:
        f, cost, s = heapq.heappop(openq)
        if cost > g.get(s, 1e18):
            continue
        x, y, l = s
        if is_goal(x, y, l) and came[s] is not None or (is_goal(x, y, l) and len(starts) == 1 and False):
            path = [s]
            while came[path[-1]] is not None:
                path.append(came[path[-1]])
            return path[::-1]
        nbrs = [(x + dx, y + dy, l, c) for dx, dy, c in N8]
        if via_ok is not None and via_ok[y, x]:
            nbrs.append((x, y, 1 - l, via_cost))
        for nx, ny, nl, c in nbrs:
            if not (x0 <= nx <= x1 and y0 <= ny <= y1) or not free[nl][ny, nx]:
                continue
            ns, nc = (nx, ny, nl), cost + c
            if nc < g.get(ns, 1e18):
                g[ns] = nc; came[ns] = s
                heapq.heappush(openq, (nc + heur(ns), nc, ns))
    return None


def drc_pairs():
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.WriteDRCReport(board, "/tmp/_fin.rpt", pcbnew.EDA_UNITS_MILLIMETRES, True)
    txt = open("/tmp/_fin.rpt").read()
    pairs = []
    for blk in txt.split("[unconnected_items]")[1:]:
        lines = [l for l in blk.split("\n")[1:4] if l.strip().startswith("@(")]
        items = []
        for l in lines:
            m = re.match(r"\s*@\(([-\d.]+) mm, ([-\d.]+) mm\): (.*)", l)
            if m:
                items.append((float(m.group(1)), float(m.group(2)), m.group(3)))
        if len(items) == 2:
            net = re.search(r"\[([^\]]+)\]", items[0][2]).group(1)
            pairs.append((net, items))
    return pairs, txt


def item_at(x, y, desc):
    """find the pad/track/via a DRC line refers to"""
    pos = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
    m = re.match(r"Pad (\S+) \[.*\] of (\S+)", desc)
    if m:
        fps = [f for f in board.GetFootprints() if f.GetReference() == m.group(2)]
        if not fps:
            return None
        pads = [p for p in fps[0].Pads() if p.GetNumber() == m.group(1)]
        return min(pads, key=lambda p: (p.GetPosition() - pos).EuclideanNorm()) if pads else None
    best = None
    for t in board.Tracks():
        if t.HitTest(pos, pcbnew.FromMM(0.01)):
            best = t
    return best


def own_cells(it, layer):
    img = Image.new("1", (NX, NY), 0); d = ImageDraw.Draw(img)
    for poly in poly_cells(it, layer, 0):
        if len(poly) > 2:
            d.polygon(poly, fill=1)
    return np.argwhere(np.array(img, dtype=bool))


fixed, failed, ripped = 0, [], set()
for round_ in range(10):
    pairs, txt = drc_pairs()
    todo = [(n, it) for n, it in pairs if "Zone" not in it[0][2] or "Zone" not in it[1][2]]
    if not todo:
        break
    seen = set()
    for net, its in todo:
        k0, k1 = (net,) + its[0][:2], (net,) + its[1][:2]
        if k0 in seen or k1 in seen:
            continue
        seen.add(k0); seen.add(k1)
        a = item_at(*its[0]) if "Zone" not in its[0][2] else None
        b = item_at(*its[1]) if "Zone" not in its[1][2] else None
        L = [pcbnew.F_Cu, pcbnew.B_Cu]
        grow = TW / 2 + CLR
        free = [~mask(l, net, grow) for l in L]
        if net in PLANES:
            # take a pad that is not on the plane yet and run it to a via spot
            src = a if a is not None and a.GetClass() == "PAD" else b
            if src is None:
                continue
            vfree = ~mask(pcbnew.F_Cu, net, VD / 2 + CLR) & ~mask(pcbnew.B_Cu, net, VD / 2 + CLR)
            vfree &= ~hole_mask()
            cells = own_cells(src, pcbnew.F_Cu)
            cx, cy = cell(src.GetPosition().x, src.GetPosition().y)
            starts = [(cx, cy, 0)]
            free[0][cy, cx] = True
            win = (int(cx) - 240, int(cy) - 240, int(cx) + 240, int(cy) + 240)
            pad_cells = {(int(xx), int(yy)) for yy, xx in cells}
            # also accept reaching same-net copper that already sits on the plane (vias, plated holes, exposed pads)
            img = Image.new("1", (NX, NY), 0); dr = ImageDraw.Draw(img)
            for t in board.Tracks():
                if t.GetClass() == "PCB_VIA" and t.GetNetname() == net:
                    for poly in poly_cells(t, pcbnew.F_Cu, 0): dr.polygon(poly, fill=1)
            for fp in board.GetFootprints():
                for pd in fp.Pads():
                    if pd.GetNetname() == net and pd.IsOnLayer(pcbnew.F_Cu) and pd is not src and (
                            pd.GetDrillSize().x > 0 or (fp.GetReference() == "U1" and pd.GetNumber() == "61")):
                        for poly in poly_cells(pd, pcbnew.F_Cu, 0): dr.polygon(poly, fill=1)
            onplane = np.array(img, dtype=bool)
            free0 = free[0] | onplane
            goal = lambda x, y, l: l == 0 and (x, y) not in pad_cells and (vfree[y, x] or onplane[y, x])
            path = astar(starts, goal, [free0, free0], lambda s: 0, win)
            rkey = (net, src.GetPosition().x, src.GetPosition().y)
            if not path and rkey not in ripped:
                # rip up other-net F.Cu segments next to the pad; the later rounds re-route them (with vias if needed)
                ripped.add(rkey)
                pp = src.GetPosition()
                for t in [t for t in board.Tracks()]:
                    if t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.F_Cu and t.GetNetname() != net \
                            and not t.GetNetname().startswith(KEEP):
                        sq = pcbnew.SEG(t.GetStart(), t.GetEnd())
                        if sq.Distance(pp) < pcbnew.FromMM(1.2):
                            board.Delete(t)
                free0 = ~mask(pcbnew.F_Cu, net, grow) | onplane
                free0[cy, cx] = True
                vfree = ~mask(pcbnew.F_Cu, net, VD / 2 + CLR) & ~mask(pcbnew.B_Cu, net, VD / 2 + CLR) & ~hole_mask()
                path = astar(starts, goal, [free0, free0], lambda s: 0, win)
            if path:
                add_track([(p[0], p[1]) for p in path], pcbnew.F_Cu, net)
                end = path[-1]
                if not onplane[end[1], end[0]]:
                    add_via(end[:2], net)
                fixed += 1
            else:
                failed.append(f"{net} @ {its[0][2][:40]}")
            continue
        if a is None or b is None:
            continue
        la = [i for i, l in enumerate(L) if a.IsOnLayer(l)]
        lb = [i for i, l in enumerate(L) if b.IsOnLayer(l)]
        ca = {li: own_cells(a, L[li]) for li in la}
        cb = {li: {(int(x), int(y)) for y, x in own_cells(b, L[li])} for li in lb}
        starts = []
        for li, cs in ca.items():
            for y, x in cs:
                if a.GetClass() != "PAD":
                    free[li][y, x] = True          # existing track/via copper is legal by construction
                if free[li][y, x]:
                    starts.append((int(x), int(y), li))
        if b.GetClass() != "PAD":
            for li in lb:
                for y, x in own_cells(b, L[li]):
                    free[li][y, x] = True
        if not starts:
            failed.append(f"{net}: no free start"); continue
        cb = {li: {c for c in cs if free[li][c[1], c[0]]} for li, cs in cb.items()}
        tx = np.mean([x for cs in cb.values() for x, _ in cs]); ty = np.mean([y for cs in cb.values() for _, y in cs])
        vok = ~mask(L[0], net, VD / 2 + CLR) & ~mask(L[1], net, VD / 2 + CLR) & ~hole_mask()
        sx, sy = starts[0][0], starts[0][1]
        win = (int(min(sx, tx)) - 240, int(min(sy, ty)) - 240, int(max(sx, tx)) + 240, int(max(sy, ty)) + 240)
        path = astar(starts, lambda x, y, l: l in cb and (x, y) in cb[l], free, lambda s: math.hypot(s[0] - tx, s[1] - ty), win, vok)
        if not path:
            failed.append(f"{net}: {its[0][2][:30]} -> {its[1][2][:30]}"); continue
        seg = [path[0]]
        for p in path[1:]:
            if p[2] != seg[-1][2]:
                add_track([(q[0], q[1]) for q in seg], L[seg[-1][2]], net)
                add_via(p[:2], net); seg = [p]
            else:
                seg.append(p)
        add_track([(q[0], q[1]) for q in seg], L[seg[-1][2]], net)
        fixed += 1

# drop dangling leftovers (rip-up stubs, vias that ended up unused)
for _ in range(10):
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.WriteDRCReport(board, "/tmp/_fin.rpt", pcbnew.EDA_UNITS_MILLIMETRES, True)
    t = open("/tmp/_fin.rpt").read()
    dang = re.findall(r"\[(?:track|via)_dangling\].*?\n.*?\n\s*@\(([-\d.]+) mm, ([-\d.]+) mm\): (Track|Via) \[([^\]]+)\]", t)
    if not dang:
        break
    for x, y, kind, net in dang:
        pos = pcbnew.VECTOR2I(pcbnew.FromMM(float(x)), pcbnew.FromMM(float(y)))
        for tr in [tr for tr in board.Tracks()]:
            if tr.GetNetname() == net and tr.HitTest(pos, pcbnew.FromMM(0.01)):
                board.Delete(tr); break
pairs, txt = drc_pairs()
board.Save(PCB)
viol = re.findall(r"^\[(\w+)\]", txt, re.M)
from collections import Counter
print("added", fixed, "connections; failed:", failed)
print("DRC now:", dict(Counter(viol)))
