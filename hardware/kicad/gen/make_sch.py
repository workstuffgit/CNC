"""Draw CNC_Board.kicad_sch from design.py, with real wires.

- Supply rails (GND, +3V3, +5V, +1V1) use KiCad power symbols on a short stub at each pin.
- Every other net is drawn as wires by a small grid router (1.27 mm grid): wires of different nets may only
  cross at right angles, never overlap, never end on each other or pass over another net's pin; T-joints get
  junction dots. A connection the router can't fit falls back to a pair of net labels (reported).
- Unused pins get no-connect flags.
check_netlist.py then proves KiCad's own netlist matches design.py.
Usage: python3 make_sch.py OUTDIR
"""
import copy, sys, uuid, os, heapq, collections
sys.path.insert(0, os.path.dirname(__file__))
import design
from kiutils.schematic import Schematic
from kiutils.symbol import SymbolLib
from kiutils.items.common import Position, Property, Effects, Font, Justify, Stroke, PageSettings, TitleBlock
from kiutils.items.schitems import (SchematicSymbol, SymbolProjectInstance, SymbolProjectPath, LocalLabel,
                                    NoConnect, Text, Connection, Junction, HierarchicalSheetInstance)

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
KLIB = "/usr/share/kicad/symbols"
RPMIN = os.environ.get("RPMIN", "RP2350_60QFN_minimal.kicad_sch")  # Raspberry Pi RP2350A Minimal (only to rebuild CNC_Board.kicad_sym)
PROJECT = "CNC_Board"
RAILS = {"GND", "+3V3", "+5V", "+1V1"}
U = lambda: str(uuid.uuid4())
GR = 1.27
DX, DY = [1, 0, -1, 0], [0, 1, 0, -1]          # 0 right, 1 down, 2 left, 3 up (screen)


def gi(v):
    return int(round(v / GR))


def gm(i):
    return round(i * GR, 4)


# ------------------------------------------------------------------ libraries (as before)
LM66100_SYM = """(kicad_symbol_lib (version 20220914) (generator kicad_symbol_editor)
  (symbol "LM66100" (in_bom yes) (on_board yes)
    (property "Reference" "D" (at 0 7.62 0) (effects (font (size 1.27 1.27))))
    (property "Value" "LM66100" (at 0 -7.62 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "Package_TO_SOT_SMD:SOT-363_SC-70-6" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "https://www.ti.com/lit/ds/symlink/lm66100.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "ki_description" "5.5 V 1.5 A ideal diode, SC-70-6 (DCK). Pinout: 1 VIN, 2 GND, 3 CE (active low), 4 N/C, 5 ST, 6 VOUT" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "LM66100_0_1"
      (rectangle (start -7.62 5.08) (end 7.62 -5.08) (stroke (width 0.254) (type default)) (fill (type background))))
    (symbol "LM66100_1_1"
      (pin power_in line (at -10.16 2.54 0) (length 2.54) (name "VIN" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
      (pin power_in line (at 0 -7.62 90) (length 2.54) (name "GND" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
      (pin input line (at -10.16 -2.54 0) (length 2.54) (name "~{CE}" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
      (pin passive line (at 2.54 -7.62 90) (length 2.54) (name "N/C" (effects (font (size 1.27 1.27)))) (number "4" (effects (font (size 1.27 1.27)))))
      (pin open_collector line (at 10.16 -2.54 180) (length 2.54) (name "~{ST}" (effects (font (size 1.27 1.27)))) (number "5" (effects (font (size 1.27 1.27)))))
      (pin passive line (at 10.16 2.54 180) (length 2.54) (name "VOUT" (effects (font (size 1.27 1.27)))) (number "6" (effects (font (size 1.27 1.27)))))))
)
"""


