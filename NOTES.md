# CNC multi-head XYZ table: working notes (read this first when resuming)

Started 2026-12-08. **Status:** requirements, diagrams, PROTOCOL.md, PINMAP.md and a GUI layout mockup (gui/) are done. Firmware and PC service: not started.

## What the system is
An XYZ table driven by stepper motors, with a rotary encoder on each axis for feedback. It takes
interchangeable heads: a **wood router** (several bit styles), a **diode laser** and a **pen** (writes/draws on paper).

## Decisions (confirmed by the user, 2026-12-08)
- **Start fresh.** Don't port `C:\mine\rp2040\xyz_table` (it's only a reference).
- **Controller: RP2350** (Pico 2). It generates the STEP/DIR pulses and reads the encoders. The stepper driver is not in scope.
- **PC link: USB.**
- **The PC does motion planning:** speed, acceleration ramps and coordinated multi-axis moves.
  The RP2350 executes what the PC sends.
  - Implied (my note): the PC streams pre-planned, timed segments and the RP2350 buffers them, so USB
    latency doesn't stall motion. The buffer depth and the segment format are design work still to do.
- **Encoder counts per rev and ball-screw pitch are user settings** (entered later, in the GUI).
- **Position error:** try to correct it first; stop with a fault only if correction fails.
- **E-stop is wired to the RP2350** (not only to the driver power).
- **Heads:** the user creates head profiles in the GUI and selects the active one (no auto-detect).
  - Router: spindle **on/off only** (no speed control).
  - Laser: **intensity** (power level; must be synced to motion).
  - Pen: **Z height only**, either touching the paper or lifted.

- **Limit switches: 6** (min and max on X, Y and Z), all wired to the RP2350. Use them for homing and over-travel stops.
- **Safety stop:** stops motion and **shuts off the laser** (and the spindle) at once, in RP2350 firmware.
  It doesn't wait for the PC.
- **Pen lift = the Z stepper** (Z down touches the paper).
- **Several machines:** the software will run at least 2 different XYZ tables. The user must be able to create
  and select **machine profiles** before setup. Each profile holds the work area, encoder counts/rev, ball-screw pitch,
  microstepping, max speed/accel, switch polarity/direction, and its own head profiles.
- **Jogging:** jog controls in the GUI (per axis, step sizes and continuous), so the user can move the bit to home and
  set the work zero. A homing cycle on the limit switches is also needed.

## PC software
An HTML interface with tabs: **CNC**, **Laser** and **Writing (pen)**, plus head and machine setup.

### Input formats
- G-code, SVG, DXF and raster images (all tabs, where it makes sense).
- Text (pen, and probably laser): the user picks the **font** and **size**, and **outline** or **fill**.

### Pen tab
- The user can change the drawing mode and scale the drawing.
- **Eraser:** add or remove parts of the page.
- **Image processing:** load a real image and adjust it with sliders and options (hue, saturation, edges,
  colours, ...). The processed output shows in a **separate window**.
- Drawing modes: **follow lines**, **cross-hatch**, **parallel lines**, **dots** (stippling). Then **Plot**.
- **Real-size calibration:** selectors on the image let the user set real X and Y distances,
  so the plot comes out at true size.

### Laser tab
Like the pen tab (image processing, modes, scaling, calibration). The difference is that it outputs
laser intensity instead of pen up/down.

### CNC tab
Do what's standard for wood engraving and routing (confirmed by the user):
- G-code sender with a preview, jog, and setting the work zero.
- Simple CAM from SVG/DXF/text: profile (inside/outside/on line), pocket, engrave and V-carve.
- A tool library (bit type, diameter, V angle, feed, plunge, depth per pass).

