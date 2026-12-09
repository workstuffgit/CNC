"""Build CNC_Board.kicad_pcb from design.py: footprints, nets, placement, outline, GND pours.

Connectors and ICs have fixed spots (board edges facing the RP2350 pins they use); small parts are placed
next to what they connect to.  Routing is done afterwards with Freerouting (route.sh).
Usage: python3 make_pcb.py KICAD_DIR
"""
import os, re, sys, math
sys.path.insert(0, os.path.dirname(__file__))
import design
import pcbnew

KDIR = sys.argv[1]
PCB = os.path.join(KDIR, "CNC_Board.kicad_pcb")
SCH = os.path.join(KDIR, "CNC_Board.kicad_sch")
FPLIB = "/usr/share/kicad/footprints"
W, H = 110.0, 80.0           # board size, mm
OX, OY = 100.0, 100.0        # board origin on the KiCad page
POWER = {"GND", "+3V3", "+5V", "+1V1"}
ZONES = [(pcbnew.In1_Cu, "GND"), (pcbnew.In2_Cu, "+3V3")]   # outer pours dropped: they only made islands


def mm(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))


# fixed placements: ref -> (x, y, rotation_deg)
FIXED = {
    "U1": (50, 38, 0),
    "U3": (41, 27, 0), "Y1": (45.6, 46.2, 0), "L1": (55.6, 32.0, 0),
    "SW1": (33, 27, 0), "SW2": (57, 52, 0),
    "J1": (40, 4.2, 180), "J2": (11, 5.5, 0), "J3": (61, 3.6, 180),
    "U7": (40, 11.5, 0), "F1": (29, 10.5, 0), "D4": (21, 13.5, 0), "D5": (14, 13.5, 0), "U2": (21, 20.5, 0),
    "J9": (3.5, 11.5, 0),
    "J4": (4.2, 50, 90), "U4": (15, 40, 180),
    "J5": (4.5, 69, 90), "Q1": (12, 61, 0), "D1": (17, 66, 90), "U8": (30, 63, 0),
    "J6": (10.5, 75.5, 0), "J7": (24, 75.5, 0), "J8": (37.5, 75.5, 0),
    "J10": (51.5, 75.5, 0), "J11": (60.3, 75.5, 0), "J12": (69.1, 75.5, 0), "J13": (77.9, 75.5, 0), "J14": (86.7, 75.5, 0),
    "J15": (95.5, 75.5, 0), "J16": (105.4, 62, 90), "J18": (105.4, 50, 90),
    "J19": (105.4, 37.5, 90), "U5": (90, 49, 0), "U6": (90, 38, 0),
    "J17": (106.5, 20.5, 0), "J20": (105.6, 12, 90),
    "H1": (4, 4, 0), "H2": (106, 4, 0), "H3": (4, 76, 0), "H4": (106, 76, 0),
}
# decoupling targets: (ref order from design.py notes) -> U1 pin to sit next to
IOVDD_PINS = ["1", "11", "20", "30", "38", "45"]
DVDD_PINS = ["50", "39", "6", "23"]
NOTE_PIN = {"QSPI_IOVDD / USB_OTP_VDD": "54", "ADC_AVDD": "44", "VREG_VIN": "49", "+3V3 bulk at the MCU": "38",
            "VREG_AVDD": "46", "flash": None}


def sym_uuids():
    """ref -> symbol uuid (first unit), so the PCB links to the schematic."""
    txt = open(SCH).read()
    out = {}
    for m in re.finditer(r'\(symbol \(lib_id "[^"]+"\).*?\(uuid ([0-9a-f-]+)\).*?\(reference "([^"]+)"\) \(unit (\d+)\)', txt, re.S):
        uid, ref, unit = m.groups()
        if ref not in out or unit == "1":
            out[ref] = uid
    return out


def load_fp(fpid):
    lib, name = fpid.split(":")
    path = os.path.join(KDIR, "CNC_Board.pretty") if lib == "CNC_Board" else f"{FPLIB}/{lib}.pretty"
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise SystemExit(f"footprint not found: {fpid}")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def courtyard(fp, margin=0.25):
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            b = g.GetBoundingBox()
            xs += [b.GetX(), b.GetX() + b.GetWidth()]
            ys += [b.GetY(), b.GetY() + b.GetHeight()]
    if not xs:
        b = fp.GetBoundingBox(False, False)
        xs, ys = [b.GetX(), b.GetX() + b.GetWidth()], [b.GetY(), b.GetY() + b.GetHeight()]
    return (pcbnew.ToMM(min(xs)) - OX - margin, pcbnew.ToMM(min(ys)) - OY - margin,
            pcbnew.ToMM(max(xs)) - OX + margin, pcbnew.ToMM(max(ys)) - OY + margin)


