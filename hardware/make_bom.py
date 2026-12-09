"""Bill of materials for the CNC controller board (bare RP2350A), from diagrams/5_controller_board + 6_pcb_floorplan.

Run:  python make_bom.py   → BOM.csv, BOM.md (and BOM.xlsx if openpyxl is installed), next to this file.
Links are distributor SEARCHES by exact manufacturer part number (MPN): they keep working when product pages
move. Passives are a typical choice; any equivalent with the same value, size, voltage and dielectric is fine.
Status: preliminary. Part choices marked "proposed" in NOTES.md still need the user's OK.
"""
import csv
import os
from urllib.parse import quote_plus

HERE = os.path.dirname(os.path.abspath(__file__))


def links(mpn, extra=None):
    q = quote_plus(mpn)
    out = {'DigiKey': f'https://www.digikey.com/en/products/result?keywords={q}',
           'Mouser': f'https://www.mouser.com/c/?q={q}',
           'LCSC': f'https://www.lcsc.com/search?q={q}'}
    if extra:
        out.update(extra)
    return out


RPI = {'Raspberry Pi (official)': 'https://www.raspberrypi.com/products/rp2350/'}

# (group, refs, qty, description, value, package, manufacturer, MPN, note, extra links)
ROWS = [
    # ---------------------------------------------------------------- ICs
    ('ICs', 'U1', 1, 'Microcontroller, 2× Cortex-M33, 520 KB SRAM, 3 PIO', 'RP2350A', 'QFN-60 7×7 mm', 'Raspberry Pi', 'RP2350A', 'Also sold in reels via approved resellers; search "RP2350A"', RPI),
    ('ICs', 'U3', 1, 'QSPI NOR flash, 32 Mbit (4 MB), 3.3 V', 'W25Q32JV', 'SOIC-8 208 mil', 'Winbond', 'W25Q32JVSSIQ', 'For 16 MB use W25Q128JVSIQ', None),
    ('ICs', 'U2', 1, 'LDO regulator 3.3 V, 600 mA', 'AP2112K-3.3', 'SOT-23-5', 'Diodes Inc.', 'AP2112K-3.3TRG1', 'Proposed. 1 A option: TI TLV75733PDBVR', None),
    ('ICs', 'D4, D5', 2, 'Ideal diode (power OR of USB and ext 5 V)', 'LM66100', 'SC-70-6', 'Texas Instruments', 'LM66100DCKR', 'Proposed. Cheaper option: 2 × SS14 Schottky', None),
    ('ICs', 'U7', 1, 'USB ESD protection, 2 lines + VBUS', 'USBLC6-2', 'SOT-23-6', 'STMicroelectronics', 'USBLC6-2SC6', 'Proposed', None),
    ('ICs', 'U4', 1, 'Octal bus transceiver: 3.3 V → 5 V STEP/DIR/EN', '74HCT245', 'TSSOP-20', 'Nexperia', '74HCT245PW,118', 'Use 74ACT245 if the drivers need > 10 mA per input', None),
    ('ICs', 'U5', 1, 'Hex Schmitt inverter (laser gate: ESTOP_OK, ENCL_OK)', '74HCT14', 'TSSOP-14', 'Nexperia', '74HCT14PW,118', '', None),
    ('ICs', 'U6', 1, 'Triple 3-input AND (laser gate EN_G, PWM_G)', '74HCT11', 'TSSOP-14', 'Nexperia', '74HCT11PW,118', '', None),
    ('ICs', 'Q1', 1, 'N-MOSFET, logic level (relay driver)', 'AO3400A', 'SOT-23', 'Alpha & Omega', 'AO3400A', 'Proposed', None),
    # ---------------------------------------------------------------- clock / power magnetics / protection
    ('Clock & power', 'Y1', 1, 'Crystal 12 MHz (same part as the Pico 2)', '12 MHz', '3.2 × 2.5 mm', 'Abracon', 'ABM8-272-T3', 'Check its CL against the 15 pF load caps', None),
    ('Clock & power', 'L1', 1, 'Inductor 3.3 µH for the RP2350 core regulator (Pico 2 part)', '3.3 µH', '2016 (2.0 × 1.6 mm)', 'Abracon', 'AOTA-B201610S3R3-101-T', 'Shielded, low DCR. Check against the RP2350 datasheet', None),
    ('Clock & power', 'F1', 1, 'PTC resettable fuse, 0.5 A hold (USB VBUS)', '0.5 A', '1812', 'Bourns', 'MF-MSMF050-2', '', None),
    ('Clock & power', 'D1', 1, 'Schottky diode, relay-coil flyback', 'SS14', 'SMA (DO-214AC)', 'onsemi', 'SS14', '', None),
    ('Clock & power', 'K1', 1, 'Relay 5 V coil, SPDT 10 A (spindle)', 'G5LE-1 5 V', 'through-hole', 'Omron', 'G5LE-1 DC5', 'Only if the spindle is switched on this board. Recommended: external SSR/relay module instead', None),
    # ---------------------------------------------------------------- switches + LEDs
    ('Switches & LEDs', 'SW1, SW2', 2, 'Tactile switch SMD (BOOTSEL, RUN)', '—', '3.5 × 2.9 mm', 'C&K', 'PTS810 SJM 250 SMTR LFS', '', None),
    ('Switches & LEDs', 'D2, D3', 2, 'LED green (power, status)', 'green', '0603', 'Kingbright', 'APT1608SGC', '', None),
    # ---------------------------------------------------------------- connectors (board side)
    ('Connectors', 'J1', 1, 'USB-C receptacle, USB 2.0, 16-pin SMD', '—', 'SMD + TH legs', 'GCT', 'USB4105-GF-A', '', None),
    ('Connectors', 'J2', 1, 'Screw terminal 2-pos, 3.5 mm (ext 5 V in)', '—', 'TH', 'Phoenix Contact', '1984617', 'PT 1,5/ 2-3,5-H', None),
    ('Connectors', 'J5', 1, 'Screw terminal 2-pos, 5.08 mm (spindle relay contacts)', '—', 'TH', 'Phoenix Contact', '1715721', 'MKDS 1,5/ 2-5,08', None),
    ('Connectors', 'J3', 1, 'JST-SH 3-pin, side entry (SWD, Raspberry Pi Debug Probe)', '—', 'SMD', 'JST', 'SM03B-SRSS-TB(LF)(SN)', '', None),
    ('Connectors', 'J4', 1, 'JST-XH 10-pin header, top entry (stepper drivers)', '—', 'TH 2.5 mm', 'JST', 'B10B-XH-A(LF)(SN)', '', None),
    ('Connectors', 'J6, J7, J8', 3, 'JST-XH 4-pin header (encoders X/Y/Z)', '—', 'TH 2.5 mm', 'JST', 'B4B-XH-A(LF)(SN)', '', None),
    ('Connectors', 'J19', 1, 'JST-XH 3-pin header (laser)', '—', 'TH 2.5 mm', 'JST', 'B3B-XH-A(LF)(SN)', '', None),
    ('Connectors', 'J10–J16, J18', 8, 'JST-XH 2-pin header (6 limits, E-stop, enclosure)', '—', 'TH 2.5 mm', 'JST', 'B2B-XH-A(LF)(SN)', '', None),
    ('Connectors', 'J9', 1, 'Pin header 1×3, 2.54 mm (debug UART)', '—', 'TH', 'Würth Elektronik', '61300311121', '', None),
    ('Connectors', 'J17', 1, 'Pin header 1×5, 2.54 mm (spare GPIO)', '—', 'TH', 'Würth Elektronik', '61300511121', '', None),
    # ---------------------------------------------------------------- capacitors
    ('Capacitors', 'C (decoupling, RC inputs, logic)', 25, 'Ceramic 100 nF 50 V X7R', '100 nF', '0603', 'Samsung', 'CL10B104KB8NNNC', '6× IOVDD, QSPI_IOVDD, USB_OTP_VDD, ADC_AVDD, 3× DVDD, flash, U4–U6, RUN, 8 RC inputs', None),
    ('Capacitors', 'C (VREG_VIN, DVDD, VREG_AVDD)', 3, 'Ceramic 4.7 µF 16 V X5R', '4.7 µF', '0603', 'Samsung', 'CL10A475KO8NNNC', '', None),
    ('Capacitors', 'C (bulk 3V3, 5 V, LDO out)', 3, 'Ceramic 10 µF 25 V X5R', '10 µF', '0805', 'Samsung', 'CL21A106KAYNNNC', '', None),
    ('Capacitors', 'C (LDO in/out)', 2, 'Ceramic 1 µF 50 V X7R', '1 µF', '0603', 'Samsung', 'CL10B105KB8NNNC', '', None),
    ('Capacitors', 'C (crystal load)', 2, 'Ceramic 15 pF 50 V C0G', '15 pF', '0603', 'Samsung', 'CL10C150JB8NNNC', '', None),
    ('Capacitors', 'C (USB shield)', 1, 'Ceramic 4.7 nF 50 V X7R', '4.7 nF', '0603', 'Samsung', 'CL10B472KB8NNNC', 'Shield to GND, with the 1 MΩ', None),
    # ---------------------------------------------------------------- resistors (1 %, 0603)
    ('Resistors', 'R (USB D+/D−)', 2, 'Resistor 27 Ω 1 %', '27 Ω', '0603', 'Yageo', 'RC0603FR-0727RL', '', None),
    ('Resistors', 'R (CC1, CC2)', 2, 'Resistor 5.1 kΩ 1 %', '5.1 kΩ', '0603', 'Yageo', 'RC0603FR-075K1L', '', None),
    ('Resistors', 'R (XOUT, BOOTSEL, PWR LED, 8 × RC series)', 11, 'Resistor 1 kΩ 1 %', '1 kΩ', '0603', 'Yageo', 'RC0603FR-071KL', '', None),
    ('Resistors', 'R (8 × switch pull-ups, RUN, ADC3 divider)', 10, 'Resistor 10 kΩ 1 %', '10 kΩ', '0603', 'Yageo', 'RC0603FR-0710KL', '', None),
    ('Resistors', 'R (6 × encoder pull-ups, 7 × safe-state pulls)', 13, 'Resistor 4.7 kΩ 1 %', '4.7 kΩ', '0603', 'Yageo', 'RC0603FR-074K7L', 'Pull-downs must be ≤ 8.2 kΩ (RP2350-E9)', None),
    ('Resistors', 'R (VREG_AVDD, ADC_AVDD filters)', 2, 'Resistor 33 Ω 1 %', '33 Ω', '0603', 'Yageo', 'RC0603FR-0733RL', '', None),
    ('Resistors', 'R (Q1 gate, 6 × encoder series)', 7, 'Resistor 100 Ω 1 %', '100 Ω', '0603', 'Yageo', 'RC0603FR-07100RL', 'Encoder series resistors are optional', None),
    ('Resistors', 'R (status LED)', 1, 'Resistor 330 Ω 1 %', '330 Ω', '0603', 'Yageo', 'RC0603FR-07330RL', '', None),
    ('Resistors', 'R (USB shield)', 1, 'Resistor 1 MΩ 1 %', '1 MΩ', '0603', 'Yageo', 'RC0603FR-071ML', '', None),
    ('Resistors', 'R (ADC3 24 V sense, top)', 1, 'Resistor 100 kΩ 1 %', '100 kΩ', '0603', 'Yageo', 'RC0603FR-07100KL', 'Optional', None),
    # ---------------------------------------------------------------- cable side (not on the PCB)
    ('Cable side (mating parts)', 'for J10–J16, J18', 8, 'JST-XH housing 2-pos', '—', '—', 'JST', 'XHP-2', '', None),
    ('Cable side (mating parts)', 'for J19', 1, 'JST-XH housing 3-pos', '—', '—', 'JST', 'XHP-3', '', None),
    ('Cable side (mating parts)', 'for J6–J8', 3, 'JST-XH housing 4-pos', '—', '—', 'JST', 'XHP-4', '', None),
    ('Cable side (mating parts)', 'for J4', 1, 'JST-XH housing 10-pos', '—', '—', 'JST', 'XHP-10', '', None),
    ('Cable side (mating parts)', 'all XH housings', 50, 'JST-XH crimp contact, 22–28 AWG', '—', '—', 'JST', 'SXH-001T-P0.6', '41 needed + spares. Needs an XH crimp tool', None),
    ('Cable side (mating parts)', 'J3', 1, 'SWD cable (comes with the Debug Probe)', '—', '—', 'Raspberry Pi', 'Raspberry Pi Debug Probe', 'Programming / debugging', {'Raspberry Pi (official)': 'https://www.raspberrypi.com/products/debug-probe/'}),
    # ---------------------------------------------------------------- optional prototyping
    ('Optional: prototyping', '—', 1, 'Pico 2 board, to develop firmware before the PCB exists', '—', 'module', 'Raspberry Pi', 'Raspberry Pi Pico 2', 'Same RP2350A; PINMAP.md GPIOs match', {'Raspberry Pi (official)': 'https://www.raspberrypi.com/products/raspberry-pi-pico-2/'}),
]

