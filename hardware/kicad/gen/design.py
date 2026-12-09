"""CNC controller board (bare RP2350A): the whole circuit as data.

One source of truth: make_sch.py draws the KiCad schematic from it and make_pcb.py builds the PCB.
Each part: ref, symbol (lib:name), value, footprint, {pin number: net}, optional unit map, mpn, dnp.
The RP2350 core circuit follows Raspberry Pi's "RP2350A Minimal" reference design (RP-006440-DD-2).
"""

P3, P5, G, P11 = "+3V3", "+5V", "GND", "+1V1"

FP = {
    "R0402": "Resistor_SMD:R_0402_1005Metric", "C0402": "Capacitor_SMD:C_0402_1005Metric",
    "R0603": "Resistor_SMD:R_0603_1608Metric", "C0603": "Capacitor_SMD:C_0603_1608Metric",
    "C0805": "Capacitor_SMD:C_0805_2012Metric", "LED": "LED_SMD:LED_0603_1608Metric",
}

PARTS = []
_n = {"R": 0, "C": 0}
_g = ["misc"]


def group(name):
    _g[0] = name


def part(ref, sym, value, fp, nets, mpn="", dnp=False, units=None, note=""):
    PARTS.append(dict(group=_g[0], ref=ref, sym=sym, value=value, fp=fp, nets=nets, mpn=mpn, dnp=dnp, units=units, note=note))


def R(value, a, b, size="0603", mpn="", dnp=False, note=""):
    _n["R"] += 1
    part(f"R{_n['R']}", "Device:R", value, FP["R" + size], {"1": a, "2": b}, mpn, dnp, note=note)


def C(value, a, b=G, size="0603", mpn="", note=""):
    _n["C"] += 1
    fp = FP["C0805"] if size == "0805" else FP["C" + size]
    part(f"C{_n['C']}", "Device:C", value, fp, {"1": a, "2": b}, mpn, note=note)


# ---------------------------------------------------------------- MCU (RP2350A, QFN-60)
group("MCU")
GPIO = {  # GPIO -> net  (PINMAP.md v0.2: I2C0 on GPIO24/25, status LED on GPIO23, GPIO29 spare)
    0: "DBG_TX", 1: "DBG_RX", 2: "STEP_X", 3: "DIR_X", 4: "STEP_Y", 5: "DIR_Y", 6: "STEP_Z", 7: "DIR_Z",
    8: "DRV_EN", 9: "SPINDLE", 10: "ENC_X_A", 11: "ENC_X_B", 12: "ENC_Y_A", 13: "ENC_Y_B", 14: "ENC_Z_A",
    15: "ENC_Z_B", 16: "LIM_X_MIN", 17: "LIM_X_MAX", 18: "LIM_Y_MIN", 19: "LIM_Y_MAX", 20: "LIM_Z_MIN",
    21: "LIM_Z_MAX", 22: "ESTOP", 23: "STATUS_LED", 24: "I2C_SDA", 25: "I2C_SCL", 26: "ENCLOSURE",
    27: "LASER_PWM", 28: "LASER_EN", 29: "SPARE_ADC3",
}
GPIO_PIN = {0: 2, 1: 3, 2: 4, 3: 5, 4: 7, 5: 8, 6: 9, 7: 10, 8: 12, 9: 13, 10: 14, 11: 15, 12: 16, 13: 17,
            14: 18, 15: 19, 16: 27, 17: 28, 18: 29, 19: 31, 20: 32, 21: 33, 22: 34, 23: 35, 24: 36, 25: 37,
            26: 40, 27: 41, 28: 42, 29: 43}
u1 = {str(GPIO_PIN[g]): n for g, n in GPIO.items()}
u1.update({p: P3 for p in ("1", "11", "20", "30", "38", "45")})          # IOVDD x6
u1.update({p: P11 for p in ("6", "23", "39", "50")})                     # DVDD x3 + VREG_FB
u1.update({"44": P3, "49": P3, "53": P3, "54": P3,                       # ADC_AVDD, VREG_VIN, USB_OTP_VDD, QSPI_IOVDD
           "46": "VREG_AVDD", "47": G, "48": "VREG_LX",
           "21": "XIN", "22": "XOUT", "24": "SWCLK", "25": "SWDIO", "26": "RUN",
           "51": "USB_DM", "52": "USB_DP",
           "55": "QSPI_SD3", "56": "QSPI_SCLK", "57": "QSPI_SD0", "58": "QSPI_SD2", "59": "QSPI_SD1",
           "60": "QSPI_SS", "61": G})
