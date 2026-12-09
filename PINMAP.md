# Pico 2 (RP2350A) pin map, draft v0.1 (2026-12-08)

The Pico 2 has 26 user GPIOs: GP0-GP22 and GP26-GP28. The board uses GP23-GP25 and GP29 internally
(SMPS mode, VBUS sense, LED, VSYS/3 ADC). This design needs 24 signals, and the 2 spare pins become a debug UART.
**All 26 are used.**

## Table
| GPIO | Pico pin | Signal | Dir | Block | Goes to | Boot/reset state (must be safe) |
|---|---|---|---|---|---|---|
| GP0 | 1 | DBG_TX | out | UART0 | 3-pin debug header | – |
| GP1 | 2 | DBG_RX | in | UART0 | debug header | – |
| GP2 | 4 | STEP_X | out | PIO0 SM0 (side-set) | 74HCT245 A1 → X driver PUL | 4.7 k pull-down → no pulses |
| GP3 | 5 | DIR_X | out | PIO0 SM0 | 245 A2 → X DIR | – |
| GP4 | 6 | STEP_Y | out | PIO0 SM1 | 245 A3 → Y PUL | 4.7 k pull-down |
| GP5 | 7 | DIR_Y | out | PIO0 SM1 | 245 A4 → Y DIR | – |
| GP6 | 9 | STEP_Z | out | PIO0 SM2 | 245 A5 → Z PUL | 4.7 k pull-down |
| GP7 | 10 | DIR_Z | out | PIO0 SM2 | 245 A6 → Z DIR | – |
| GP8 | 11 | DRV_EN | out | GPIO | 245 A7 → all 3 drivers ENA | pull resistor to the **disabled** level (see note 3) |
| GP9 | 12 | SPINDLE | out | GPIO | MOSFET/opto → relay or SSR | **4.7 k pull-down** → off |
| GP10 | 14 | ENC_X_A | in | PIO1 SM0 | X encoder A | pull-up |
| GP11 | 15 | ENC_X_B | in | PIO1 SM0 | X encoder B | pull-up |
| GP12 | 16 | ENC_Y_A | in | PIO1 SM1 | Y encoder A | pull-up |
| GP13 | 17 | ENC_Y_B | in | PIO1 SM1 | Y encoder B | pull-up |
| GP14 | 19 | ENC_Z_A | in | PIO1 SM2 | Z encoder A | pull-up |
| GP15 | 20 | ENC_Z_B | in | PIO1 SM2 | Z encoder B | pull-up |
| GP16 | 21 | LIM_X_MIN | in | GPIO IRQ | switch (NC to GND) | pull-up + RC |
| GP17 | 22 | LIM_X_MAX | in | GPIO IRQ | switch | pull-up + RC |
| GP18 | 24 | LIM_Y_MIN | in | GPIO IRQ | switch | pull-up + RC |
| GP19 | 25 | LIM_Y_MAX | in | GPIO IRQ | switch | pull-up + RC |
| GP20 | 26 | LIM_Z_MIN | in | GPIO IRQ | switch | pull-up + RC |
| GP21 | 27 | LIM_Z_MAX | in | GPIO IRQ | switch | pull-up + RC |
| GP22 | 29 | ESTOP | in | GPIO IRQ | E-stop contact 1 (NC to GND), also to the laser gate | pull-up + RC |
| GP26 | 31 | ENCLOSURE | in | GPIO IRQ | enclosure switch (NC to GND), also to the laser gate | pull-up + RC |
| GP27 | 32 | LASER_PWM | out | PWM slice 5 B | laser gate → laser TTL/PWM | **4.7 k pull-down** |
| GP28 | 34 | LASER_EN | out | GPIO | laser gate → laser enable | **4.7 k pull-down** |

Power and other pins: **VBUS (40)** = 5 V from USB, which feeds the 74HCT chips. **3V3 (36)** = pull-ups (keep the
3V3 load < 300 mA). GND = pins 3, 8, 13, 18, 23, 28, 33 and 38. **RUN (30)** goes to an optional reset button.
**VSYS (39)** can take an external 5 V through a Schottky diode if the board shouldn't run off USB power.

## Why this layout
- **PIO pin rules:** each step generator uses STEP = base and DIR = base + 1, so one state machine per axis gets
  2 adjacent pins. The quadrature decoder (pico-examples style) **needs A and B on adjacent pins** (A = base,
  B = base + 1). PIO2 (new on the RP2350) stays free.
- **Grouping:** the 7 driver signals are GP2-GP8 in a row, so they go straight into one 74HCT245 (channel 8 spare).
  The encoders are GP10-GP15. The 8 safety inputs are GP16-GP22 plus GP26, all on the right-hand header.