def overlaps(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def main():
    board = pcbnew.LoadBoard(PCB) if os.path.exists(PCB) else pcbnew.NewBoard(PCB)
    for fp in list(board.GetFootprints()):
        board.Remove(fp)
    for z in list(board.Zones()):
        board.Remove(z)
    for d in list(board.GetDrawings()):
        board.Remove(d)
    for t in list(board.GetTracks()):
        board.Remove(t)
    board.SetCopperLayerCount(4)       # F.Cu signal / In1.Cu GND plane / In2.Cu +3V3 plane / B.Cu signal
    board.SetLayerName(pcbnew.In1_Cu, "In1.Cu")
    board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
    board.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)

    nets = {}
    for p in design.PARTS:
        for n in p["nets"].values():
            if n and n not in nets:
                ni = pcbnew.NETINFO_ITEM(board, n)
                board.Add(ni)
                nets[n] = ni
    uu = sym_uuids()

    fps, rects = {}, []
    order = [p for p in design.PARTS if p["ref"] in FIXED] + [p for p in design.PARTS if p["ref"] not in FIXED]
    for p in order:
        fp = load_fp(p["fp"])
        fp.SetReference(p["ref"])
        fp.SetValue(p["value"])
        if p["ref"] in uu:
            fp.SetPath(pcbnew.KIID_PATH(f"/{uu[p['ref']]}"))
        for pad in fp.Pads():
            n = p["nets"].get(pad.GetNumber())
            if n:
                pad.SetNet(nets[n])
                if p["ref"] == "J1" and n == "GND":
                    pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)   # tightly packed USB-C GND pins: solid
            if p["ref"] == "J1" and pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                pad.SetLocalClearance(pcbnew.FromMM(0.18))               # keep pours off the locating-peg holes (own pads sit at 0.19)
        if p["dnp"]:
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        board.Add(fp)
        fps[p["ref"]] = fp
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.8), pcbnew.FromMM(0.8)))
        fp.Reference().SetTextThickness(pcbnew.FromMM(0.12))
        if p["ref"] in FIXED:
            x, y, r = FIXED[p["ref"]]
            fp.SetOrientationDegrees(r)
            fp.SetPosition(mm(x, y))
            rects.append(courtyard(fp))

    u1 = fps["U1"]
    padpos = {pd.GetNumber(): (pcbnew.ToMM(pd.GetPosition().x) - OX, pcbnew.ToMM(pd.GetPosition().y) - OY)
              for pd in u1.Pads()}
    ucx, ucy = FIXED["U1"][:2]

    def push_out(pin, dist):
        x, y = padpos[pin]
        dx, dy = x - ucx, y - ucy
        if abs(dx) > abs(dy):
            return (x + math.copysign(dist, dx), y)
        return (x, y + math.copysign(dist, dy))

    io_i = dv_i = 0
    targets = {}
    for p in design.PARTS:
        if p["ref"] in FIXED:
            continue
        pin = None
        if p["note"] == "IOVDD":
            pin = IOVDD_PINS[io_i]; io_i += 1
        elif p["note"] == "DVDD":
            pin = DVDD_PINS[dv_i]; dv_i += 1
        elif p["note"] in NOTE_PIN and NOTE_PIN[p["note"]]:
            pin = NOTE_PIN[p["note"]]
        elif p["nets"].get("2") == "VREG_AVDD" or p["nets"].get("1") == "VREG_AVDD":
            pin = "46"
        if pin:
            targets[p["ref"]] = push_out(pin, 2.0)
            continue
        # otherwise: centroid of the pads it shares a signal net with
        sig = {n for n in p["nets"].values() if n and n not in POWER}
        pts = []
        for q in design.PARTS:
            if q["ref"] == p["ref"] or q["ref"] not in fps or q["ref"] not in FIXED:
                continue
            for pd in fps[q["ref"]].Pads():
                if pd.GetNetname() in sig:
                    pts.append((pcbnew.ToMM(pd.GetPosition().x) - OX, pcbnew.ToMM(pd.GetPosition().y) - OY))
        if not pts:   # power-only parts: next to the part named in the note, else near the LDO
            near = {"U4": "U4", "U5": "U5", "U6": "U6", "U8": "U8", "flash": "U3", "LDO in": "U2", "LDO out": "U2",
                    "LDO out bulk": "U2", "+5V bulk": "D4"}.get(p["note"], "U2")
            pts = [FIXED[near][:2]]
        targets[p["ref"]] = (sum(a for a, _ in pts) / len(pts), sum(b for _, b in pts) / len(pts))

    # greedy: spiral out from the target until the courtyard is free (stay 1.5 mm inside the edge)
    for p in design.PARTS:
        ref = p["ref"]
        if ref in FIXED:
            continue
        fp = fps[ref]
        tx, ty = targets[ref]
        done = False
        for ring in range(0, 120):
            step = 0.5
            cand = [(0, 0)] if ring == 0 else \
                [(dx * step, dy * step) for dx in range(-ring, ring + 1) for dy in range(-ring, ring + 1)
                 if max(abs(dx), abs(dy)) == ring]
            cand.sort(key=lambda d: d[0] ** 2 + d[1] ** 2)
            for dx, dy in cand:
                for rot in (90, 0):
                    x, y = round(tx + dx, 2), round(ty + dy, 2)
                    fp.SetOrientationDegrees(rot)
                    fp.SetPosition(mm(x, y))
                    r = courtyard(fp)
                    if r[0] < 1.5 or r[1] < 1.5 or r[2] > W - 1.5 or r[3] > H - 1.5:
                        continue
                    if any(overlaps(r, o) for o in rects):
                        continue
                    rects.append(r); done = True
                    break
                if done:
                    break
            if done:
                break
        if not done:
            raise SystemExit(f"no room for {ref}")

    # outline with 2 mm corner radius
    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(mm(*a)); s.SetEnd(mm(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.1)); board.Add(s)

    def arc(c, start, mid, end):
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(mm(*start), mm(*mid), mm(*end)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.1)); board.Add(s)
    r = 2.0
    k = r * (1 - math.sqrt(0.5))
    seg((r, 0), (W - r, 0)); seg((W, r), (W, H - r)); seg((W - r, H), (r, H)); seg((0, H - r), (0, r))
    arc(None, (W - r, 0), (W - k, k), (W, r)); arc(None, (W, H - r), (W - k, H - k), (W - r, H))
    arc(None, (r, H), (k, H - k), (0, H - r)); arc(None, (0, r), (k, k), (r, 0))

    # silkscreen: title + connector labels
    def silk(text, x, y, size=1.0, rot=0, layer=pcbnew.F_SilkS):
        t = pcbnew.PCB_TEXT(board); t.SetText(text); t.SetPosition(mm(x, y)); t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size))); t.SetTextThickness(pcbnew.FromMM(size * 0.15))
        t.SetTextAngleDegrees(rot); board.Add(t)
    silk("CNC controller  RP2350A  v0.3  4-layer", 62, 63, 1.4)
    silk("workstuffgit/CNC 2026-12", 62, 65.5, 1.0)
    labels = {"J1": ("USB", 0, 9), "J2": ("5V IN +/-", 0, 9), "J3": ("SWD", 0, 6.5), "J9": ("UART", 0.5, 8.5),
              "J4": ("DRIVERS", 4, -12), "J5": ("SSR", 4.5, -2), "J6": ("ENC X", 3.75, -4), "J7": ("ENC Y", 3.75, -4),
              "J8": ("ENC Z", 3.75, -4), "J10": ("X-", 1.25, -4), "J11": ("X+", 1.25, -4), "J12": ("Y-", 1.25, -4),
              "J13": ("Y+", 1.25, -4), "J14": ("Z-", 1.25, -4), "J15": ("Z+", 1.25, -4), "J16": ("ESTOP", -5.5, -1.25),
              "J18": ("ENCL", -5, -1.25), "J19": ("LASER", -5.5, -2.5), "J17": ("SPARE", -3.5, 2.5), "J20": ("I2C", -5.5, 0)}
    for ref, (t, dx, dy) in labels.items():
        x, y, _ = FIXED[ref]
        silk(t, x + dx, y + dy, 0.9)

    # pours: GND on the outer layers and on In1, +3V3 on In2
    for layer, net in ZONES:
        z = pcbnew.ZONE(board)
        z.SetLayer(layer); z.SetNetCode(nets[net].GetNetCode())
        ol = z.Outline(); ol.NewOutline()
        for x, y in [(0.5, 0.5), (W - 0.5, 0.5), (W - 0.5, H - 0.5), (0.5, H - 0.5)]:
            ol.Append(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))
        z.SetLocalClearance(pcbnew.FromMM(0.25)); z.SetMinThickness(pcbnew.FromMM(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(pcbnew.FromMM(0.3)); z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
        z.SetAssignedPriority(1 if layer in (pcbnew.In1_Cu, pcbnew.In2_Cu) else 0)
        z.SetIsFilled(False)
        board.Add(z)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(PCB)
    print("placed", len(fps), "footprints;", len(nets), "nets")


if __name__ == "__main__":
    main()