part("U1", "CNC_Board:RP2350A", "RP2350A", "CNC_Board:RP2350-QFN-60-1EP_7x7_P0.4mm_EP3.4x3.4mm_ThermalVias",
     u1, "RP2350A")

# decoupling, as the reference design (0402 so they sit right at the pins)
for _ in range(6):
    C("100n", P3, size="0402", mpn="CL05B104KO5NNNC", note="IOVDD")
C("100n", P3, size="0402", mpn="CL05B104KO5NNNC", note="QSPI_IOVDD / USB_OTP_VDD")
C("100n", P3, size="0402", mpn="CL05B104KO5NNNC", note="ADC_AVDD")
C("4.7u", P3, size="0402", mpn="CL05A475MP5NRNC", note="VREG_VIN")
C("10u", P3, size="0805", mpn="CL21A106KAYNNNC", note="+3V3 bulk at the MCU")
C("4.7u", P11, size="0402", mpn="CL05A475MP5NRNC", note="DVDD")
C("4.7u", P11, size="0402", mpn="CL05A475MP5NRNC", note="DVDD")
C("100n", P11, size="0402", mpn="CL05B104KO5NNNC", note="DVDD")
C("100n", P11, size="0402", mpn="CL05B104KO5NNNC", note="DVDD")
part("L1", "Device:L", "3.3u", "CNC_Board:L_pol_2016", {"1": P11, "2": "VREG_LX"}, "AOTA-B201610S3R3-101-T")
R("33", P3, "VREG_AVDD", size="0402", mpn="RC0402FR-0733RL")
C("4.7u", "VREG_AVDD", size="0402", mpn="CL05A475MP5NRNC", note="VREG_AVDD")

# crystal (Abracon ABM8-272-T3, as the Pico 2)
part("Y1", "Device:Crystal_GND24", "12MHz", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
     {"1": "XIN", "2": G, "3": "XOUT_R", "4": G}, "ABM8-272-T3")
C("15p", "XIN", size="0402", mpn="CL05C150JB5NNNC")
C("15p", "XOUT_R", size="0402", mpn="CL05C150JB5NNNC")
R("1k", "XOUT", "XOUT_R", size="0402", mpn="RC0402FR-071KL")

# QSPI flash
part("U3", "Memory_Flash:W25Q32JVSS", "W25Q32JVSS", "Package_SO:SOIC-8_5.23x5.23mm_P1.27mm",
     {"1": "QSPI_SS", "2": "QSPI_SD1", "3": "QSPI_SD2", "4": G, "5": "QSPI_SD0", "6": "QSPI_SCLK",
      "7": "QSPI_SD3", "8": P3}, "W25Q32JVSSIQ")
C("100n", P3, size="0402", mpn="CL05B104KO5NNNC", note="flash")

# BOOTSEL and RUN
part("SW1", "Switch:SW_Push", "BOOTSEL", "Button_Switch_SMD:SW_SPST_PTS810", {"1": G, "2": "USB_BOOT"},
     "PTS810 SJM 250 SMTR LFS")
R("1k", "QSPI_SS", "USB_BOOT", size="0402", mpn="RC0402FR-071KL")
part("SW2", "Switch:SW_Push", "RESET", "Button_Switch_SMD:SW_SPST_PTS810", {"1": "RUN_SW", "2": "RUN"},
     "PTS810 SJM 250 SMTR LFS")
R("1k", "RUN_SW", G, size="0402", mpn="RC0402FR-071KL")

# SWD (Raspberry Pi Debug Probe pinout: 1 SC, 2 GND, 3 SD)
part("J3", "Connector_Generic_MountingPin:Conn_01x03_MountingPin", "SWD",
     "Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal",
     {"1": "SWCLK", "2": G, "3": "SWDIO", "MP": G}, "SM03B-SRSS-TB(LF)(SN)")

