# PC ↔ RP2350 USB protocol (draft v0.1, 2026-12-08)

The PC plans all motion and streams it as **fixed 1 ms time slices**. The RP2350 buffers them, plays them back,
checks the encoders and enforces safety. The only motion the firmware generates itself is a simple single-axis
trapezoid move, used for **JOG** and **SEEK**.

## 1. Transport and framing
- USB CDC (virtual serial port). The baud setting is ignored.
- Binary frames, **COBS-encoded**, ending in a `0x00` delimiter. Max decoded frame = 512 B.
- Decoded frame: `type u8 | seq u8 | payload … | crc16 u16`
  - CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF) over `type … payload`.
  - All multi-byte fields are **little-endian**. Positions are **int32 motor steps** (machine coordinates).
- **seq**: the PC increments it for every command frame (it wraps 255 → 0). Each reply echoes the seq it answers.
  If the RP2350 gets a duplicate of the last seq, it re-sends the same reply and doesn't execute the command again.
  Async messages from the RP2350 (STATUS, EVENT) use their own counter.
- Every PC command gets exactly one `ACK` or `NAK`. The PC has at most **4 unacknowledged frames** in flight.
  On a NAK for `CRC` or `SEQ`, or no reply within 100 ms, the PC re-sends that frame with the same seq.

## 2. Machine states (RP2350)
| State | Meaning |
|---|---|
| `BOOT` | Just reset. Outputs off. Waits for `HELLO` + `SET_CONFIG`. |
| `IDLE` | Configured. No motion. Drivers can be enabled or disabled. |
| `RUN` | Playing slices from the queue. |
| `HOLD` | Feed hold: playback rate ramped down to 0. The queue is kept. `RESUME` ramps back up. |
| `JOG` | Firmware-local single-axis move (step or continuous). |
| `SEEK` | Firmware-local move toward a switch (used by PC-run homing). |
| `FAULT` | Motion stopped, queue flushed, laser and spindle off. Only `CLEAR_FAULT` leaves it. |
| `ESTOP` | E-stop pressed: drivers disabled, all outputs off. Latched until the E-stop is released **and** `CLEAR_FAULT` is sent. |

Config changes (`SET_CONFIG`) are accepted only in `BOOT` / `IDLE`.

## 3. PC → RP2350 commands
| Type | Name | Payload | Allowed in |
|---|---|---|---|
| 0x01 | `HELLO` | `proto_ver u16` | any |
| 0x02 | `SET_CONFIG` | list of `key u16, value i32` (see §6) | BOOT, IDLE |
| 0x03 | `ENABLE` | `on u8` (driver EN) | IDLE |
| 0x04 | `KEEPALIVE` | — | any |
| 0x10 | `SLICES` | `first_id u32, count u8 (1-40), count × SLICE` | IDLE, RUN, HOLD |
| 0x11 | `START` | — (start playing the queue; needs ≥ `prefill` slices or an end-of-job mark) | IDLE |
| 0x12 | `HOLD` | — | RUN |
| 0x13 | `RESUME` | — | HOLD |
| 0x14 | `ABORT` | — (hold ramp, then flush the queue → IDLE) | RUN, HOLD |
| 0x15 | `RATE` | `override_pct_x100 u16` (1000-20000 = 10-200 %) | any |
| 0x20 | `JOG` | `axis u8, dir i8, speed_sps u32, dist_steps u32` (0 = continuous) | IDLE, JOG |
| 0x21 | `JOG_STOP` | — (decelerate to stop) | JOG |
| 0x22 | `SEEK` | `axis u8, dir i8, speed_sps u32, max_steps u32, want u8` (1 = until switch trips, 0 = until it releases) | IDLE |
| 0x23 | `SET_POS` | `axis_mask u8, pos i32 ×3` (sets commanded **and** encoder position) | IDLE |
| 0x30 | `LASER_TEST` | `power u16, ms u16` (low-power pointer/framing; refused if enclosure open) | IDLE |
| 0x31 | `SPINDLE` | `on u8` (manual on/off outside a job) | IDLE |
| 0x3F | `CLEAR_FAULT` | — | FAULT, ESTOP |

