"""Single source of truth for ailink-hv2 (v2.0) mechanical, pinout and BOM constants.

Pure data plus small rectangle helpers; must not import pcbnew so that
netlist-only tools can use it cleanly. Rectangles are (x0, y0, x1, y1) in mm.
"""

PROJECT_NAME = "ailink-hv2"
REVISION = "v2.0"
SILK_VERSION = f"ailink {REVISION}"
ENIG_GROUP = f"huan · {SILK_VERSION}"
COPPER_CLEARANCE_MM = 0.10  # Same-layer, different-net copper; USB diff gap is 0.15 mm.

# 32 x 18 mm, R2 corners, 4-layer, 1.6 mm nominal thickness.
X0, Y0, X1, Y1 = 100.0, 101.0, 132.0, 119.0
CORNER_R = 2.0
MCU_CENTER = (117.0, 110.0)

# (header, first logical GPIO); pin numbers ascend within each bank.
GPIO_BANKS = (("J4", 0), ("J3", 4))
HEADER_Y = tuple(103.65 + 2.54 * i for i in range(6))

# J2 2x6 straddle header: (pin, net, face, silk label).
# Odd pins are the front row (UART), even pins the back row (SWD + current-limited power).
J2_PINS = (
    (1, 'TX2_J', 'F', 'TX2'),      (2, '+5V_OUT', 'B', '5V'),
    (3, 'RX2_J', 'F', 'RX2'),      (4, 'T_nRESET_J', 'B', 'nRST'),
    (5, 'GND', 'F', 'GND'),        (6, '+3V3_OUT', 'B', '3V3'),
    (7, 'TX1_J', 'F', 'TX1'),      (8, 'T_SWCLK_J', 'B', 'CLK'),
    (9, 'RX1_J', 'F', 'RX1'),      (10, 'T_SWDIO_J', 'B', 'DIO'),
    (11, 'GND', 'F', 'GND'),       (12, 'GND', 'B', 'GND'),
)

# Activity LED -> protected signal beside it; derive physical rows from J2_PINS.
UART_LED_PINS = {ref: next(pin for pin, net, *_ in J2_PINS if net == signal)
                 for ref, signal in zip(('D10', 'D11', 'D12', 'D13'),
                                        ('TX1_J', 'RX1_J', 'TX2_J', 'RX2_J'))}

# J6 backside factory UART0 ISP / boot / reset pogo contacts (moved inward from board edge).
SERVICE_PITCH_MM = 1.27
J6_PINS = {
    '+3V3': 1,
    'GND': 2,
    'ISP_UART0_TX_J': 3,
    'ISP_UART0_RX_J': 4,
    'MCU_RESETN': 5,
    'BOOT0': 6,
}

# J7 backside reserved 4-wire JTAG / SPI0 dual-use test pads.
J7_PINS = {
    'JTAG_TDO_SPI0_CS': 1,
    'JTAG_TDI_SPI0_SCK': 2,
    'JTAG_TCK_SPI0_MISO': 3,
    'JTAG_TMS_SPI0_MOSI': 4,
}

# Reviewed, centred via drills inside named lands (non-VIPPO: U1 EP uses open/tented
# regular vias with backside keepout, approved separately on U1 pad 49).
APPROVED_DRILLED_PADS = {
    'J1': {'A1', 'B12', 'A4', 'B9', 'A9', 'B4', 'A12', 'B1'},
    'J2': {'11', '12'},
    'U1': {'49'},
}


def j2_row(pin):
    """HEADER_Y index of a J2 pin (pins 1/2 share the first row)."""
    return (pin - 1) // 2


# Key MPNs (locked user-selected parts + frozen HV2 additions).
MCU_MPN = 'HPM5301IEG1'
DCDC_L_MPN = 'WPN201610H4R7MT'
XTAL_MPN = 'X322524MLB4SI'
LIM_SW_MPN = 'SGM2593DXTDI6G/TR'
LIM_OUT_MPN = 'CL21A476MQYNNNE'
# Fixed ILIM: kΩ, fitted MPN, LCSC. SGM2593D Rev.B.2 eq. (1), typical only.
LIMIT_RESISTORS = {'R36': (24, '0402WGF2402TCE', 'C25769'),
                   'R37': (47, '0402WGF4702TCE', 'C25792')}
LIMIT_TYP_MA = {ref: round(6612 / kohm**0.982) for ref, (kohm, *_) in LIMIT_RESISTORS.items()}

STATUS_MPN = 'WS2812B-2020-V6'
VBUS_ESD_MPN = 'H5VL10B'
USB_ESD_MPN = 'USBLC6-2P6(UMW)'
TARGET_ESD_MPN = 'TPD4S010DQAR-N'
LDO_MPN = 'BCT2057ELT33-TR'
LDO_CAP_MPN = 'CL10A475KO8NNNC'
PACK_MPN = '4D02WGJ0101TCE'
SERVICE_R_MPN = '0402WGF2200TCE'

