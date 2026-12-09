# CNC Studio: multi-head XYZ table

A 3-axis table driven by stepper motors, with an encoder on each axis. It takes three heads: a **wood router**, a **diode laser**
and a **pen** (plotter). An RP2350 (Raspberry Pi Pico 2) generates the step pulses, checks the encoders and handles safety.
A PC plans the motion and streams it over USB. The interface is a browser page with CNC, Laser and Writing tabs.

**Status:** design stage. Requirements, diagrams, the USB protocol, the pin map and a clickable GUI mockup are done.
Firmware and the PC service aren't started yet.

| | |
|---|---|
| `NOTES.md` | Requirements, decisions, feedback log, next steps |
| `PROTOCOL.md` | PC ↔ RP2350 USB protocol (draft) |
| `PINMAP.md` | Pico 2 pin map + interface circuits (draft) |
| `diagrams/` | Hardware, firmware, PC software and flow diagrams, controller board block diagram, PCB floor plan |
| `gui/` | GUI layout mockup: open `gui/index.html` in Chrome |
| `hardware/` | Preliminary BOM (`BOM.md` / `.csv` / `.xlsx`) with buying links |
| `hardware/kicad/` | Controller board KiCad project: schematic + placed PCB (routing next), I2C on a Qwiic port |
| `CLAUDE.md` | Handoff notes for an AI coding assistant |

![PC software](diagrams/3_pc_software.png)