### SLICE (10 bytes)
| Field | Type | Notes |
|---|---|---|
| `dx, dy, dz` | i16 ×3 | Steps to issue in this 1 ms slice (sign = direction). Limited by `max_sps`. |
| `laser` | u16 | Laser power 0-65535 → PWM duty (× `laser_max`). Applied at slice start. |
| `flags` | u8 | bit0 spindle on · bit1 laser enable · bit2 end-of-job mark · bit3 don't scale laser with rate |
| `rsv` | u8 | 0 |

- Slice IDs are a running u32. `first_id` must equal last queued id + 1, otherwise `NAK SEQ_GAP`.
  The PC keeps the slice id → G-code line / job position map. That's how progress is shown.
- **Queue: 1024 slices (≈ 1.02 s).** A 40-slice `SLICES` frame is 412 B, so ~25 frames/s, ~10 KB/s.
- Laser power is scaled by the current playback rate unless bit3 is set, so a slowdown doesn't over-burn.
  Laser output also needs bit1, `laser_en` config, enclosure closed and no E-stop, plus the hardware gate.

## 4. RP2350 → PC messages
| Type | Name | Payload |
|---|---|---|
| 0x81 | `ACK` | `queue_free u16` |
| 0x82 | `NAK` | `code u8` (see below) |
| 0x83 | `HELLO_R` | `proto_ver u16, fw_ver u32, queue_len u16, slice_us u16, caps u32` |
| 0x90 | `STATUS` (every 20 ms) | see below |
| 0x91 | `EVENT` | `code u8, axis u8, data i32` (see §5) |

**NAK codes:** 1 `CRC` · 2 `SEQ` · 3 `UNKNOWN` · 4 `LEN` · 5 `STATE` (not allowed now) · 6 `PARAM` · 7 `QUEUE_FULL` ·
8 `SEQ_GAP` · 9 `SAFETY` (refused: E-stop, enclosure, limit, drivers off).

**STATUS (≈ 52 B):** `state u8, faults u32 (bitmask of active fault codes), inputs u16 (6 limits, E-stop,
enclosure; bit = 1 means active), outputs u8 (drivers EN, laser EN, spindle), cmd_pos i32 ×3, enc_pos i32 ×3
(in steps, converted with the encoder ratio), last_slice_id u32 (last slice executed), queue_free u16,
rate_pct_x100 u16, laser u16, corr_active u8 (bit per axis)`.

### Flow control (credits)
`queue_free` comes back in every `ACK` and `STATUS`. The PC never sends more slices than the last
`queue_free` minus slices it has in flight. It aims to keep the queue **≥ 500 slices** full during a job.

## 5. Events and faults
| Code | Event | Firmware action |
|---|---|---|
| 1 | `ESTOP` | Drivers off, laser PWM 0 + EN off, spindle off, flush queue → ESTOP (latched). |
| 2 | `ENCLOSURE_OPEN` | Laser off at once. If the job uses the laser → HOLD. Laser can't turn on until it closes. |
| 3 | `LIMIT` (axis, which switch) | Not in SEEK: immediate stop, laser + spindle off, flush → FAULT. |
| 4 | `FOLLOW_ERR` (axis, error in steps) | Correction failed (see §7) → FAULT. |
| 5 | `UNDERRUN` | Queue ran empty while moving (last slice not zero steps and not the end-of-job mark) → stop, laser off → FAULT. |
| 6 | `COMMS_LOST` | No frame from the PC for `wd_job_ms` → HOLD, laser + spindle off → FAULT. |
| 7 | `JOG_TIMEOUT` | No `JOG`/`KEEPALIVE` for `wd_jog_ms` during a continuous jog → decelerate to stop, IDLE (not a fault). |
| 8 | `SEEK_DONE` (axis, position) | Switch reached (or released). Motion stopped. Position latched in `data`. → IDLE. |
| 9 | `SEEK_FAIL` (axis) | `max_steps` used up with no switch change → FAULT. |
| 10 | `JOB_DONE` (last id) | End-of-job slice executed → IDLE. |
| 11 | `CORRECTED` (axis, steps) | Info: a position error was found and fixed. |
| 12 | `RESET` | Firmware just booted (watchdog or power-on). The PC must re-send `HELLO` + config. |

