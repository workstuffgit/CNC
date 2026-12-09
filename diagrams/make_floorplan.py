"""Preliminary PCB floor plan for the CNC controller board (bare RP2350A), drawn to scale in mm.

Writes 6_pcb_floorplan.svg next to this file and prints "wrote <path> <width> x <height>" (render.sh uses it).
Everything here is a PROPOSAL: board size, connector families and positions still need the user's OK.
Part references match 5_controller_board.svg / make_board.py.
"""
import os
from html import escape

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '6_pcb_floorplan.svg')
BW, BH = 100, 80          # board size, mm
S = 9.0                   # px per mm
OX, OY = 70, 100          # board origin on the page (px)
NOTES_X = OX + BW * S + 60
W_TOTAL, H_TOTAL = int(NOTES_X + 560), int(OY + BH * S + 110)

svg = []
X = lambda mm: OX + mm * S
Y = lambda mm: OY + mm * S
esc = lambda t: escape(t, quote=False)

ZONE = {  # fill, stroke
    'pwr': ('#ffedd5', '#c2410c'), 'mcu': ('#dcfce7', '#166534'), 'drv': ('#ede9fe', '#6d28d9'),
    'las': ('#fee2e2', '#b91c1c'), 'spn': ('#fef3c7', '#b45309'), 'enc': ('#e0f2fe', '#0369a1'),
    'inp': ('#f1f5f9', '#475569'), 'dbg': ('#dbeafe', '#1e40af'), 'free': ('#fafafa', '#9ca3af'),
}


