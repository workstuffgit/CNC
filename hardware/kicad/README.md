# CNC controller board: KiCad project (v0.1, 2026-12-08)

Bare **RP2350A** (QFN-60) controller for the multi-head XYZ table. 110 × 80 mm, **4 layers**, 4 × M3.
Made with KiCad 7.0.11; KiCad 8 and 9 open it and upgrade the files when you save.

| File | What |
|---|---|
| `CNC_Board.kicad_pro` | Project, design rules, net classes (Default 0.2 mm, Power 0.4 mm, 0.15 mm clearance, 0.6/0.3 mm vias) |
| `CNC_Board.kicad_sch` | Full schematic (one A1 sheet, 9 blocks). Signals are drawn as wires (each net also carries a name label); GND, +3V3, +5V and +1V1 use power symbols. ESTOP, ENCLOSURE and DIR_Z_5V are partly joined by matching labels where a wire didn't fit |
| `CNC_Board.kicad_pcb` | Placed and **routed except 3 connections** (see *Routing status*), with the outline, mounting holes, silkscreen and the inner planes |
| `CNC_Board.kicad_sym` / `CNC_Board.pretty/` | Project libraries: RP2350A symbol + QFN-60 footprint and the 2016 inductor (from Raspberry Pi's RP2350A Minimal design), LM66100 symbol |
| `CNC_Board_schematic.pdf` | Schematic PDF |
| `board_top_placement.png` | Top-side placement |
| `board_routed.png` | Routed board (red F.Cu, blue B.Cu) |
| `BOM.csv` | Bill of materials from the design (57 lines, 127 parts) |
| `gen/` | Python that generates all of the above from `gen/design.py` (see below) |

## Layer stack (4 layers, 1.6 mm)
| Layer | Use |
|---|---|
| F.Cu | Parts and signals |
| In1.Cu | Solid **GND** plane (set as a plane layer, so routing stays off it) |
| In2.Cu | Solid **+3V3** plane |
| B.Cu | Signals |

+5V stays as 0.4 mm traces (its loads are spread out). Signals on F.Cu sit right over the GND plane, which suits USB
and the crystal. Every GND / +3V3 pad reaches its plane through a via. There are no outer-layer pours: after
routing they only broke into islands. You can add a GND pour on F.Cu/B.Cu later; check it with DRC.

## What's on it
- **RP2350A core**: copied pin for pin from Raspberry Pi's *RP2350A Minimal* reference (RP-006440-DD-2):
  12 MHz crystal (ABM8-272-T3, 15 pF, 1 kΩ on XOUT), on-chip core regulator with 3.3 µH, 4 MB W25Q32JV
  flash, BOOTSEL and RESET buttons, SWD on a 3-pin JST-SH (Raspberry Pi Debug Probe pinout).
- **Power**: USB-C (5.1 k CC, 0.5 A PTC, USBLC6 ESD, 27 Ω), or 5 V on J2. Two LM66100 ideal diodes OR the
  two supplies into +5V. AP2112K-3.3 makes +3V3 (600 mA).
- **Drivers (5 V logic)**: 74HCT245 on +5V drives STEP/DIR/EN at 5 V on J4 (10-pin JST-XH). STEP pull-downs keep the
  drivers quiet in reset (RP2350-E9).
- **Encoders (5 V logic)**: J6–J8 (+5V, GND, A, B), 4.7 k pull-ups to +5V, 100 Ω series, then a 74LVC14A
  (3.3 V, 5 V-tolerant Schmitt inputs) into GPIO10–15, so the RP2350 never sees 5 V.
- **Switches**: 6 limits + E-stop + enclosure, NC to GND, 10 k pull-up + 1 k / 100 nF filter.
- **Laser gate**: 74HCT14 + 74HCT11: the laser enable and PWM only pass when E-stop and enclosure are OK.
- **Spindle**: AO3400 low-side switch to J5 (+5V, SW−) for an external SSR or relay module, with a
  flyback diode. **No mains on this board.**
- **I2C**: **J20 Qwiic / STEMMA QT** (GND, 3V3, SDA, SCL) on **GPIO24 = I2C0 SDA, GPIO25 = I2C0 SCL**,
  4.7 k pull-ups. The status LED moved to GPIO23 to free these pins.
- Debug UART J9 (GPIO0/1), spare J17 (GPIO29 / ADC3, 3V3, GND).

## Routing status
Routed on F.Cu and B.Cu: about 1,200 track segments and 190 vias. DRC shows **no clearance or hole errors** and
**3 open connections**, which need rip-up around them and are quickest with KiCad's interactive router
(press **X**; it shoves other tracks aside):

| Net | From → to | Why it's left |
|---|---|---|
| USB_CONN_DP | J1 A6 ↔ J1 B6, and on to U7 pin 1 | The two D+ pads sit either side of D− and the VBUS trace runs right under the pad row. Drop a via just above each D+ pad (inside the connector body) and join them on B.Cu, or move the VBUS trace down. |
| +3V3 | U1 pin 20 (IOVDD) → C3 pin 1 | Pin 20 is boxed in by the XIN and +1V1 tracks. A short F.Cu track straight down to C3 after nudging XIN. |
| ENC_Z_A | U1 pin 18 → U8 pin 10 | Long run, ripped up to make room for decoupling vias. |

After fixing them: press **B** to refill the planes, run **Inspect → Design Rules Checker**, then
*File → Fabrication Outputs → Gerbers* + *Drill files* for the board maker.
Before you order, check the parts marked "proposed" in `../../NOTES.md`.

How it was routed (`gen/`):
1. `route.py export` + `strip_outer_planes.py` → Specctra DSN, routed with Freerouting 1.9 (signals on F.Cu/B.Cu).
2. `import_ses.py` puts the Freerouting session back on the board (KiCad 7's own importer needs the GUI).
3. `fanout.py` adds a via next to each GND / +3V3 pad.
4. `finish_route.py` joins what's left: plane pads that were boxed in get their neighbours ripped up and re-routed,
   and leftover gaps get routed on a 0.025 mm grid. It never rips up the USB, crystal, QSPI, regulator or +1V1 nets.

## Regenerate
```
cd gen
python3 make_pro.py ..            # rules + library tables
python3 make_sch.py ..            # schematic with wires (needs: pip install kiutils; ~1 min)
/usr/bin/python3.12 make_pcb.py ..   # placement, 4 layers + planes (KiCad's pcbnew module; overwrites the PCB and its routing)
python3 make_bom_csv.py ../BOM.csv
```
`check_netlist.py` checks KiCad's netlist export against `design.py`.