## Diagrams (`diagrams/`, created 2026-12-08)
| File | Content |
|---|---|
| `1_hardware.png/.svg` (`.mmd` source) | HW block diagram: PC, RP2350 internals, buffers, encoder/switch conditioning, drivers, heads, power |
| `2_firmware.png/.svg` (`.mmd`) | RP2350 firmware: core0 comms/supervisor, core1 motion, PIO, safety supervisor, command set |
| `3_pc_software.png` (`.html` source) | Detailed PC software: browser shell/tabs/editors, service importers → path gen → job build → planner → transport |
| `4_flow.png/.svg` (`.mmd`) | Setup order (machine → heads → session) and the step-by-step flow of each tab, plus error handling |
| `5_controller_board.png/.svg` (`make_board.py`) | Controller board, **bare RP2350A** (2026-12-08): crystal, QSPI flash + BOOTSEL, on-chip 1.1 V regulator (3.3 µH), decoupling, RUN, SWD; USB-C (CC 5.1 k, PTC, ESD, 27 Ω), optional ext 5 V + ideal-diode OR, 3.3 V LDO; 74HCT245 shifter, laser gate (74HCT14/11), spindle MOSFET, encoder + RC switch inputs, all connectors J1–J19, power budget. Same GPIO numbers as PINMAP.md; GPIO23/24/29 become spare and GPIO25 a status LED. Part values are from the RP2350 datasheet + Pico 2 design and are **unverified**: check them before layout. Proposed parts (LDO, ideal diodes, MOSFET, ESD) aren't confirmed by the user. |
| `6_pcb_floorplan.png/.svg` (`make_floorplan.py`) | **Preliminary PCB floor plan**, to scale (2026-12-08). Zones + rough footprints: power top-left (USB-C, ext 5 V), MCU centre (VREG corner, crystal, flash, BOOT/RUN), debug + spare headers on the top edge, HCT245 + J4 drivers on the right edge, laser gate + J19 and spindle relay K1 + J5 bottom-right, encoders J6–J8 on the left edge, 8 switch inputs with RC filters along the bottom. **All proposals, not confirmed:** 100 × 80 mm, 2-layer 1.6 mm, JST-XH 2.5 mm signal connectors, 3.5 / 5.08 mm terminals, 4 × M3. Open question: keep mains off the board (external SSR, recommended) or switch it on K1 (needs ≥ 8 mm creepage + slot). |

To re-render the `.mmd` files: `npm i @mermaid-js/mermaid-cli` in a temp folder (with `PUPPETEER_SKIP_DOWNLOAD=1`), then run
`mmdc -p pp.json` where `pp.json` points `executablePath` at the installed Chrome. To get the PNG from `3_pc_software.html`,
take a Chrome `--headless=new --screenshot` at window size 1880x1400, scale 1.5.

**Proposals reviewed by the user (2026-12-08):**
- ACCEPTED: hardware laser gate (laser EN = MCU EN AND E-stop OK AND enclosure closed), backing up the firmware.
- ACCEPTED: 74HCT245 3.3→5 V buffer on STEP/DIR/EN.
- ACCEPTED: comms/jog watchdog (stop + laser/spindle off if the PC goes quiet).
- ACCEPTED: Python PC service (aiohttp + pyserial, 127.0.0.1 only); GUI is plain JS + Canvas (no build step,
  three.js only for the 3D toolpath preview).
- DROPPED: encoder conditioning. Encoders are 3.3 V and wire **directly** to the RP2350 (pull-ups only).
- CHANGED: homing is **not** local on the RP2350. Either the user jogs to home and clicks "Set home", or the
  **PC runs homing**: Z, then Y, then X (seek fast, back off, re-seek slow, set zero). Firmware only supplies a
  `SEEK axis,dir,speed` primitive: move until that axis's switch trips, stop, latch position, **no fault**.
  A limit hit outside SEEK is still a firmware fault.
- ACCEPTED (2026-12-08): segment format = **fixed 1 ms time slices**
  (steps X/Y/Z + laser power + spindle flag per slice), **1024-deep queue (~1 s)**, credit flow control.
  Why: the PC already plans everything, so firmware stays simple and deterministic; closed-loop check is per
  slice; 1 ms keeps laser raster in sync (100 mm/s at 0.1 mm pixels = 1 ms/pixel; 2 ms would be too coarse);
  ~16 B/slice = ~16 KB/s, trivial for USB FS; 1024 × 16 B = 16 KB of 520 KB RAM. Diagrams already show this.

## Still open
1. Work area per machine: the user will enter it later, in the machine profile.

## Confirmed later (2026-12-08)
- The CNC tab scope above is **confirmed** (G-code sender + profile/pocket/engrave/V-carve CAM + tool library).
- **The laser has a safety enclosure switch, wired to the RP2350.** If it opens, the laser turns off at once in
  firmware, the same as on a safety stop. The laser can't be turned on while the switch is open.

## Hardware (2026-12-08)
- `hardware/BOM.*` from `make_bom.py`: 49 lines, 124 parts on the PCB + cable-side JST-XH parts + Debug Probe + optional Pico 2.
  Links are DigiKey / Mouser / LCSC searches by exact MPN (no prices: not checked live). Least-sure MPNs: L1
  `AOTA-B201610S3R3-101-T` (from memory of the Pico 2 design) and the RP2350A reel order code. Proposed parts are marked.
