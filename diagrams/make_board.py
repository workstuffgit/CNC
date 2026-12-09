"""Controller board block diagram: RP2350A (bare chip) + support parts + level shifting + connectors.

Writes 5_controller_board.svg next to this file. render.sh turns it into a PNG.
Edit the data below (boxes, pins, groups), then run:  python make_board.py
Pin functions follow ../PINMAP.md. Part values follow the RP2350 datasheet hardware-design
section and the Pico 2 reference design: check them against the current datasheet before layout.
"""
import os
import textwrap
from html import escape

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '5_controller_board.svg')

# ---------------------------------------------------------------- styles
COL = {
    'chip': ('#dcfce7', '#166534'), 'pwr': ('#ffedd5', '#c2410c'), 'sup': ('#dbeafe', '#1e40af'),
    'if': ('#ede9fe', '#6d28d9'), 'con': ('#f3f4f6', '#4b5563'), 'safe': ('#fee2e2', '#b91c1c'),
    'note': ('#fefce8', '#a16207'),
}
NET = {'+5V': '#c2410c', '+3V3': '#b45309', '1V1': '#0e7490', 'GND': '#374151'}
svg = []
CH = 6.3          # average char width at 12 px
LH = 15.5         # line height


def esc(t):
    return escape(t, quote=False)


def wrap(lines, w):
    n = max(10, int((w - 18) / CH))
    out = []
    for ln in lines:
        out += textwrap.wrap(ln, n, subsequent_indent='   ') or ['']
    return out


def box_h(lines, w):
    return 30 + LH * len(wrap(lines, w))


def box(x, y, w, title, lines, kind, h=None):
    body = wrap(lines, w)
    h = h or 30 + LH * len(body)
    fill, stroke = COL[kind]
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>')
    svg.append(f'<text x="{x + 9}" y="{y + 18}" class="t" fill="{stroke}">{esc(title)}</text>')
    for i, ln in enumerate(body):
        svg.append(f'<text x="{x + 9}" y="{y + 36 + i * LH}" class="b">{esc(ln)}</text>')
    return y + h