def build_project_lib():
    path = os.path.join(OUT, "CNC_Board.kicad_sym")
    if not os.path.exists(RPMIN) and os.path.exists(path):
        return SymbolLib.from_file(path)       # keep the existing project library
    with open("/tmp/lm.kicad_sym", "w") as f:
        f.write(LM66100_SYM)
    lib = SymbolLib.from_file("/tmp/lm.kicad_sym")
    ref = Schematic.from_file(RPMIN)
    rp = copy.deepcopy([s for s in ref.libSymbols if "RP2350" in s.libId][0])
    rp.libraryNickname = None
    rp.entryName = "RP2350A"
    for u in rp.units:
        u.entryName = "RP2350A"
    for p in rp.properties:
        if p.key == "Value":
            p.value = "RP2350A"
        if p.key == "Footprint":
            p.value = "CNC_Board:RP2350-QFN-60-1EP_7x7_P0.4mm_EP3.4x3.4mm_ThermalVias"
    lib.symbols.insert(0, rp)
    lib.version = "20220914"
    lib.to_file(path)
    return lib


LIBCACHE = {}


def lib_symbol(libid):
    nick, name = libid.split(":")
    if nick not in LIBCACHE:
        LIBCACHE[nick] = SymbolLib.from_file(os.path.join(OUT, "CNC_Board.kicad_sym") if nick == "CNC_Board"
                                             else f"{KLIB}/{nick}.kicad_sym")
    lib = LIBCACHE[nick]
    sym = copy.deepcopy([s for s in lib.symbols if s.entryName == name][0])
    if sym.extends:
        parent = copy.deepcopy([s for s in lib.symbols if s.entryName == sym.extends][0])
        parent.properties = sym.properties
        for u in parent.units:
            u.entryName = name
        parent.entryName = name
        parent.extends = None
        sym = parent
    sym.libraryNickname = nick
    sym.entryName = name
    for u in sym.units:
        u.libraryNickname = None
        u.entryName = name
    return sym


def unit_pins(sym, unit):
    out = {}
    for u in sym.units:
        if u.unitId in (0, unit) and u.styleId in (0, 1):
            for p in u.pins:
                out[p.number] = p
    return out


def n_units(sym):
    return max([u.unitId for u in sym.units] + [1])


def body_bbox(sym, unit):
    xs, ys = [], []
    for u in sym.units:
        if u.unitId in (0, unit) and u.styleId in (0, 1):
            for g in u.graphicItems:
                for attr in ("start", "end", "center"):
                    v = getattr(g, attr, None)
                    if v is not None:
                        xs.append(v.X); ys.append(v.Y)
                for pt in getattr(g, "points", []) or []:
                    xs.append(pt.X); ys.append(pt.Y)
    if not xs:
        xs, ys = [0], [0]
    return min(xs), max(xs), min(ys), max(ys)


def full_bbox(sym, unit):
    x0, x1, y0, y1 = body_bbox(sym, unit)
    for p in unit_pins(sym, unit).values():
        x0, x1 = min(x0, p.position.X), max(x1, p.position.X)
        y0, y1 = min(y0, p.position.Y), max(y1, p.position.Y)
    return x0, x1, y0, y1


def outward(angle):
    """lib pin angle (direction endpoint->body, lib y up) -> screen direction pointing away from the body"""
    return {0: 2, 180: 0, 90: 1, 270: 3}[int(angle) % 360]


# ------------------------------------------------------------------ placement
REGIONS = {  # group -> (x0, y0, x1, y1) mm on the A1 sheet (841 x 594)
    "Power": (25, 30, 330, 200), "MCU": (25, 215, 300, 545), "I2C, UART, spare": (440, 30, 625, 110),
    "Drivers": (440, 120, 625, 255), "Spindle": (645, 30, 815, 110), "Laser gate": (645, 120, 815, 305),
    "Encoders": (440, 270, 625, 540), "Switches": (645, 320, 815, 540), "Mounting": (25, 555, 300, 590),
}
FIXED_SCH = {"U1": (340.36, 330.2)}      # RP2350: all GPIOs on its right side face the peripheral blocks
COLUMN_GROUPS = {"Switches", "Encoders"}     # one column per channel (connector + its parts)
MARGIN = 7.62