- The user asked whether a blank RP2350 can be programmed: yes. With blank flash the boot ROM enters USB boot (UF2 drive /
  picotool), and it needs the 12 MHz crystal + USB wiring. SWD via J3 is the backup. OTP isn't needed.

## Next steps (when resuming)
1. Review `PROTOCOL.md` (draft v0.1) with the user. Design choices in it they haven't confirmed yet:
   JOG/SEEK are firmware-local single-axis trapezoids; feed hold / abort / rate override work by scaling the
   playback rate (no re-planning); laser power scales with that rate; a queue underrun while moving is a fault.
2. Review `PINMAP.md` (draft v0.1): all 26 Pico 2 GPIOs used (GP0/1 = debug UART); 74HCT245 + 74HCT14/74HCT11
   laser gate; ≤ 8.2 k external pull-downs because of RP2350-E9. Unconfirmed suggestions: a 2-contact E-stop,
   74ACT245 if the drivers need > 10 mA per input.
3. **GUI layout mockup built 2026-12-08** in `gui/` (static, no backend): `index.html` + `style.css` + `app.js`,
   and `imagelab.html` (separate window, real canvas processing). Open `gui/index.html` in Chrome; `#cnc`,
   `#laser`, `#pen`, `#machine` pick the tab. The status-bar "Preview state" shows the fault /
   E-stop / enclosure / disconnected / running looks. All data is demo data. **Waiting for the user's feedback**,
   then wire it to the Python service (REST + WebSocket on 127.0.0.1).
   - Feedback 1 (done): "Scale to real size" now lives under **Size & position** (Laser + Pen tabs). Pick 2 points
     along X and/or Y on the canvas (2nd point locked to the axis), type the real mm, Apply scales the image.
     One scale for X and Y by default; untick to scale X and Y separately. The toolbar ruler tool starts an X pick.
   - Feedback 2 (done): no top-level Heads tab. Each mode tab has sub-tabs: CNC = CNC job | Router & bits (tool
     library); Laser = Laser job | Laser head & material presets; Pen = Pen job | Pen head. Machine tab unchanged.
     CNC tab got image input: Image section (Relief from brightness, or Trace to shapes) + a Relief operation
     (deepest where dark/light, depth curve, flatten, ball-nose finish, optional roughing). New Cut depth section
     per operation: start depth, cut depth (box + slider), = stock / Through +0.5 / From current Z, depth per pass,
     equal passes, pass read-out, spoilboard warning and a side-view sketch. Each operation keeps its own depth.
   - Image lab round (done 2026-12-08, user picked "better processing"): levels (in/out black+white, gamma, Auto
     levels) + a draggable monotone curve over the histogram; CLAHE local contrast; median denoise (sliding
     histogram); background removal (border colour, tolerance, edge-connected flood, soft edge → white); edges
     Off/Sobel/Canny with line thickness; output Photo/Threshold/Dither (Floyd-Steinberg, Atkinson, JJN, Bayer;
     grey levels, serpentine). Per-slider reset, input vs output histogram, timing read-out.
     Default image = gui/example-img.js (data URL made from ../example.jpg, EXIF removed). A data URL because
     file:// images lock the canvas against getImageData. Both files are gitignored (private photo); the lab
     falls back to a generated test scene. Eraser added: brush Off/Exclude/Include/Wipe, size, softness, show-marks tint, undo (Ctrl+Z, 30 strokes),
     clear all. Marks live on a canvas over the SOURCE image (max 1600 px), so resize/rotate/mirror keep them aligned.
     Exclude → white (nothing cut/drawn); Include protects from background removal and cancels Exclude. Both are
     applied last, after Invert. "Apply to job" also sends the marks (PNG data URL).
     Side-by-side view: Input pane (original, same scale/rotation, marks tinted) next to the Output pane; marks can
     be painted on either. "Side by side" header button toggles output-only. The old Original thumbnail is gone.
     User rule: marks are highlighted ONLY on the Input pane. The Output shows only the traces/result (excluded = plain white, no tint).
     Not done yet: link to the job, crop tool, presets, zoom.
4. Then build in this order: firmware skeleton + simulator → PC service + planner → GUI shell + Machine/Heads tabs →
   Pen tab → Laser tab → CNC tab.