- **Laser PWM on GP27:** it's PWM slice 5 channel B, and nothing else uses slice 5.
- **Inputs on the ADC pins:** ENCLOSURE (GP26) and the laser outputs (GP27/28) sit on ADC-capable pins, which
  are **not 5 V tolerant**. Keep everything on them at 3.3 V (it already is).

## Interface circuits
1. **Step/DIR/EN buffer: 74HCT245**, VCC = 5 V (VBUS), DIR pin tied high (A → B), /OE tied to GND. The HCT
   inputs accept 3.3 V (VIH 2.0 V). For opto-input drivers (TB6600, DM542 …), wire them common-anode:
   PUL+/DIR+/ENA+ to 5 V, and PUL−/DIR−/ENA− to the 245 outputs (the buffer sinks current). Check the driver's
   input current: if it needs more than ~10 mA per input, use a **74ACT245** (24 mA), which fits the same footprint.
2. **Laser hardware gate:** the switch inputs read high = tripped. So use a 74HCT14 to make
   `ESTOP_OK = NOT ESTOP` and `ENCL_OK = NOT ENCLOSURE`, then a **74HCT11** (3-input AND):
   - gate A: `LASER_EN_G = LASER_EN · ESTOP_OK · ENCL_OK`
   - gate B: `LASER_PWM_G = LASER_PWM · LASER_EN_G · LASER_EN_G`

   Both outputs are 5 V TTL, which suits most diode-laser driver boards. A broken switch wire reads open →
   tripped → laser off, so it fails safe. A wire shorted to GND would fool **both** the MCU and the gate. So I
   suggest an **E-stop with 2 NC contact blocks**, one for the MCU and one for the gate (or one that cuts the laser supply directly).
3. **DRV_EN boot level:** this depends on the driver. On many opto drivers, *no current = enabled*. Fit the pull
   resistor on GP8 so the driver is **disabled** while the RP2350 is in reset, and set `en_active_low` in the
   machine profile to match.
4. **Switch inputs:** a 10 k pull-up to 3.3 V, a 1 k series resistor, then 100 nF to GND at the pin (τ ≈ 1 ms).
   The firmware also debounces and polls them, as a backup to the IRQs.
5. **Encoders (updated 2026-12-08): 5 V logic.** J6–J8 supply +5V. Each A/B line: 4.7 k pull-up to +5V (for
   open-collector outputs), 100 Ω series, then a **74LVC14A** Schmitt inverter on +3V3 (5 V-tolerant inputs) into
   GPIO10–15. Both A and B are inverted, so the quadrature order (direction) doesn't change. Run GND with the A/B pair.
   (On a Pico 2 module prototype, don't wire 5 V encoders straight to the GPIOs: use the same buffer.)
6. **Spindle:** GP9 → logic-level N-MOSFET (or opto) → relay coil with a flyback diode, or the SSR input.

## RP2350A gotcha (Pico 2 uses the A2 stepping)
**Erratum RP2350-E9:** a GPIO input pad can latch at ~2 V and leak current, so the **internal pull-downs aren't
reliable**. That's why every output that must be *off* at reset (STEP_x, SPINDLE, LASER_PWM, LASER_EN) has an **external
pull-down of ≤ 8.2 k (4.7 k used)**. The design doesn't rely on internal pull-downs anywhere. Inputs use pull-ups, which this erratum doesn't affect.

## Bare RP2350A board (hardware/kicad, v0.2, 2026-12-08)
The controller board uses the bare chip, so GPIO23, 24, 25 and 29 are free (the Pico 2 module uses them internally).
Same GPIO numbers as the table above for everything else, plus:

| GPIO | Chip pin | Signal | Goes to |
|---|---|---|---|
| GP23 | 35 | STATUS_LED | LED D3 + 330 Ω (moved from GP25) |
| GP24 | 36 | I2C0 SDA | J20 Qwiic / STEMMA QT pin 3, 4.7 k pull-up to 3V3 |
| GP25 | 37 | I2C0 SCL | J20 pin 4, 4.7 k pull-up to 3V3 |
| GP29 | 43 | SPARE_ADC3 | J17 spare header (GPIO29/ADC3, 3V3, GND) |

J20 pinout (Qwiic standard): 1 GND, 2 3V3, 3 SDA, 4 SCL. I2C runs at 3.3 V; use 3.3 V modules or a level shifter.
On a Pico 2 *module* (prototyping), GP24/25 aren't on the header, so I2C there would need other pins.

## Spare / future
No GPIOs are left on the Pico 2 module. If more I/O is needed later (a probe input, coolant/air assist, a status LED), drop the debug
UART (GP0/1) or add an I2C GPIO expander for the slow signals.
