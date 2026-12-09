"""Import a Freerouting .ses (Specctra session) into CNC_Board.kicad_pcb, then refill the pours.

KiCad 7's pcbnew.ImportSpecctraSES only works inside the GUI, so this reads the session itself.
Usage: /usr/bin/python3.12 import_ses.py KICAD_DIR SES_FILE
"""
import os, re, sys
import pcbnew

KDIR, SES = sys.argv[1], sys.argv[2]
PCB = os.path.join(KDIR, "CNC_Board.kicad_pcb")


def parse(text):
    tokens = re.findall(r'\(|\)|"[^"]*"|[^\s()]+', text)
    stack, cur = [], []
    for t in tokens:
        if t == "(":
            stack.append(cur); cur = []
        elif t == ")":
            done = cur; cur = stack.pop(); cur.append(done)
        else:
            cur.append(t.strip('"'))
    return cur[0]


def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


tree = parse(open(SES).read())
routes = find(tree, "routes")[0]
res = find(routes, "resolution")[0]
scale = {"um": 1000, "mm": 1_000_000, "mil": 25400}[res[1]] / float(res[2])     # session unit -> nm
board = pcbnew.LoadBoard(PCB)
layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu}

for t in list(board.Tracks()):
    board.Remove(t)

pt = lambda x, y: pcbnew.VECTOR2I(int(round(float(x) * scale)), int(round(-float(y) * scale)))
ntr = nvia = 0
for net in find(find(routes, "network_out")[0], "net"):
    name = net[1]
    ni = board.FindNet(name)
    if ni is None:
        raise SystemExit(f"net {name} not on the board")
    for w in find(net, "wire"):
        path = find(w, "path")[0]
        layer, width, coords = layers[path[1]], int(round(float(path[2]) * scale)), path[3:]
        pts = [pt(coords[i], coords[i + 1]) for i in range(0, len(coords) - 1, 2)]
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(a); t.SetEnd(b); t.SetWidth(width); t.SetLayer(layer); t.SetNet(ni)
            board.Add(t); ntr += 1
    for v in find(net, "via"):
        m = re.search(r"_(\d+):(\d+)_um", v[1])
        dia, drill = (int(m.group(1)) * 1000, int(m.group(2)) * 1000) if m else (600000, 300000)
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(pt(v[2], v[3])); via.SetWidth(dia); via.SetDrill(drill)
        via.SetViaType(pcbnew.VIATYPE_THROUGH); via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); via.SetNet(ni)
        board.Add(via); nvia += 1

pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.Save(PCB)
print(f"imported {ntr} track segments, {nvia} vias; pours refilled")