def place(groups):
    placed = []
    for gname, items in groups.items():
        x0, y0, x1, y1 = REGIONS[gname]
        if gname in COLUMN_GROUPS:
            chans, cur = [], None
            for it in items:
                if it[0]["ref"].startswith(("J", "U")) and (cur is None or not cur or cur[-1][0]["ref"] != it[0]["ref"]):
                    cur = []; chans.append(cur)
                cur.append(it)
            cx, rowy, rowh = x0, y0 + 8, 0
            for ch in chans:
                chw = max(full_bbox(s_, u_)[1] - full_bbox(s_, u_)[0] for _, s_, u_ in ch) + 2 * MARGIN
                chh = sum(full_bbox(s_, u_)[3] - full_bbox(s_, u_)[2] + 2 * MARGIN for _, s_, u_ in ch)
                if cx + chw > x1 and cx > x0:
                    cx = x0; rowy += rowh; rowh = 0
                rowh = max(rowh, chh)
                cy = rowy; colw = 0
                for p, sym, unit in ch:
                    bx0, bx1, by0, by1 = full_bbox(sym, unit)
                    w, h = bx1 - bx0 + 2 * MARGIN, by1 - by0 + 2 * MARGIN
                    placed.append((gname, p, sym, unit, cx + MARGIN - bx0, cy + MARGIN + by1))
                    cy += h; colw = max(colw, w)
                cx += colw
            continue
        cx, cy, rowh = x0, y0 + 8, 0
        for p, sym, unit in items:
            if p["ref"] in FIXED_SCH:
                placed.append((gname, p, sym, unit) + FIXED_SCH[p["ref"]])
                continue
            bx0, bx1, by0, by1 = full_bbox(sym, unit)
            w, h = bx1 - bx0 + 2 * MARGIN, by1 - by0 + 2 * MARGIN
            if cx + w > x1 and cx > x0:
                cx = x0; cy += rowh; rowh = 0
            placed.append((gname, p, sym, unit, cx + MARGIN - bx0, cy + MARGIN + by1))
            cx += w; rowh = max(rowh, h)
    return placed


# ------------------------------------------------------------------ router
class Router:
    def __init__(self, w, h):
        self.W, self.H = w, h
        self.blocked = set()
        self.soft = collections.Counter()
        self.term = {}                       # cell -> net (pin endpoints)
        self.occ = collections.defaultdict(dict)   # cell -> {net: 'h'|'v'|'n'}
        self.edges = collections.defaultdict(set)  # net -> {(cellA, cellB)}

    def ok_cell(self, c, net, shape):
        """may `net` use cell c with shape 'h', 'v' or 'n' (node/bend/end)?"""
        if c in self.blocked:
            return False
        t = self.term.get(c)
        if t is not None and t != net:
            return False
        for other, kind in self.occ[c].items():
            if other == net:
                continue
            if kind == "n" or shape == "n" or kind == shape:
                return False
        return True

    def route(self, net, start, sdir, tree, limit=1500000):
        """A* from terminal `start` (leaving in direction sdir) to any cell of `tree` ({cell: required_arrival_dir or None})."""
        xs = [c[0] for c in tree]; ys = [c[1] for c in tree]
        bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)

        def hcost(c):
            return max(bx0 - c[0], 0, c[0] - bx1) + max(by0 - c[1], 0, c[1] - by1)
        first = (start[0] + DX[sdir], start[1] + DY[sdir])
        openq = [(hcost(first) + 1, 1, first, sdir)]
        came = {(first, sdir): (start, None)}
        best = {(first, sdir): 1}
        n = 0
        while openq:
            f, g, c, d = heapq.heappop(openq)
            if best.get((c, d), 1e9) < g:
                continue
            n += 1
            if n > limit:
                return None
            if c in tree:
                need = tree[c]
                if (need is None or need == d) and all(o == net for o in self.occ[c]):
                    path = [c]; st = (c, d)
                    while True:
                        prev, pd = came[st]
                        path.append(prev)
                        if pd is None:
                            break
                        st = (prev, pd)
                    return path[::-1]
                continue
            if not (0 < c[0] < self.W and 0 < c[1] < self.H):
                continue
            if self.term.get(c) not in (None,):      # someone's pin (own pins are in the tree)
                continue
            for d2 in (d, (d + 1) % 4, (d + 3) % 4):
                shape = ("h" if d % 2 == 0 else "v") if d2 == d else "n"
                if not self.ok_cell(c, net, shape):
                    continue
                c2 = (c[0] + DX[d2], c[1] + DY[d2])
                near = sum(1 for k in range(4) if any(o != net for o in dict.get(self.occ, (c[0] + DX[k], c[1] + DY[k]), ())))
                cost = g + 1 + (4 if d2 != d else 0) + self.soft[c] + (3 if self.occ[c] else 0) + 2 * near
                if cost < best.get((c2, d2), 1e9):
                    best[(c2, d2)] = cost
                    came[(c2, d2)] = (c, d)
                    heapq.heappush(openq, (cost + hcost(c2), cost, c2, d2))
        return None

    def commit(self, net, path):
        for i, c in enumerate(path):
            if i == 0 or i == len(path) - 1:
                self.occ[c][net] = "n"
            else:
                a, b = path[i - 1], path[i + 1]
                if a[1] == b[1]:
                    shape = "h"
                elif a[0] == b[0]:
                    shape = "v"
                else:
                    shape = "n"
                if self.occ[c].get(net) != "n":
                    self.occ[c][net] = shape
            if i:
                self.edges[net].add(tuple(sorted((path[i - 1], c))))