HEAD = ['#', 'Group', 'Refs', 'Qty', 'Description', 'Value', 'Package', 'Manufacturer', 'MPN', 'Note', 'DigiKey', 'Mouser', 'LCSC', 'Other']


def table():
    out = []
    for i, (g, refs, q, desc, val, pkg, mfr, mpn, note, extra) in enumerate(ROWS, 1):
        L = links(mpn) if mfr != 'Raspberry Pi' or mpn == 'RP2350A' else {}
        if extra:
            L.update(extra)
        other = '; '.join(f'{k}: {v}' for k, v in L.items() if k not in ('DigiKey', 'Mouser', 'LCSC'))
        out.append([i, g, refs, q, desc, val, pkg, mfr, mpn, note, L.get('DigiKey', ''), L.get('Mouser', ''), L.get('LCSC', ''), other])
    return out


rows = table()
with open(os.path.join(HERE, 'BOM.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(HEAD)
    w.writerows(rows)

md = ['# BOM: CNC controller board (bare RP2350A), preliminary',
      '',
      'Generated by `make_bom.py` from `diagrams/5_controller_board` and `diagrams/6_pcb_floorplan`. Also in `BOM.csv` / `BOM.xlsx`.',
      '',
      '- **Links** are distributor searches by exact MPN (DigiKey, Mouser, LCSC). Check stock, package and price when ordering.',
      '- **Passives** are a typical choice: any equivalent with the same value, size, voltage and dielectric is fine.',
      '- **Proposed** parts (LDO, ideal diodes, ESD, MOSFET, relay, connector families) still need your OK. See `NOTES.md`.',
      '- Buy ~10 % extra of the 0603 passives; they get lost.',
      '']
cur = None
for r in rows:
    if r[1] != cur:
        cur = r[1]
        md += ['', f'## {cur}', '', '| Refs | Qty | Description | Value | Package | Manufacturer | MPN | Buy | Note |', '|---|---|---|---|---|---|---|---|---|']
    buy = ' · '.join(f'[{k}]({v})' for k, v in (('DigiKey', r[10]), ('Mouser', r[11]), ('LCSC', r[12])) if v)
    if r[13]:
        buy += (' · ' if buy else '') + ' · '.join(f'[{k}]({v})' for k, v in (p.split(': ', 1) for p in r[13].split('; ')))
    md.append(f'| {r[2]} | {r[3]} | {r[4]} | {r[5]} | {r[6]} | {r[7]} | `{r[8]}` | {buy} | {r[9]} |')
board = sum(r[3] for r in rows if not r[1].startswith(('Cable', 'Optional')))
lines = sum(1 for r in rows if not r[1].startswith(('Cable', 'Optional')))
md += ['', f'**On the PCB:** {lines} line items, {board} parts. Plus the PCB itself (100 × 80 mm, 2-layer, 1.6 mm, see the floor plan).', '']
open(os.path.join(HERE, 'BOM.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = Workbook()
    ws = wb.active
    ws.title = 'BOM'
    ws.append(HEAD)
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF')
        c.fill = PatternFill('solid', fgColor='1E40AF')
    for r in rows:
        ws.append(r)
        for col in (11, 12, 13):
            cell = ws.cell(row=ws.max_row, column=col)
            if cell.value:
                cell.hyperlink = cell.value
                cell.value = ['DigiKey', 'Mouser', 'LCSC'][col - 11]
                cell.font = Font(color='1D4ED8', underline='single')
    for col, wdt in zip('ABCDEFGHIJKLMN', (4, 18, 26, 5, 46, 11, 16, 18, 26, 44, 9, 9, 9, 50)):
        ws.column_dimensions[col].width = wdt
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(vertical='top', wrap_text=c.column in (3, 5, 10))
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions
    wb.save(os.path.join(HERE, 'BOM.xlsx'))
    xl = ' + BOM.xlsx'
except ImportError:
    xl = ' (no openpyxl: skipped BOM.xlsx)'
print(f'{len(rows)} lines, {board} parts on the PCB -> BOM.csv + BOM.md{xl}')