# ---------------------------------------------------------------- USB-C and power
group("Power")
part("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C",
     "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
     {"A1": G, "A12": G, "B1": G, "B12": G, "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
      "A5": "CC1", "B5": "CC2", "A6": "USB_CONN_DP", "B6": "USB_CONN_DP", "A7": "USB_CONN_DM",
      "B7": "USB_CONN_DM", "A8": None, "B8": None, "S1": "USB_SHIELD"}, "USB4105-GF-A")
R("5.1k", "CC1", G, mpn="RC0603FR-075K1L")
R("5.1k", "CC2", G, mpn="RC0603FR-075K1L")
R("1M", "USB_SHIELD", G, mpn="RC0603FR-071ML")
C("4.7n", "USB_SHIELD", mpn="CL10B472KB8NNNC")
part("U7", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6",
     {"1": "USB_CONN_DP", "6": "USB_CONN_DP", "3": "USB_CONN_DM", "4": "USB_CONN_DM", "2": G, "5": "VBUS_F"},
     "USBLC6-2SC6")
R("27", "USB_CONN_DP", "USB_DP", size="0402", mpn="RC0402FR-0727RL")
R("27", "USB_CONN_DM", "USB_DM", size="0402", mpn="RC0402FR-0727RL")
part("F1", "Device:Polyfuse", "500mA", "Fuse:Fuse_1812_4532Metric", {"1": "VBUS", "2": "VBUS_F"}, "MF-MSMF050-2")

part("J2", "Connector_Generic:Conn_01x02", "EXT 5V",
     "TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-2-3.5-H_1x02_P3.50mm_Horizontal",
     {"1": "EXT_5V", "2": G}, "1984617")
# ideal-diode OR: each LM66100's CE goes to the other supply (TI datasheet, ORing two supplies)
part("D4", "CNC_Board:LM66100", "LM66100", "Package_TO_SOT_SMD:SOT-363_SC-70-6",
     {"1": "VBUS_F", "2": G, "3": "EXT_5V", "4": G, "5": G, "6": P5}, "LM66100DCKR")
part("D5", "CNC_Board:LM66100", "LM66100", "Package_TO_SOT_SMD:SOT-363_SC-70-6",
     {"1": "EXT_5V", "2": G, "3": "VBUS_F", "4": G, "5": G, "6": P5}, "LM66100DCKR")
C("1u", "VBUS_F", mpn="CL10B105KB8NNNC")
C("1u", "EXT_5V", mpn="CL10B105KB8NNNC")
R("100k", "EXT_5V", G, mpn="RC0603FR-07100KL", note="keeps EXT_5V low when unplugged")
C("10u", P5, size="0805", mpn="CL21A106KAYNNNC", note="+5V bulk")

part("U2", "Regulator_Linear:AP2112K-3.3", "AP2112K-3.3", "Package_TO_SOT_SMD:SOT-23-5",
     {"1": P5, "2": G, "3": P5, "4": None, "5": P3}, "AP2112K-3.3TRG1")
C("1u", P5, mpn="CL10B105KB8NNNC", note="LDO in")
C("1u", P3, mpn="CL10B105KB8NNNC", note="LDO out")
C("10u", P3, size="0805", mpn="CL21A106KAYNNNC", note="LDO out bulk")

part("D2", "Device:LED", "PWR", FP["LED"], {"1": G, "2": "LED_PWR_A"}, "APT1608SGC")
R("1k", P3, "LED_PWR_A", mpn="RC0603FR-071KL")
part("D3", "Device:LED", "STATUS", FP["LED"], {"1": G, "2": "LED_STAT_A"}, "APT1608SGC")
R("330", "STATUS_LED", "LED_STAT_A", mpn="RC0603FR-07330RL")