def main():
    os.makedirs(OUT, exist_ok=True)
    build_project_lib()
    sch = Schematic.create_new()
    sch.version = "20230121"; sch.generator = "eeschema"; sch.uuid = U()
    sch.paper = PageSettings(paperSize="A1")
    sch.titleBlock = TitleBlock(title="CNC controller board (bare RP2350A)", date="2026-12-08", revision="0.3",
                                company="workstuffgit/CNC",
                                comments={1: "Generated from gen/design.py (make_sch.py). RP2350 core per Raspberry Pi RP2350A Minimal design.",
                                          2: "I2C0 on GPIO24 (SDA) / GPIO25 (SCL) -> J20 Qwiic/STEMMA QT. Status LED on GPIO23.",
                                          3: "Spindle: low-side switch for an external SSR/relay module (no mains on this board). PCB: 4 layers."})
    root = sch.uuid
    font = lambda s=1.27: Effects(font=Font(height=s, width=s))

    # parts + ERC power flags (schematic only)
    parts = list(design.PARTS)
    for i, net in enumerate(["GND", "+5V", "+1V1", "VBUS", "VBUS_F", "EXT_5V", "VREG_AVDD"]):
        parts.append(dict(group="Power", ref=f"#FLG0{i + 1}", sym="power:PWR_FLAG", value="PWR_FLAG", fp="",
                          nets={"1": net}, mpn="", dnp=False, units=None, note=""))
    used, groups = {}, {}
    for p in parts:
        sym = used.setdefault(p["sym"], lib_symbol(p["sym"]))
        for unit in range(1, n_units(sym) + 1):
            if any(num in p["nets"] for num in unit_pins(sym, unit)):
                groups.setdefault(p["group"], []).append((p, sym, unit))
    for r in ("GND", "+3V3", "+5V", "+1V1"):
        used.setdefault("power:" + r, lib_symbol("power:" + r))
    for sym in used.values():
        sch.libSymbols.append(sym)

    R = Router(gi(841), gi(594))
    # title block corner
    for x in range(gi(640), gi(841)):
        for y in range(gi(545), gi(594)):
            R.blocked.add((x, y))
    terms = collections.defaultdict(list)       # net -> [(cell, outward_dir)]
    pwr_n = [0]

    def wire(a, b):
        sch.graphicalItems.append(Connection(type="wire", points=[Position(gm(a[0]), gm(a[1])), Position(gm(b[0]), gm(b[1]))], uuid=U()))

    def claim(cells, net):
        for q in cells:
            if R.term.get(q, net) != net:
                raise SystemExit(f"{net} power wiring runs over a pin of {R.term[q]} at {q}")
            R.blocked.add(q)

    def put_symbol(net, at, od):
        """power symbol whose pin is at `at`, body pointing in direction od"""
        lat = (od + 1) % 4
        for k in range(0, 4):
            for s_ in (-1, 0, 1):
                q = (at[0] + k * DX[od] + s_ * DX[lat], at[1] + k * DY[od] + s_ * DY[lat])
                if q != at:
                    R.blocked.add(q)
        rot = ({1: 0, 0: 90, 3: 180, 2: 270} if net == "GND" else {3: 0, 2: 90, 1: 180, 0: 270})[od]
        pwr_n[0] += 1
        ref = f"#PWR0{pwr_n[0]:03d}"
        X, Y = gm(at[0]), gm(at[1])
        inst = SchematicSymbol(libraryNickname="power", entryName=net, position=Position(X, Y, rot), unit=1,
                               inBom=False, onBoard=True, uuid=U())
        tx, ty = X + 3.81 * DX[od], Y + 3.81 * DY[od]
        inst.properties = [Property(key="Reference", value=ref, id=0, position=Position(X, Y, 0), effects=Effects(font=Font(height=1.27, width=1.27), hide=True)),
                           Property(key="Value", value=net, id=1, position=Position(round(tx, 2), round(ty, 2), 0), effects=font(1.0)),
                           Property(key="Footprint", value="", id=2, position=Position(X, Y, 0), effects=Effects(hide=True)),
                           Property(key="Datasheet", value="", id=3, position=Position(X, Y, 0), effects=Effects(hide=True))]
        inst.pins = {"1": U()}
        inst.instances = [SymbolProjectInstance(name=PROJECT, paths=[SymbolProjectPath(sheetInstancePath=f"/{root}", reference=ref, unit=1)])]
        sch.schematicSymbols.append(inst)
        R.term[at] = net

    def power_run(net, cells, od):
        """pins of one part, side by side on one rail: stubs + a bar + one symbol (one pin: stub + symbol)"""
        ends = []
        for c in cells:
            e = (c[0] + 2 * DX[od], c[1] + 2 * DY[od])
            claim([(c[0] + DX[od], c[1] + DY[od]), e], net)
            wire(c, e); ends.append(e)
        if len(ends) > 1:
            a, b = ends[0], ends[-1]
            claim([(a[0] + (b[0] - a[0]) * t // max(1, abs(b[0] - a[0]) + abs(b[1] - a[1])),
                    a[1] + (b[1] - a[1]) * t // max(1, abs(b[0] - a[0]) + abs(b[1] - a[1])))
                   for t in range(abs(b[0] - a[0]) + abs(b[1] - a[1]) + 1)], net)
            for e1, e2 in zip(ends, ends[1:]):       # split at every stub: KiCad only joins wire *ends*
                wire(e1, e2)
            for e in ends[1:-1]:
                sch.junctions.append(Junction(position=Position(gm(e[0]), gm(e[1])), uuid=U()))
        put_symbol(net, ends[0], od)

    placements = place(groups)
    pending_power = []
    for gname, p, sym, unit, px, py in placements:
        X, Y = round(round(px / 2.54) * 2.54, 4), round(round(py / 2.54) * 2.54, 4)
        is_flag = p["ref"].startswith("#")
        inst = SchematicSymbol(libraryNickname=sym.libraryNickname, entryName=sym.entryName, position=Position(X, Y, 0),
                               unit=unit, inBom=not (p["dnp"] or p["ref"].startswith("H") or is_flag), onBoard=not is_flag,
                               dnp=p["dnp"], uuid=U())
        bx0, bx1, by0, by1 = body_bbox(sym, unit)
        fx, fy = X + bx1 + 0.8, Y - by1 - 0.6
        props = [("Reference", p["ref"], fx, fy - 1.6, is_flag), ("Value", p["value"], fx, fy, False),
                 ("Footprint", p["fp"], X, Y, True), ("Datasheet", "", X, Y, True)]
        if p["mpn"]:
            props.append(("MPN", p["mpn"], X, Y, True))
        if p["note"]:
            props.append(("Note", p["note"], X, Y, True))
        for i, (k, v, ax, ay, hide) in enumerate(props):
            inst.properties.append(Property(key=k, value=v, id=i, position=Position(round(ax, 2), round(ay, 2), 0),
                                            effects=Effects(font=Font(height=1.27, width=1.27), justify=Justify(horizontally="left"), hide=hide)))
        pins = unit_pins(sym, unit)
        inst.pins = {n: U() for n in pins}
        inst.instances = [SymbolProjectInstance(name=PROJECT, paths=[SymbolProjectPath(sheetInstancePath=f"/{root}", reference=p["ref"], unit=unit)])]
        sch.schematicSymbols.append(inst)
        # obstacles: body (+1 cell), pin shanks, field text (soft)
        pins = unit_pins(sym, unit)
        infl = 1 if min([pn.length for pn in pins.values()] + [2.54]) >= 2.54 else 0   # zero-length pins sit on the body
        for x in range(gi(X + bx0) - infl, gi(X + bx1) + 1 + infl):
            for y in range(gi(Y - by1) - infl, gi(Y - by0) + 1 + infl):
                R.blocked.add((x, y))
        if not is_flag:
            for x in range(gi(fx), gi(fx + 1.0 * max(len(p["ref"]), len(p["value"]))) + 1):
                for y in range(gi(fy - 2.5), gi(fy + 0.6) + 1):
                    R.soft[(x, y)] += 2
        for num, pin in pins.items():
            c = (gi(X + pin.position.X), gi(Y - pin.position.Y))
            od = outward(pin.position.angle)
            ln = gi(pin.length) if pin.length else 2
            for k in range(1, ln + 1):
                R.blocked.add((c[0] - k * DX[od], c[1] - k * DY[od]))
            if pin.electricalType == "no_connect" and num not in p["nets"]:
                R.term[c] = "__nc__"
                continue
            net = p["nets"].get(num, "__missing__")
            if net == "__missing__":
                raise SystemExit(f"{p['ref']} pin {num} ({pin.name}) has no net in design.py")
            if net is None:
                sch.noConnects.append(NoConnect(position=Position(gm(c[0]), gm(c[1])), uuid=U()))
                R.term[c] = "__nc__"
                continue
            if c in R.term and R.term[c] != net:
                raise SystemExit(f"two pins share a point: {p['ref']}.{num}")
            R.term[c] = net
            if net in RAILS:
                pending_power.append((p["ref"], unit, net, od, c))
            else:
                terms[net].append((c, od))
    for c in list(R.term):
        R.blocked.discard(c)
    runs = collections.defaultdict(list)
    for ref, unit, net, od, c in pending_power:
        runs[(ref, unit, net, od)].append(c)
    for (ref, unit, net, od), cells in runs.items():
        axis = 0 if od in (1, 3) else 1            # pins side by side along x (top/bottom) or y (left/right)
        cells.sort(key=lambda c: (c[1 - axis], c[axis]))
        group = [cells[0]]
        for c in cells[1:]:
            prev = group[-1]
            if c[1 - axis] == prev[1 - axis] and c[axis] - prev[axis] == 2:
                group.append(c)
            else:
                power_run(net, group, od); group = [c]
        power_run(net, group, od)

    # route: short nets first, then grow each net's tree terminal by terminal
    fallback = []
    order = sorted(terms, key=lambda n: (max(t[0][0] for t in terms[n]) - min(t[0][0] for t in terms[n])
                                         + max(t[0][1] for t in terms[n]) - min(t[0][1] for t in terms[n])))
    for net in order:
        ts = terms[net]
        tree = {ts[0][0]: (ts[0][1] + 2) % 4}
        left = ts[1:]
        while left:
            left.sort(key=lambda t: min(abs(t[0][0] - c[0]) + abs(t[0][1] - c[1]) for c in tree))
            (c, od) = left.pop(0)
            path = R.route(net, c, od, tree)
            if path is None and os.environ.get("DEBUG_ROUTE"):
                R.last_n = 0
                p2 = R.route(net, c, od, tree, limit=3000000)
                first = (c[0] + DX[od], c[1] + DY[od])
                print("FAIL", net, "at", c, "dir", od, "| big-limit result:", "found" if p2 else "none",
                      "| first cell blocked:", first in R.blocked, "term:", R.term.get(first), "occ:", dict(R.occ.get(first, {})))
                path = p2
            if path is None:
                fallback.append((net, c, od, ts[0]))
                continue
            R.commit(net, path)
            for q in path[1:-1]:
                tree[q] = None
            tree[path[0]] = (od + 2) % 4
            end = path[-1]
            if tree.get(end) is None:
                tree[end] = None

    # wires: merge each net's unit edges into straight runs, split where the net branches
    for net, edges in R.edges.items():
        deg = collections.Counter()
        for a, b in edges:
            deg[a] += 1; deg[b] += 1
        for horiz in (True, False):
            lines = collections.defaultdict(list)
            for a, b in edges:
                if (a[1] == b[1]) == horiz:
                    key = a[1] if horiz else a[0]
                    lines[key].append(min(a[0], b[0]) if horiz else min(a[1], b[1]))
            for key, starts in lines.items():
                starts.sort()
                run = [starts[0], starts[0] + 1]

                def emit(r):
                    p1 = (r[0], key) if horiz else (key, r[0])
                    p2 = (r[1], key) if horiz else (key, r[1])
                    sch.graphicalItems.append(Connection(type="wire", points=[Position(gm(p1[0]), gm(p1[1])), Position(gm(p2[0]), gm(p2[1]))], uuid=U()))
                for s in starts[1:]:
                    cell = (s, key) if horiz else (key, s)
                    if s == run[1] and deg[cell] < 3:
                        run[1] = s + 1
                    else:
                        emit(run); run = [s, s + 1]
                emit(run)
        for cell, d in deg.items():
            if d >= 3 or (d >= 2 and R.term.get(cell) == net):
                sch.junctions.append(Junction(position=Position(gm(cell[0]), gm(cell[1])), uuid=U()))

    # one name label per wired net, on its longest horizontal (else vertical) run
    for net, edges in R.edges.items():
        if net.startswith("#"):
            continue
        best = None
        for horiz in (True, False):
            lines = collections.defaultdict(set)
            for a, b in edges:
                if (a[1] == b[1]) == horiz:
                    lines[a[1] if horiz else a[0]].add(min(a[0], b[0]) if horiz else min(a[1], b[1]))
            for key, st in lines.items():
                st = sorted(st); i = 0
                while i < len(st):
                    j = i
                    while j + 1 < len(st) and st[j + 1] == st[j] + 1:
                        j += 1
                    ln = st[j] - st[i] + 1
                    if best is None or (horiz and not best[0]) or (horiz == best[0] and ln > best[1]):
                        if horiz or best is None or not best[0]:
                            best = (horiz, ln, key, st[i])
                    i = j + 1
            if best and best[0]:
                break
        if best:
            horiz, ln, key, s0 = best
            cands = [((s0 + k, key) if horiz else (key, s0 + ln - k)) for k in range(1, ln)]
            free = [c for c in cands if set(dict.get(R.occ, c, {})) == {net} and c not in R.term]
            if not free:
                continue
            cell = free[0]
            sch.labels.append(LocalLabel(text=net, position=Position(gm(cell[0]), gm(cell[1]), 0 if horiz else 90),
                                         effects=Effects(font=Font(height=1.0, width=1.0), justify=Justify(horizontally="left")), uuid=U()))

    # fallback labels (both ends carry the net name)
    for net, c, od, (c0, od0) in fallback:
        for cell, o in ((c, od), (c0, od0)):
            ang = {0: 0, 1: 270, 2: 180, 3: 90}[o]
            just = "left" if ang in (0, 90) else "right"
            sch.labels.append(LocalLabel(text=net, position=Position(gm(cell[0]), gm(cell[1]), ang),
                                         effects=Effects(font=Font(height=1.27, width=1.27), justify=Justify(horizontally=just)), uuid=U()))

    for gname, (x0, y0, x1, y1) in REGIONS.items():
        sch.texts.append(Text(text=gname, position=Position(x0, y0 + 2, 0),
                              effects=Effects(font=Font(height=3.0, width=3.0, bold=True), justify=Justify(horizontally="left")), uuid=U()))
    sch.sheetInstances = [HierarchicalSheetInstance(instancePath="/", page="1")]
    sch.to_file(os.path.join(OUT, f"{PROJECT}.kicad_sch"))
    nconn = sum(len(t) - 1 for t in terms.values())
    print(f"symbols {len(sch.schematicSymbols)} ({pwr_n[0]} power symbols), wires {len(sch.graphicalItems)}, "
          f"junctions {len(sch.junctions)}; routed {nconn - len(fallback)}/{nconn} connections, label fallbacks {len(fallback)}"
          + (": " + ", ".join(sorted({f[0] for f in fallback})) if fallback else ""))


if __name__ == "__main__":
    main()
