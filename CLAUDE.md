# CNC multi-head XYZ project: handoff for Claude

Read this file, then `NOTES.md`. Between them they hold everything decided so far. You need no other context.

## What this is
An XYZ table (steppers + a rotary encoder per axis) with interchangeable heads: wood router (spindle on/off),
diode laser (PWM intensity) and pen (Z stepper touches the paper). An **RP2350 (Pico 2)** makes the STEP/DIR pulses,
reads the encoders and runs safety (6 limits, E-stop, laser enclosure switch). A **PC** does all the planning and
streams 1 ms time slices over USB. The GUI is a browser page served by a local Python service.

## Status (2026-12-08)
| Part | State |
|---|---|
| Requirements + decisions | Done: `NOTES.md` (what the user confirmed, what was dropped, and why) |
| Diagrams | Done: `diagrams/` (HW, firmware, PC software, flows) |
| USB protocol | Draft v0.1: `PROTOCOL.md` (COBS frames, 1 ms SLICES, credits, SEEK, faults). A few design choices aren't confirmed yet, see `NOTES.md` "Next steps" |
| Pico 2 pin map | Draft v0.1: `PINMAP.md` (all 26 GPIOs used, laser gate, RP2350-E9 pull-down gotcha) |
| GUI | **Layout mockup** in `gui/`: static, demo data, no backend. The user is reviewing it and giving feedback in rounds |
| Controller board | KiCad project in `hardware/kicad/` (schematic with wires done, 4-layer PCB routed except 3 connections, see hardware/kicad/README.md). I2C on Qwiic J20 (GPIO24/25) |
| PC service (Python) | Not started |
| Firmware | Not started |

**Next:** apply the user's GUI feedback. When they say the layout is OK, wire the GUI to the Python service.
Then build in this order: firmware skeleton + simulator → PC service + planner → wire GUI tabs → Pen → Laser → CNC.
Don't start the firmware or the service until the user says so.

## Files
```
NOTES.md          decisions log + feedback rounds + next steps  (keep it updated after every change)
PROTOCOL.md       PC <-> RP2350 USB protocol
PINMAP.md         Pico 2 GPIO map + interface circuits
diagrams/         *.mmd / 3_pc_software.html / make_board.py (board block diagram) / make_floorplan.py (PCB floor plan, mm-scale) sources + rendered png/svg; render.sh rebuilds them
gui/index.html    main window (tabs: Machine | CNC | Laser | Writing (pen); each mode tab has Job + Head sub-tabs)
gui/app.js        all UI: small HTML builders (sl/num/sel/seg/sec/pane…), tab views, demo states, canvas demo drawings
gui/style.css     dark theme, layout grid
gui/imagelab.html image lab (separate window, real canvas image processing)
hardware/         make_bom.py → BOM.md / BOM.csv / BOM.xlsx (preliminary, distributor search links by MPN)
```

## How to run / check things
- **GUI:** open `gui/index.html` straight in Chrome (file://, no server needed). `#cnc`, `#laser`, `#pen`, `#machine`
  pick the tab. The status-bar "Preview state" menu shows the fault / E-stop / enclosure / offline / running looks.
- **Check a change:** `node --check gui/app.js`, then headless screenshots:
  `chrome --headless=new --window-size=1700,1000 --virtual-time-budget=3000 --screenshot=out.png "file:///…/gui/index.html#laser"`
  (use forward-slash paths for `--screenshot` in Git Bash). For click-flows, drive the page with Chrome DevTools and check that the console has no errors.
- **Diagrams:** edit the `.mmd` / `.html` source, then `bash diagrams/render.sh`. It installs `@mermaid-js/mermaid-cli`
  into `$TEMP/mmdc` with `PUPPETEER_SKIP_DOWNLOAD=1` and uses the installed Chrome (path set at the top of the script).
  Mermaid ignores nested subgraph `direction`, so wide, detailed layouts go in HTML (like `3_pc_software.html`).

## GUI code conventions (gui/app.js)
- Views are built from template strings with the helpers at the top (`sl` slider, `num` number+unit, `numId`,
  `sel`, `chk`, `seg` segmented buttons, `sec` collapsible section, `pane` option pane, `card`, `xyz`).
- `seg(opts, i, group)` + `pane(group, i, html)` give mode-dependent option panels. `onSeg(group, i)` hooks redraws.
- Mode tabs use `subtabs()` / `sub()` (Job vs head settings). The right-hand machine panel is shared by all tabs.
- Live demo state: `BOX`/`CAL` (laser/pen image box + real-size picks), `OPS`/`curOp` (CNC operations and their own
  cut depth), `state` (tab, views, modes). `dark(u,v)` is the fake "image" used by every demo drawing.
- When wiring, replace the demo data with calls to the service: REST for profiles/jobs/files, and a WebSocket for status, jog and run control.

## Hardware / toolchain notes (for the firmware stage)
- Target: Raspberry Pi Pico 2 (RP2350A, A2 stepping). Use pico-sdk 2.2.0, ARM GNU toolchain (arm-none-eabi 14.x),
  CMake + Ninja.
- Windows gotcha: the picotool that pico-sdk builds itself can crash ("Access violation"), and then no .uf2 is
  produced. Install the **official prebuilt picotool 2.2.x** and pass `-Dpicotool_DIR=<its folder>` to CMake.
- RP2350-E9: the internal pull-downs aren't reliable. Outputs that must be off at reset have external ≤ 8.2 k pull-downs (see PINMAP.md).

## Rules
- The PC service binds to **127.0.0.1 only**. No 0.0.0.0, no port forwarding.
- Safety stays in firmware + hardware (laser gate). The GUI only shows and requests; it never is the only stop.
- The user decides scope: ask before adding features they didn't request. Record every confirmed decision
  and feedback round in `NOTES.md`. Proposals stay marked "proposed" until the user confirms them.
- Keep user-facing text plain and short. Use inclusive terms (allowlist/denylist, primary/replica).
- Git: commit with the repo-local identity `workstuffgit <workstuffgit@users.noreply.github.com>`. Never use a work email.
  Remote is `github.com/workstuffgit/CNC` (branch `main`).
