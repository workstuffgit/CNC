"""Route CNC_Board.kicad_pcb with Freerouting, then refill the GND pours.

  export:  route.py export KICAD_DIR   -> writes route/CNC_Board.dsn (zones removed while routing)
  import:  route.py import KICAD_DIR   -> reads route/CNC_Board.ses, re-adds the pours (GND outer + In1, +3V3 on In2), fills them
"""
import os, sys
import pcbnew

mode, KDIR = sys.argv[1], sys.argv[2]
PCB = os.path.join(KDIR, "CNC_Board.kicad_pcb")
RD = os.path.join(KDIR, "..", "route")
os.makedirs(RD, exist_ok=True)
DSN, SES = os.path.join(RD, "CNC_Board.dsn"), os.path.join(RD, "CNC_Board.ses")

board = pcbnew.LoadBoard(PCB)
if mode == "export":
    ok = pcbnew.ExportSpecctraDSN(board, DSN)
    print("DSN", ok, DSN)
else:
    for t in list(board.GetTracks()):
        board.Remove(t)
    ok = pcbnew.ImportSpecctraSES(board, SES)
    print("SES imported", ok, "tracks+vias:", len(board.GetTracks()))
    for z in list(board.Zones()):
        board.Remove(z)
    OX, OY, W, H = 100.0, 100.0, 110.0, 80.0
    for layer, netname in [(pcbnew.F_Cu, "GND"), (pcbnew.In1_Cu, "GND"), (pcbnew.In2_Cu, "+3V3"), (pcbnew.B_Cu, "GND")]:
        z = pcbnew.ZONE(board)
        z.SetLayer(layer); z.SetNetCode(board.FindNet(netname).GetNetCode())
        ol = z.Outline(); ol.NewOutline()
        for x, y in [(0.5, 0.5), (W - 0.5, 0.5), (W - 0.5, H - 0.5), (0.5, H - 0.5)]:
            ol.Append(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))
        z.SetLocalClearance(pcbnew.FromMM(0.25)); z.SetMinThickness(pcbnew.FromMM(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(pcbnew.FromMM(0.3)); z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
        board.Add(z)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(PCB)
    print("zones filled, saved")