# ---------------------------------------------------------------- stepper drivers (74HCT245, 3.3 V -> 5 V)
group("Drivers")
# 74LS245 symbol pins: 1 A->B, 2..9 = A0..A7, 18..11 = B0..B7, 19 /CE, 10 GND, 20 VCC
drv = ["STEP_X", "DIR_X", "STEP_Y", "DIR_Y", "STEP_Z", "DIR_Z", "DRV_EN"]
u4 = {"1": P5, "19": G, "10": G, "20": P5, "9": G, "11": None}           # A7 (pin 9) unused -> GND, B7 open
for i, s in enumerate(drv):
    u4[str(2 + i)] = s
    u4[str(18 - i)] = s + "_5V"
part("U4", "74xx:74LS245", "74HCT245", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm", u4, "74HCT245PW,118")
C("100n", P5, mpn="CL10B104KB8NNNC", note="U4")
for s in ("STEP_X", "STEP_Y", "STEP_Z"):
    R("4.7k", s, G, mpn="RC0603FR-074K7L", note="no pulses in reset (RP2350-E9)")
R("4.7k", "DRV_EN", G, mpn="RC0603FR-074K7L", note="fit this OR the pull-up: the driver's DISABLED level")
R("4.7k", "DRV_EN", P3, mpn="RC0603FR-074K7L", dnp=True, note="DNP by default (see PINMAP note 3)")
part("J4", "Connector_Generic:Conn_01x10", "DRIVERS", "Connector_JST:JST_XH_B10B-XH-A_1x10_P2.50mm_Vertical",
     {"1": P5, "2": "STEP_X_5V", "3": "DIR_X_5V", "4": "STEP_Y_5V", "5": "DIR_Y_5V", "6": "STEP_Z_5V",
      "7": "DIR_Z_5V", "8": "DRV_EN_5V", "9": G, "10": G}, "B10B-XH-A(LF)(SN)")

# ---------------------------------------------------------------- spindle: low-side switch for an external SSR / relay module
group("Spindle")
R("100", "SPINDLE", "SPINDLE_G", mpn="RC0603FR-07100RL")
R("4.7k", "SPINDLE", G, mpn="RC0603FR-074K7L", note="off in reset")
part("Q1", "Transistor_FET:AO3400A", "AO3400A", "Package_TO_SOT_SMD:SOT-23",
     {"1": "SPINDLE_G", "2": G, "3": "SPINDLE_SW"}, "AO3400A")
part("D1", "Device:D_Schottky", "SS14", "Diode_SMD:D_SMA", {"1": P5, "2": "SPINDLE_SW"}, "SS14",
     note="flyback, if a relay coil is wired to J5")
part("J5", "Connector_Generic:Conn_01x02", "SPINDLE SSR",
     "TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-2-3.5-H_1x02_P3.50mm_Horizontal",
     {"1": P5, "2": "SPINDLE_SW"}, "1984617")

# ---------------------------------------------------------------- encoders (5 V logic) -> 74LVC14A (3.3 V, 5 V-tolerant Schmitt inputs) -> MCU
group("Encoders")
BUF = {}   # buffer unit pins: input -> output (74HC14 symbol units A..F)
for j, ax in zip(("J6", "J7", "J8"), "XYZ"):
    part(j, "Connector_Generic:Conn_01x04", f"ENC {ax}", "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical",
         {"1": P5, "2": G, "3": f"ENC_{ax}_A_IN", "4": f"ENC_{ax}_B_IN"}, "B4B-XH-A(LF)(SN)")
    for ch in "AB":
        R("4.7k", f"ENC_{ax}_{ch}_IN", P5, mpn="RC0603FR-074K7L", note="pull-up to 5 V (open-collector encoders)")
        R("100", f"ENC_{ax}_{ch}_IN", f"ENC_{ax}_{ch}_5V", mpn="RC0603FR-07100RL")
# 6 Schmitt inverters, one per signal. Both A and B are inverted, so the quadrature order (direction) is unchanged.
u8 = {"14": P3, "7": G}
for (i, o), sig in zip([("1", "2"), ("3", "4"), ("5", "6"), ("9", "8"), ("11", "10"), ("13", "12")],
                       ["ENC_X_A", "ENC_X_B", "ENC_Y_A", "ENC_Y_B", "ENC_Z_A", "ENC_Z_B"]):
    u8[i] = sig + "_5V"
    u8[o] = sig
part("U8", "74xx:74HC14", "74LVC14A", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm", u8, "74LVC14APW,118",
     note="3.3 V supply, 5 V-tolerant inputs: 5 V encoder -> 3.3 V GPIO")
C("100n", P3, mpn="CL10B104KB8NNNC", note="U8")

# ---------------------------------------------------------------- switch inputs: NC to GND, 10k pull-up, 1k + 100n (~1 ms)
group("Switches")
SWITCHES = [("J10", "LIM_X_MIN", "X MIN"), ("J11", "LIM_X_MAX", "X MAX"), ("J12", "LIM_Y_MIN", "Y MIN"),
            ("J13", "LIM_Y_MAX", "Y MAX"), ("J14", "LIM_Z_MIN", "Z MIN"), ("J15", "LIM_Z_MAX", "Z MAX"),
            ("J16", "ESTOP", "E-STOP"), ("J18", "ENCLOSURE", "ENCLOSURE")]
for j, net, label in SWITCHES:
    part(j, "Connector_Generic:Conn_01x02", label, "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
         {"1": net + "_IN", "2": G}, "B2B-XH-A(LF)(SN)")
    R("10k", net + "_IN", P3, mpn="RC0603FR-0710KL")
    R("1k", net + "_IN", net, mpn="RC0603FR-071KL")
    C("100n", net, mpn="CL10B104KB8NNNC")

# ---------------------------------------------------------------- hardware laser gate (5 V logic)
group("Laser gate")
# 74HC14 symbol units: A 1->2, B 3->4, C 5->6, D 9->8, E 11->10, F 13->12, G power (14 VCC, 7 GND)
part("U5", "74xx:74HC14", "74HCT14", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
     {"1": "ESTOP", "2": "ESTOP_OK", "3": "ENCLOSURE", "4": "ENCL_OK", "5": G, "6": None, "9": G, "8": None,
      "11": G, "10": None, "13": G, "12": None, "14": P5, "7": G}, "74HCT14PW,118")
# 74LS11 symbol units: A (1,2,13 -> 12), B (3,4,5 -> 6), C (9,10,11 -> 8), D power
part("U6", "74xx:74LS11", "74HCT11", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
     {"1": "LASER_EN", "2": "ESTOP_OK", "13": "ENCL_OK", "12": "LASER_EN_G",
      "3": "LASER_PWM", "4": "LASER_EN_G", "5": "LASER_EN_G", "6": "LASER_PWM_G",
      "9": G, "10": G, "11": G, "8": None, "14": P5, "7": G}, "74HCT11PW,118")
C("100n", P5, mpn="CL10B104KB8NNNC", note="U5")
C("100n", P5, mpn="CL10B104KB8NNNC", note="U6")
R("4.7k", "LASER_PWM", G, mpn="RC0603FR-074K7L", note="off in reset")
R("4.7k", "LASER_EN", G, mpn="RC0603FR-074K7L", note="off in reset")
part("J19", "Connector_Generic:Conn_01x03", "LASER", "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical",
     {"1": "LASER_PWM_G", "2": "LASER_EN_G", "3": G}, "B3B-XH-A(LF)(SN)")

# ---------------------------------------------------------------- I2C (Qwiic / STEMMA QT), debug UART, spare
group("I2C, UART, spare")
part("J20", "Connector_Generic_MountingPin:Conn_01x04_MountingPin", "I2C (Qwiic)",
     "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
     {"1": G, "2": P3, "3": "I2C_SDA", "4": "I2C_SCL", "MP": G}, "SM04B-SRSS-TB(LF)(SN)")
R("4.7k", "I2C_SDA", P3, mpn="RC0603FR-074K7L")
R("4.7k", "I2C_SCL", P3, mpn="RC0603FR-074K7L")
part("J9", "Connector_Generic:Conn_01x03", "UART", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
     {"1": "DBG_TX", "2": "DBG_RX", "3": G}, "61300311121")
part("J17", "Connector_Generic:Conn_01x03", "SPARE", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
     {"1": "SPARE_ADC3", "2": P3, "3": G}, "61300311121")

group("Mounting")
for i in range(1, 5):
    part(f"H{i}", "Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad", {"1": G})

POWER_NETS = [G, P3, P5, P11]