# Isolated elements A-D: MCU pad n, connector/ESD pad 9-n. RN1.D is unused.
PACK_SIGNALS = {
    'RN1': ('T_SWDIO', 'T_SWCLK', 'T_nRESET'),
    'RN2': ('RX1', 'TX1', 'RX2', 'TX2'),
    'RN3': ('TGPIO3', 'TGPIO2', 'TGPIO1', 'TGPIO0'),
    'RN4': tuple(f'TGPIO{i}' for i in range(4, 8)),
}

# Footprint sources by role. Stock KiCad footprints are republished as
# ailink:Product_* variants by gen_product_lib.py so assembly outlines live on Fab.
FP = {
    "R": "Resistor_SMD:R_0402_1005Metric",
    "C0402": "Capacitor_SMD:C_0402_1005Metric",
    "C": "Capacitor_SMD:C_0603_1608Metric",
    "MCU": "Package_DFN_QFN:QFN-48-1EP_6x6mm_P0.4mm_EP4.2x4.2mm",
    "XTAL": "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
    "DCDC_L": "Inductor_SMD:L_Murata_DFE201610P",
    "LDO": "ailink:BCT2057_DFN2x2-6L",
    "LIM_SW": "ailink:SGM2593D_TDFN2x2-6AL",
    "C0805": "Capacitor_SMD:C_0805_2012Metric",
    "PACK": "Resistor_SMD:R_Array_Convex_4x0402",
    "USB_ESD": "Package_TO_SOT_SMD:SOT-563",
    "TARGET_ESD": "ailink:BORN_DFN2510-10L",
    "TVS": "ailink:H5VL10B_DFN1006-2L",
    "FB": "Inductor_SMD:L_0603_1608Metric",
    "USBC": "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
    "H1X4": "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
    "RGB": "LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm",
    "LED": "LED_SMD:LED_0603_1608Metric",
    "PWR_LED": "ailink:LED_KT-0603G",
    "STRADDLE": "ailink:Header_2x06_P2.54mm_Straddle",
    "SERVICE": "ailink:Service_2x03_P1.27mm",
    "EXT_JTAG": "ailink:Service_1x04_P1.27mm",
}


def product_footprint_id(source):
    """Project-library id of a footprint; product variants keep vendor geometry."""
    if source.startswith('ailink:'):
        return source
    return 'ailink:Product_' + source.split(':', 1)[1]


# Backside component keepout under U1 QFN48 2x2 non-VIPPO GND via array (vias at +-0.725 mm, clear of 9-window F.Paste).
U1_EP_REAR_KEEPOUT = (MCU_CENTER[0] - 1.55, MCU_CENTER[1] - 1.55,
                      MCU_CENTER[0] + 1.55, MCU_CENTER[1] + 1.55)
# 24 MHz passive crystal Y1 body keepout on F.Cu (front-mounted at 110.85, 103.85, rot=-90°, 2.5 x 3.2 mm).
XTAL_BODY = (109.4, 102.05, 112.3, 105.65)

# Check the supply trunks at their connectors and distribution capacitors.
# All three DFNs use pins 6/1 for IN/OUT and pin 4 for the EN tap.
MAIN_TRUNK_PADS = (
    ("J1", "A4"), ("J1", "A9"), ("C1", "1"), ("C15", "1"),
    ("C2", "1"), ("C17", "1"), ("J2", "2"), ("J2", "6"),
)
POWER_DFNS = ("U3", "U4", "U5")

# Inner-plane nets and global power rails.
PLANE_NETS = ('GND', '+3V3')
GLOBAL_RAILS = PLANE_NETS + ('VBUS', 'VDDA')


def pcb_net_name(label):
    """Full KiCad name for a named product signal/rail, not an automatic net."""
    return label if label in GLOBAL_RAILS or label.startswith('/') else f'/{PROJECT_NAME}/' + label


USB_PAIRS = ((pcb_net_name('USB_DP'), pcb_net_name('USB_DN')),)
USB_NETS = tuple(net for pair in USB_PAIRS for net in pair)
CLOCK_NETS = (pcb_net_name('XTAL24M_IN'), pcb_net_name('XTAL24M_OUT'))


def inflate(rect, margin):
    x0, y0, x1, y1 = rect
    return (round(x0 - margin, 6), round(y0 - margin, 6),
            round(x1 + margin, 6), round(y1 + margin, 6))


def contains(rect, x, y):
    x0, y0, x1, y1 = rect
    return x0 < x < x1 and y0 < y < y1


def rect_corners(rect):
    x0, y0, x1, y1 = rect
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def rect_center(rect):
    x0, y0, x1, y1 = rect
    return (round((x0 + x1) / 2, 6), round((y0 + y1) / 2, 6))