## 6. Config keys (`SET_CONFIG`)
Per-axis keys are `base + axis` (axis 0 = X, 1 = Y, 2 = Z). The PC sends them all after `HELLO`, from the machine profile.

| Key | Name | Unit / meaning |
|---|---|---|
| 0x100+a | `steps_per_rev` | Motor steps × microsteps |
| 0x110+a | `enc_counts_per_rev` | Quadrature counts (×4) per rev. The firmware uses the exact integer ratio. |
| 0x120+a | `dir_invert` | 0/1 |
| 0x130+a | `enc_invert` | 0/1 |
| 0x140+a | `max_sps` | Max step rate (steps/s), hard clamp |
| 0x150+a | `accel_sps2` | Used by JOG/SEEK ramps |
| 0x160+a | `follow_tol` | Allowed error in steps before correction starts |
| 0x170+a | `follow_fault` | Error in steps that faults at once |
| 0x180+a | `limit_min_active_low`, 0x190+a `limit_max_active_low` | Switch polarity (NC → 1) |
| 0x200 | `step_pulse_ns`, 0x201 `dir_setup_ns` | Driver timing |
| 0x202 | `en_active_low` | Driver EN polarity |
| 0x210 | `corr_retries`, 0x211 `corr_window_ms` | See §7 |
| 0x220 | `laser_pwm_hz`, 0x221 `laser_max` (0-65535), 0x222 `laser_en` (head = laser) | |
| 0x230 | `hold_ramp_ms` | Time to ramp playback 100 % → 0 (PC sets it ≥ v_max / a_max) |
| 0x240 | `wd_job_ms` (default 500), 0x241 `wd_jog_ms` (default 200) | Watchdogs |
| 0x250 | `prefill` | Slices needed before `START` (default 200) |

## 7. Closed-loop correction
- Every slice: `expected = cmd_pos`, `measured = enc_count × steps_per_rev / enc_counts_per_rev`, `err = expected − measured`.
- `|err| ≤ follow_tol`: OK.
- `follow_tol < |err| < follow_fault`: correction steps are added on top of the slices (limited to 10 % of `max_sps`).
  Each attempt gets `corr_window_ms`. If it's still out of tolerance after `corr_retries` attempts → `FOLLOW_ERR` fault.
  Success sends a `CORRECTED` event.
- `|err| ≥ follow_fault`: fault at once (stall or crash).
- During SEEK, correction runs as normal. Under E-stop the encoders still count, but there's no correction.

## 8. Feed hold and rate override (no re-planning)
`HOLD`, `ABORT`, `COMMS_LOST`, enclosure-open and `RATE` all work by **changing the playback rate** `r`.
At rate `r`, each 1 ms slice is played over `1/r` ms. So the path stays exactly the same and only the speed changes.
`r` ramps linearly over `hold_ramp_ms`. Velocity becomes `r·v` and acceleration `r²·a + v·dr/dt`, so a ramp of
≥ v_max / a_max stays within the axis limits. The PC computes it from the machine profile.

## 9. Typical sequences
**Connect:** `HELLO` → `HELLO_R` → `SET_CONFIG` ×N → `ENABLE 1` → STATUS starts streaming. Then either the user
jogs to home and the PC sends `SET_POS`, or the PC runs homing (below).

**PC-run homing (Z, then Y, then X), per axis:** `SEEK fast toward switch, want=1` → `SEEK_DONE` →
`SEEK slow away, want=0` (back off) → `SEEK_DONE` → `SEEK slow toward, want=1` → `SEEK_DONE` →
`SET_POS` (switch position = machine home ± offset) → `JOG` the pull-off distance.

**Job:** `SLICES` … until `prefill` → `START` → keep the queue ≥ 500 → last slice has the end-of-job flag → `JOB_DONE`.

**Jog (continuous):** `JOG axis dir speed dist=0` → re-send `JOG` (or `KEEPALIVE`) every ≤ 100 ms while held →
`JOG_STOP` on release. A step jog uses `dist > 0` and needs no keepalive.

## 10. Open points
- The PC service needs a simulator that speaks this protocol (for development without hardware).
- The value of `follow_tol` / `follow_fault` defaults depends on the encoder CPR; set them per machine profile.