def wire(pts, color='#334155', width=1.6, label=None, lpos=None, dash=False):
    d = ' '.join(f'{"M" if i == 0 else "L"}{x},{y}' for i, (x, y) in enumerate(pts))
    svg.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"{" stroke-dasharray=\"5 4\"" if dash else ""}/>')
    if label:
        lx, ly = lpos or pts[len(pts) // 2]
        svg.append(f'<text x="{lx}" y="{ly}" class="w" fill="{color}">{esc(label)}</text>')


# ---------------------------------------------------------------- chip pins
LEFT = [  # (pin name, group)
    *[('IOVDD', 'dec')] * 6, ('QSPI_IOVDD', 'dec'), ('USB_OTP_VDD', 'dec'), ('ADC_AVDD', 'dec'), ('VREG_VIN', 'dec'),
    ('VREG_AVDD', 'reg'), ('VREG_LX', 'reg'), ('VREG_FB', 'reg'), *[('DVDD', 'reg')] * 3, ('VREG_PGND', 'reg'),
    ('XIN', 'xo'), ('XOUT', 'xo'),
    ('QSPI_SS', 'fl'), ('QSPI_SCLK', 'fl'), ('QSPI_SD0', 'fl'), ('QSPI_SD1', 'fl'), ('QSPI_SD2', 'fl'), ('QSPI_SD3', 'fl'),
    ('USB_DP', 'usb'), ('USB_DM', 'usb'),
    ('RUN', 'run'),
    ('SWCLK', 'swd'), ('SWDIO', 'swd'),
    ('GND (exposed pad)', 'gnd'),
]
RIGHT = [  # (gpio, signal, group)
    (0, 'DBG_TX', 'uart'), (1, 'DBG_RX', 'uart'),
    (2, 'STEP_X', 'drv'), (3, 'DIR_X', 'drv'), (4, 'STEP_Y', 'drv'), (5, 'DIR_Y', 'drv'), (6, 'STEP_Z', 'drv'), (7, 'DIR_Z', 'drv'), (8, 'DRV_EN', 'drv'),
    (9, 'SPINDLE', 'spn'),
    (10, 'ENC_X_A', 'enc'), (11, 'ENC_X_B', 'enc'), (12, 'ENC_Y_A', 'enc'), (13, 'ENC_Y_B', 'enc'), (14, 'ENC_Z_A', 'enc'), (15, 'ENC_Z_B', 'enc'),
    (16, 'LIM_X_MIN', 'lim'), (17, 'LIM_X_MAX', 'lim'), (18, 'LIM_Y_MIN', 'lim'), (19, 'LIM_Y_MAX', 'lim'), (20, 'LIM_Z_MIN', 'lim'), (21, 'LIM_Z_MAX', 'lim'),
    (22, 'ESTOP', 'est'),
    (23, 'spare', 'spr'), (24, 'spare', 'spr'), (25, 'STATUS_LED', 'spr'),
    (26, 'ENCLOSURE', 'enl'),
    (27, 'LASER_PWM', 'las'), (28, 'LASER_EN', 'las'),
    (29, 'spare / ADC3', 'a3'),
]

# ---------------------------------------------------------------- layout
XA, WA = 34, 390            # power column
XB, WB = 470, 400           # chip support column
XC, WC = 960, 360           # chip
XD1, WD1 = 1420, 360        # interface stage
XD2, WD2 = 1830, 330        # connectors
ROW, Y0 = 26, 150
W_TOTAL = XD2 + WD2 + 20

# ---------------------------------------------------------------- column B: chip support (left groups)
SUPPORT = {
    'dec': ('Decoupling (+3V3)', [
        '100 nF at every IOVDD pin (×6), QSPI_IOVDD and USB_OTP_VDD, each right at the pin.',
        'ADC_AVDD: 100 nF (optional 33 Ω RC from +3V3 for a cleaner ADC).',
        'VREG_VIN: 4.7 µF.  Bulk: 10 µF on the +3V3 plane near the chip.'], 'sup'),
    'reg': ('Core 1.1 V: on-chip switching regulator', [
        'L1 3.3 µH, shielded, low DCR, ≥ 1 A saturation, from VREG_LX to the DVDD node.',
        'DVDD node: 4.7 µF + 100 nF at each DVDD pin. VREG_FB connects to the DVDD node.',
        'VREG_AVDD: RC filter from +3V3 (e.g. 33 Ω + 4.7 µF).',
        'VREG_PGND: short path to the caps\' GND. Copy the Pico 2 layout for this corner.'], 'sup'),
    'xo': ('Y1 12 MHz crystal', [
        'e.g. Abracon ABM8-272-T3. 2 × 15 pF load caps to GND (match the crystal\'s CL).',
        '1 kΩ in series on XOUT. Keep the traces short, with a GND guard.'], 'sup'),
    'fl': ('U3 QSPI flash + BOOTSEL', [
        'W25Q32JV (4 MB) or W25Q128JV (16 MB), 3.3 V, 100 nF.',
        'SW1 BOOTSEL: QSPI_SS to GND via 1 kΩ. Hold it at power-up → USB boot (UF2 drive).'], 'sup'),
    'usb': ('USB data path', [
        'R1, R2 27 Ω in series on D+ / D−, close to the chip.',
        'Route D+/D− as a 90 Ω differential pair, no stubs. ESD part sits at the connector (U7).'], 'sup'),
    'run': ('SW2 reset', ['RUN to GND through the button. RUN has an internal pull-up; add 10 kΩ + 100 nF if the trace is long.'], 'sup'),
    'swd': ('J3 SWD debug', ['3-pin JST-SH (Raspberry Pi Debug Probe style): SWCLK, GND, SWDIO.'], 'sup'),
    'gnd': ('GND', ['Exposed pad = GND. Use a via array into a solid GND plane.'], 'sup'),
}
# ---------------------------------------------------------------- column D: interface stage + connectors (right groups)
IFACE = {
    'uart': (('Debug UART', ['3.3 V TTL, no part needed.'], 'if'),
             ('J9 Debug UART (3-pin)', ['TX, RX, GND'], 'con')),
    'drv': (('U4 74HCT245: 3.3 V → 5 V level shifter', [
        'VCC +5V, 100 nF. DIR = VCC (A → B), /OE = GND.',
        'A1–A7 ← GPIO2–8, B1–B7 → J4. HCT inputs accept 3.3 V (VIH 2.0 V).',
        '4.7 kΩ pull-downs on STEP_X/Y/Z (GPIO2, 4, 6) → no pulses during reset.',
        'DRV_EN: pull resistor to the driver\'s DISABLED level.',
        'Use a 74ACT245 if the drivers need > 10 mA per input.'], 'if'),
            ('J4 Stepper drivers (10-pin)', [
        '+5V, STEP_X, DIR_X, STEP_Y, DIR_Y, STEP_Z, DIR_Z, EN, GND, GND.',
        'Opto drivers: wire common-anode (PUL+/DIR+/ENA+ to +5V, PUL−… to the buffer).'], 'con')),
    'spn': (('Spindle switch', [
        'Q1 AO3400 N-MOSFET (logic level), 100 Ω gate, 4.7 kΩ gate pull-down → OFF at reset.',
        'D1 SS14 flyback across the relay coil. K1 5 V relay, or drive an SSR input directly.'], 'if'),
            ('J5 Spindle', ['Relay contacts (COM, NO) or SSR control (+5V, SW−).'], 'con')),
    'enc': (('Encoder inputs (no level shifter)', [
        '3.3 V encoders wire straight to the RP2350 (user decision).',
        '4.7 kΩ pull-ups to +3V3 (needed for open-collector), optional 100 Ω series.',
        'PIO1 quadrature: A and B on adjacent GPIOs.'], 'if'),
            ('J6–J8 Encoder X / Y / Z (4-pin)', ['+3V3, GND, A, B. Keep the cables short, with GND run next to A/B.'], 'con')),
    'lim': (('Switch inputs ×6', [
        'Each: 10 kΩ pull-up to +3V3, 1 kΩ series, 100 nF to GND (τ ≈ 1 ms).',
        'NC switch to GND: closed = OK, open / broken wire = tripped (fails safe).'], 'if'),
            ('J10–J15 Limits X−, X+, Y−, Y+, Z−, Z+', ['2-pin each: SIG, GND.'], 'con')),
    'est': (('E-stop input', ['Same RC input. Also feeds U5 (hardware laser gate).'], 'safe'),
            ('J16 E-stop (NC)', ['Use a 2-contact E-stop: contact 2 cuts the laser supply / gate directly.'], 'con')),
    'spr': (('Spare + status LED', [
        'GPIO23 / 24: spare. The bare chip frees them (on the Pico 2 module they were used internally).',
        'GPIO25: status LED + 330 Ω (optional).'], 'if'),
            ('J17 Spare header', ['GPIO23, GPIO24, GPIO29, +3V3, GND.'], 'con')),
    'enl': (('Enclosure input', ['Same RC input; also feeds U5. GPIO26 is an ADC pin: 3.3 V only.'], 'safe'),
            ('J18 Laser enclosure switch (NC)', ['2-pin: SIG, GND.'], 'con')),
    'las': (('Hardware laser gate (5 V TTL out)', [
        'U5 74HCT14: ESTOP_OK = NOT ESTOP, ENCL_OK = NOT ENCLOSURE.',
        'U6 74HCT11 (3-input AND):',
        'EN_G = LASER_EN · ESTOP_OK · ENCL_OK',
        'PWM_G = LASER_PWM · EN_G · EN_G',
        '4.7 kΩ pull-downs on GPIO27 / 28. VCC +5V, 100 nF each.'], 'safe'),
            ('J19 Laser (3-pin)', ['PWM_G (5 V TTL), EN_G, GND. The laser module has its own 12–24 V supply.'], 'con')),
    'a3': (('Spare / ADC3', ['Spare. Example: 24 V supply sense through a 100 k / 10 k divider. Routed to J17.'], 'if'), None),
}

# ---------------------------------------------------------------- draw: chip
n_rows = max(len(LEFT), len(RIGHT))
chip_top, chip_h = Y0 - 46, n_rows * ROW + 64
svg.append(f'<rect x="{XC}" y="{chip_top}" width="{WC}" height="{chip_h}" rx="10" fill="{COL["chip"][0]}" stroke="{COL["chip"][1]}" stroke-width="2.4"/>')
svg.append(f'<text x="{XC + WC / 2}" y="{chip_top + 24}" class="h" text-anchor="middle" fill="#166534">U1 RP2350A (QFN-60)</text>')
svg.append(f'<text x="{XC + WC / 2}" y="{chip_top + 42}" class="b" text-anchor="middle">2× Cortex-M33 · 520 KB SRAM · 3 PIO · USB 1.1 FS device</text>')


def row_y(i):
    return Y0 + i * ROW + 18


for i, (name, _) in enumerate(LEFT):
    y = row_y(i)
    svg.append(f'<line x1="{XC - 10}" y1="{y}" x2="{XC}" y2="{y}" stroke="#166534" stroke-width="1.4"/>')
    svg.append(f'<text x="{XC + 8}" y="{y + 4}" class="p">{esc(name)}</text>')
for i, (g, sig, _) in enumerate(RIGHT):
    y = row_y(i)
    svg.append(f'<line x1="{XC + WC}" y1="{y}" x2="{XC + WC + 10}" y2="{y}" stroke="#166534" stroke-width="1.4"/>')
    spare = 'spare' in sig
    svg.append(f'<text x="{XC + WC - 8}" y="{y + 4}" class="p" text-anchor="end"{" fill=\"#6b7280\"" if spare else ""}>{esc(sig)}  GPIO{g}</text>')


def groups(rows, key):
    out, cur = [], None
    for i, r in enumerate(rows):
        k = key(r)
        if cur and cur[0] == k:
            cur[2] = i
        else:
            cur = [k, i, i]
            out.append(cur)
    return out


def bracket(x, i0, i1, side):
    y0, y1 = row_y(i0) - 9, row_y(i1) + 9
    dx = -8 if side == 'L' else 8
    svg.append(f'<path d="M{x},{y0} L{x + dx},{y0} L{x + dx},{y1} L{x},{y1}" fill="none" stroke="#166534" stroke-width="1.4"/>')
    return x + dx, (y0 + y1) / 2


# ---------------------------------------------------------------- draw: column B + wires to the chip's left side
lg = groups(LEFT, lambda r: r[1])
prev = 70
lanes = len(lg)
port = {}
for n, (k, i0, i1) in enumerate(lg):
    title, lines, kind = SUPPORT[k]
    h = box_h(lines, WB)
    by, bx_mid = max(prev + 14, (row_y(i0) + row_y(i1)) / 2 - h / 2), None
    bottom = box(XB, by, WB, title, lines, kind)
    prev = bottom
    ex, ey = bracket(XC - 10, i0, i1, 'L')
    pin_count = i1 - i0 + 1
    xm = XB + WB + 18 + (n % lanes) * (ex - XB - WB - 36) / max(1, lanes - 1)
    ym = by + h / 2
    wire([(ex, ey), (xm, ey), (xm, ym), (XB + WB, ym)], width=2.4 if pin_count > 1 else 1.6)
    port[k] = (XB, ym)

# ---------------------------------------------------------------- draw: column D + wires to the chip's right side
rg = groups(RIGHT, lambda r: r[2])
prev = 70
for n, (k, i0, i1) in enumerate(rg):
    a, b = IFACE[k]
    h1 = box_h(a[1], WD1)
    h2 = box_h(b[1], WD2) if b else 0
    h = max(h1, h2)
    by = max(prev + 14, (row_y(i0) + row_y(i1)) / 2 - h / 2)
    pins = i1 - i0 + 1
    lab = f'GPIO{RIGHT[i0][0]}' + (f'–{RIGHT[i1][0]}' if pins > 1 else '')
    box(XD1, by, WD1, f'{lab} → {a[0]}', a[1], a[2], h)
    if b:
        box(XD2, by, WD2, b[0], b[1], b[2], h)
        wire([(XD1 + WD1, by + h / 2), (XD2, by + h / 2)], width=2.4)
    prev = by + h
    ex, ey = bracket(XC + WC + 10, i0, i1, 'R')
    xm = ex + 14 + (len(rg) - 1 - n) * (XD1 - ex - 28) / max(1, len(rg) - 1)
    ym = by + h / 2
    wire([(ex, ey), (xm, ey), (xm, ym), (XD1, ym)], width=2.4 if pins > 1 else 1.6)
right_bottom = prev
# the laser gate also reads ESTOP and ENCLOSURE: dashed links
svg.append('<!-- gate inputs -->')

# ---------------------------------------------------------------- draw: column A (power)
y = 70
POWER = [
    ('J1 USB-C receptacle (USB 2.0 device)', [
        'VBUS → F1 PTC fuse 500 mA–1 A → +5V_USB.',
        'CC1, CC2: 5.1 kΩ to GND each (marks a device → 5 V from any C charger or PC).',
        'D+ / D− (both pin pairs joined) → U7 → 27 Ω → RP2350.',
        'Shield → GND through 1 MΩ ∥ 4.7 nF.'], 'pwr'),
    ('U7 USB ESD protection', ['USBLC6-2SC6 (or TPD2E2U06) on D+ / D−, right at J1.'], 'pwr'),
    ('J2 External 5 V input (optional)', ['Screw terminal. Use it when the board must run without the PC powering it, or the relay / laser logic needs more than USB gives.'], 'pwr'),
    ('Power OR → +5V rail', ['2 × LM66100 ideal diodes (or 2 × SS14 Schottky): USB and J2 can\'t back-feed each other or the PC.'], 'pwr'),
    ('U2 3.3 V LDO → +3V3', [
        'AP2112K-3.3 (600 mA) or TLV75733 (1 A). 1 µF in, 1 µF + 10 µF out.',
        'D2 power LED on +3V3 with 1 kΩ.'], 'pwr'),
    ('Power budget (typical)', [
        'RP2350 + flash ≈ 40 mA @ 3.3 V. 74HCT logic < 5 mA.',
        'Driver opto inputs ≈ 3 × 2 × 10 mA = 60 mA @ 5 V. Relay coil ≈ 70 mA. LEDs ≈ 10 mA.',
        'Total < 250 mA: fine on USB. Motors, spindle and laser use their own supplies.'], 'note'),
]
ys = []
for title, lines, kind in POWER:
    top = y
    y = box(XA, y, WA, title, lines, kind)
    ys.append((top, y))
    y += 26
# power wires
cx = XA + WA / 2
wire([(cx, ys[0][1]), (cx, ys[1][0])], '#1e40af', 2.4, 'D+ / D−', (cx + 6, ys[0][1] + 16))
m0, m3 = (ys[0][0] + ys[0][1]) / 2, (ys[3][0] + ys[3][1]) / 2
wire([(XA, m0), (XA - 10, m0), (XA - 10, m3), (XA, m3)], NET['+5V'], 2)
svg.append(f'<text x="{XA - 6}" y="{(m0 + m3) / 2}" class="w" fill="{NET["+5V"]}" transform="rotate(-90 {XA - 14} {(m0 + m3) / 2})">+5V_USB</text>')
wire([(cx + 60, ys[2][1]), (cx + 60, ys[3][0])], NET['+5V'], 2, '+5V_EXT', (cx + 66, ys[2][1] + 16))
wire([(cx, ys[3][1]), (cx, ys[4][0])], NET['+5V'], 2.4, '+5V', (cx + 6, ys[3][1] + 16))
# USB data: ESD box → USB data-path box in column B
ux, uy = port['usb']
wire([(XA + WA, (ys[1][0] + ys[1][1]) / 2), (XA + WA + 22, (ys[1][0] + ys[1][1]) / 2), (XA + WA + 22, uy), (ux, uy)], '#1e40af', 2.4,
     'D+ / D−', (XA + WA - 52, (ys[1][0] + ys[1][1]) / 2 - 6))

# level-shifting summary + nets legend under the power column
y += 6
y = box(XA, y, WA, 'Level shifting summary', [
    '3.3 V → 5 V: U4 74HCT245 (STEP / DIR / EN) and U5 / U6 74HCT (laser, 5 V TTL).',
    '5 V → 3.3 V: none needed. No 5 V signal enters the RP2350: switches pull up to +3V3 and the encoders are 3.3 V.',
    'Every 74HCT part runs from +5V; its inputs accept the RP2350\'s 3.3 V highs.'], 'note') + 20
y = box(XA, y, WA, 'Power nets', [
    '+5V: USB VBUS or J2 → U4, U5, U6, K1, J4, J5.',
    '+3V3: U2 → RP2350 IOVDD, flash, pull-ups, encoders.',
    '1V1 (DVDD): made inside the RP2350 by its own regulator + L1.',
    'GND: one solid plane. Motor and spindle grounds return at their own supplies.'], 'note') + 20
y = box(XA, y, WA, 'Safety outputs at reset', [
    'RP2350 GPIOs float during reset (internal pull-downs aren\'t reliable: erratum RP2350-E9). So every output that must stay OFF has an external pull-down of 8.2 kΩ or less (4.7 kΩ used): STEP ×3, SPINDLE, LASER_PWM, LASER_EN.'], 'safe')
left_bottom = y

# ---------------------------------------------------------------- frame + title
H_TOTAL = int(max(left_bottom, right_bottom, chip_top + chip_h, prev) + 70)
head = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W_TOTAL}" height="{H_TOTAL}" viewBox="0 0 {W_TOTAL} {H_TOTAL}">',
        '<style>text{font-family:"Segoe UI",Arial,sans-serif}.t{font-size:13.5px;font-weight:700}.b{font-size:12px;fill:#111}'
        '.h{font-size:17px;font-weight:700}.p{font-size:12px;font-family:Consolas,monospace;fill:#14532d}.w{font-size:11.5px;font-weight:600;fill:#334155}'
        '.T{font-size:22px;font-weight:700}.s{font-size:13px;fill:#4b5563}</style>',
        f'<rect width="{W_TOTAL}" height="{H_TOTAL}" fill="#fff"/>',
        '<text x="20" y="34" class="T">CNC controller board: RP2350A, support parts, level shifting and connectors</text>',
        '<text x="20" y="56" class="s">Bare-chip version of PINMAP.md (same GPIO numbers). Orange = power, blue = chip support, purple = I/O stage, red = safety, grey = connectors.</text>']
foot = [f'<text x="20" y="{H_TOTAL - 22}" class="s">Values follow the RP2350 datasheet (hardware design section) and the Pico 2 reference design. Check them against the current datasheet before PCB layout.</text>',
        '</svg>']
open(OUT, 'w', encoding='utf-8').write('\n'.join(head + svg + foot))
print('wrote', OUT, W_TOTAL, 'x', H_TOTAL)