def rect(x, y, w, h, fill, stroke, sw=1.2, rx=0, dash=None, op=1):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    svg.append(f'<rect x="{X(x):.1f}" y="{Y(y):.1f}" width="{w * S:.1f}" height="{h * S:.1f}" rx="{rx * S:.1f}" '
               f'fill="{fill}" fill-opacity="{op}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def text(x, y, t, cls='c', anchor='start', fill=None, rot=None):
    f = f' style="fill:{fill}"' if fill else ''
    r = f' transform="rotate({rot} {X(x):.1f} {Y(y):.1f})"' if rot is not None else ''
    svg.append(f'<text x="{X(x):.1f}" y="{Y(y):.1f}" class="{cls}" text-anchor="{anchor}"{f}{r}>{esc(t)}</text>')


def zone(x, y, w, h, kind, title):
    f, s = ZONE[kind]
    rect(x, y, w, h, f, s, 1.4, 1.2, '6 4', .75)
    text(x + 1, y + 2.6, title, 'z', fill=s)


def part(x, y, w, h, ref, label='', kind='ic', vert=False):
    col = {'ic': ('#1f2937', '#111827', '#fff'), 'pas': ('#94a3b8', '#475569', '#111'), 'con': ('#e5e7eb', '#374151', '#111'),
           'big': ('#fde68a', '#92400e', '#111')}[kind]
    rect(x, y, w, h, col[0], col[1], 1.2, .4)
    if kind == 'con':  # pin-1 marker
        svg.append(f'<circle cx="{X(x) + 5:.1f}" cy="{Y(y) + 5:.1f}" r="2.2" fill="#b91c1c"/>')
    cx, cy = x + w / 2, y + h / 2
    if vert:
        text(cx + .9, cy, ref, 'r', 'middle', col[2], -90)
    else:
        small = h < 5.5
        text(cx, cy + (.9 if small or not label else 0), ref, 'r', 'middle', col[2])
        if label:  # small parts: label goes under the part, in dark text
            text(cx, y + h + 2.2 if small else cy + 2.6, label, 'l', 'middle', '#334155' if small else col[2])


def xh(n):  # JST-XH 2.5 mm: body length, depth
    return 2.5 * n + 2.4, 5.75


# ------------------------------------------------------------------ zones
zone(6, 7, 28, 16, 'pwr', 'POWER')
zone(33, 8, 31, 38, 'mcu', 'MCU: RP2350A + support')
zone(66, 6, 34, 30, 'drv', 'STEP / DIR buffer')
zone(62, 37, 38, 11, 'las', 'LASER GATE')
zone(62, 48, 38, 16, 'spn', 'SPINDLE')
zone(0, 23, 30, 42, 'enc', 'ENCODERS')
zone(9, 64, 83, 16, 'inp', 'SWITCH INPUTS: RC filters + connectors')
zone(32, 47, 29, 16, 'free', 'free: test points, logo, notes')

# ------------------------------------------------------------------ power
part(12, 0, 9, 7.5, 'J1', 'USB-C', 'con')
part(24, 0, 7.5, 8, 'J2', 'ext 5 V', 'con')
part(12.5, 9, 3.2, 1.6, 'F1', '', 'pas')
part(17, 9, 3, 3, 'U7', 'ESD', 'ic')
part(23, 10, 3, 3, 'D4', '', 'ic'); part(27, 10, 3, 3, 'D5', '', 'ic')
text(27.5, 9.4, 'ideal-diode OR', 'l', 'middle')
part(22, 17, 3, 3, 'U2', 'LDO', 'ic')
part(26.5, 17.5, 2, 1.25, 'C', '', 'pas'); part(29.5, 17.5, 2, 1.25, 'C', '', 'pas')
part(10, 17, 1.6, .8, 'D2', '', 'pas'); text(10.8, 20, 'PWR LED', 'l', 'middle')

# ------------------------------------------------------------------ debug headers (top edge)
part(38, 0, 6, 4.5, 'J3', 'SWD', 'con')
part(47, 0, 7.6, 2.5, 'J9', '', 'con'); text(50.8, 4.2, 'UART', 'l', 'middle')
part(57, 0, 12.7, 2.5, 'J17', '', 'con'); text(63.3, 4.2, 'spare GPIO', 'l', 'middle')

# ------------------------------------------------------------------ MCU
part(44, 22, 7, 7, 'U1', 'RP2350A', 'ic')
rect(42.6, 20.6, 9.8, 9.8, 'none', '#16a34a', 1, .3, '3 3')
text(47.5, 32.4, 'decoupling ring: 100 nF at every pin', 'l', 'middle', '#166534')
part(39, 17, 3.2, 2.5, 'Y1', '', 'pas'); text(40.6, 16.2, '12 MHz', 'l', 'middle')
part(36, 23, 5, 6, 'U3', 'flash', 'ic')
part(53.5, 17, 2, 1.6, 'L1', '', 'pas'); part(56.5, 17, 2, 1.25, 'C', '', 'pas'); part(56.5, 19.5, 2, 1.25, 'C', '', 'pas')
text(55.8, 16, 'VREG corner', 'l', 'middle')
part(38, 13, 3, 2, 'R', '', 'pas'); text(39.5, 12.4, '27 Ω ×2', 'l', 'middle')
part(36, 38, 6, 3.5, 'SW1', 'BOOT', 'ic'); part(44, 38, 6, 3.5, 'SW2', 'RUN', 'ic')
part(55, 38, 1.6, .8, 'D3', '', 'pas'); text(55.8, 41, 'status', 'l', 'middle')
# USB pair
svg.append(f'<path d="M{X(16.5)},{Y(7.5)} L{X(16.5)},{Y(12)} M{X(18.5)},{Y(12)} L{X(18.5)},{Y(14)} L{X(38)},{Y(14)} '
           f'M{X(41)},{Y(14)} L{X(46)},{Y(14)} L{X(46)},{Y(22)}" fill="none" stroke="#1e40af" stroke-width="2.4" stroke-dasharray="5 3"/>')
text(29, 15.9, 'USB D+/D− pair: short, no vias', 'l', 'middle', '#1e40af')

# ------------------------------------------------------------------ driver buffer + J4
part(75, 15, 6.5, 6.4, 'U4', "HCT245", 'ic')
part(75, 23.5, 6.5, 1.6, 'RN', 'pull-downs', 'pas')
w, d = xh(10)
part(BW - d, 8, d, w, 'J4  STEPPER DRIVERS (10)', '', 'con', vert=True)

# ------------------------------------------------------------------ laser gate + J19
part(72, 40.5, 5, 6.4, 'U5', "HCT14", 'ic'); part(79, 40.5, 5, 6.4, 'U6', "HCT11", 'ic')
w, d = xh(3)
part(BW - d, 38, d, w, 'J19 LASER', '', 'con', vert=True)

# ------------------------------------------------------------------ spindle
part(72, 49, 19, 15, 'K1', 'relay 5 V', 'big')
part(65, 53, 3, 3, 'Q1', '', 'ic'); part(65, 58, 3.5, 2.6, 'D1', '', 'ic')
part(BW - 8, 51, 8, 10.2, 'J5', '', 'con'); text(BW - 4, 62.6, 'SPINDLE', 'l', 'middle')

# ------------------------------------------------------------------ encoders
w, d = xh(4)
for i, (ref, ax) in enumerate([('J6', 'ENC X'), ('J7', 'ENC Y'), ('J8', 'ENC Z')]):
    y0 = 26 + i * 13
    part(0, y0, d, w, f'{ref} {ax}', '', 'con', vert=True)
    part(9, y0 + 3, 4, 2, 'RN', '', 'pas')
text(15, 62.6, 'pull-ups 4.7 k next to each connector', 'l', 'middle', '#0369a1')

# ------------------------------------------------------------------ switch inputs (bottom edge)
w, d = xh(2)
names = ['X−', 'X+', 'Y−', 'Y+', 'Z−', 'Z+', 'E-STOP', 'ENCL']
for i, n in enumerate(names):
    x0 = 12 + i * 9.6
    part(x0, BH - d, w, d, f'J{10 + i if i < 7 else 18}', '', 'con')
    part(x0 + 1, 67, 5.4, 2.2, 'RC', '', 'pas')
    text(x0 + w / 2, BH + 3.4, n, 'e', 'middle', '#b91c1c' if i >= 6 else '#334155')

# ------------------------------------------------------------------ mounting holes + outline
for hx, hy in [(4, 4), (BW - 4, 4), (4, BH - 4), (BW - 4, BH - 4)]:
    svg.append(f'<circle cx="{X(hx)}" cy="{Y(hy)}" r="{3.5 * S}" fill="none" stroke="#9ca3af" stroke-dasharray="3 3"/>')
    svg.append(f'<circle cx="{X(hx)}" cy="{Y(hy)}" r="{1.6 * S}" fill="#fff" stroke="#111" stroke-width="1.6"/>')
rect(0, 0, BW, BH, 'none', '#111', 3, 3)

# ------------------------------------------------------------------ dimensions + scale
svg.append(f'<path d="M{X(0)},{Y(BH) + 52} L{X(BW)},{Y(BH) + 52} M{X(0)},{Y(BH) + 44} L{X(0)},{Y(BH) + 60} M{X(BW)},{Y(BH) + 44} L{X(BW)},{Y(BH) + 60}" stroke="#111" fill="none"/>')
text(BW / 2, BH + 5.3, f'{BW} mm', 'd', 'middle')
svg.append(f'<path d="M{X(0) - 40},{Y(0)} L{X(0) - 40},{Y(BH)} M{X(0) - 48},{Y(0)} L{X(0) - 32},{Y(0)} M{X(0) - 48},{Y(BH)} L{X(0) - 32},{Y(BH)}" stroke="#111" fill="none"/>')
svg.append(f'<text x="{X(0) - 46}" y="{Y(BH / 2)}" class="d" text-anchor="middle" transform="rotate(-90 {X(0) - 46} {Y(BH / 2)})">{BH} mm</text>')
svg.append(f'<path d="M{X(0)},{Y(0) - 28} L{X(10)},{Y(0) - 28}" stroke="#111" stroke-width="3"/>')
text(11, -2.9, '10 mm', 'l')
# edge captions
text(BW / 2, -1.2, 'TOP edge: USB-C, ext 5 V, debug + spare headers', 'e', 'middle')
text(BW + 1.5, BH / 2, 'RIGHT edge: drivers, laser, spindle', 'e', 'middle', rot=90)
text(-1.5, BH / 2, 'LEFT edge: encoders', 'e', 'middle', rot=-90)

# ------------------------------------------------------------------ notes panel
NOTES = [
    ('Proposed, needs your OK', [
        '100 × 80 mm, 2-layer, 1.6 mm FR-4, 1 oz copper.',
        'JST-XH 2.5 mm for all signal wiring (polarised, locking).',
        '3.5 mm pluggable terminal for ext 5 V; 5.08 mm terminal for J5.',
        '4 × M3 holes, 4 mm from the edges, 7 mm keep-out.']),
    ('RP2350 corner (copy the Pico 2 layout)', [
        'L1 + its caps within 2 mm of VREG_LX / DVDD.',
        'Y1 within 3 mm of XIN/XOUT, GND guard around it.',
        'U3 flash right next to the QSPI pins.',
        '100 nF at every IOVDD / DVDD pin, on the same side.',
        'Exposed pad: via array into solid GND.']),
    ('USB', [
        'J1 → U7 ESD → 27 Ω → U1, short and direct.',
        'D+/D− as a pair, no stubs, avoid vias.']),
    ('Field wiring on the edges, grouped', [
        'Each connector sits next to its own circuit',
        '(buffer, gate, RC filters, pull-ups).',
        'Label every pin on the silkscreen; mark pin 1.']),
    ('Spindle / mains', [
        'Best: keep mains OFF this board. Drive an external',
        'SSR or relay module from J5.',
        'If K1 switches mains: ≥ 8 mm creepage, milled',
        'slot, no copper under the contact side.']),
    ('Ground + noise', [
        'One solid GND pour on both layers, stitching vias.',
        'Relay coil loop (Q1, D1, K1) kept small and away',
        'from Y1 and the USB pair.',
        'Test points: +5V, +3V3, 1V1, GND, SWD.']),
]
ny = OY - 10
svg.append(f'<text x="{NOTES_X}" y="{ny}" class="h">Layout notes</text>')
ny += 26
for title, lines in NOTES:
    svg.append(f'<text x="{NOTES_X}" y="{ny}" class="nt">{esc(title)}</text>')
    ny += 18
    for ln in lines:
        svg.append(f'<text x="{NOTES_X + 10}" y="{ny}" class="n">{esc(ln)}</text>')
        ny += 16
    ny += 10

head = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W_TOTAL}" height="{H_TOTAL}" viewBox="0 0 {W_TOTAL} {H_TOTAL}">',
        '<style>text{font-family:"Segoe UI",Arial,sans-serif}.T{font-size:21px;font-weight:700}.s{font-size:13px;fill:#4b5563}'
        '.z{font-size:12px;font-weight:700}.r{font-size:10.5px;font-weight:700}.l{font-size:9.5px;fill:#334155}'
        '.e{font-size:11px;font-weight:600;fill:#334155}.d{font-size:12px;font-weight:600}.h{font-size:16px;font-weight:700}'
        '.nt{font-size:12.5px;font-weight:700;fill:#1e3a8a}.n{font-size:12px;fill:#111}</style>',
        f'<rect width="{W_TOTAL}" height="{H_TOTAL}" fill="#fff"/>',
        '<text x="20" y="32" class="T">CNC controller board: preliminary PCB floor plan (top view, to scale)</text>',
        '<text x="20" y="54" class="s">Zones and rough part footprints only, not a layout. Refs match 5_controller_board. Red dot = pin 1. Dashed circles = mounting-hole keep-outs.</text>']
open(OUT, 'w', encoding='utf-8').write('\n'.join(head + svg + ['</svg>']))
print('wrote', OUT, W_TOTAL, 'x', H_TOTAL)
