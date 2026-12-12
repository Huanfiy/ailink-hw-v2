#!/usr/bin/env python3
"""Generate and maintain ailink-hv2 project footprints and schematic symbols."""
import copy
import os
from pathlib import Path
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sexp
from sexp import Sym, find, find_all
from product_config import (
    FP,
    LDO_MPN,
    LIM_SW_MPN,
    MCU_MPN,
    TARGET_ESD_MPN,
    USB_ESD_MPN,
    product_footprint_id,
)

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "hardware/lib/ailink.pretty"
SYM_LIB = ROOT / "hardware/lib/ailink.kicad_sym"

MCU_SYM_NAME = "HPM5301IEG1_QFN48_TopView"
G = 1.27


def project_model(fp, filename, *, replace=True):
    import pcbnew
    if replace:
        fp.Models().clear()
    model = pcbnew.FP_3DMODEL()
    model.m_Filename = '${KIPRJMOD}/lib/ailink.3dshapes/' + filename
    fp.Models().push_back(model)


def kicad_model(fp, relpath, *, replace=True):
    import pcbnew
    if replace:
        fp.Models().clear()
    model = pcbnew.FP_3DMODEL()
    model.m_Filename = '${KICAD10_3DMODEL_DIR}/' + relpath
    fp.Models().push_back(model)


def product_variants(sources=None):
    import pcbnew
    if sources is None:
        sources = set(FP.values())
    for source in sorted(sources):
        if source.startswith('ailink:'):
            continue
        library, name = source.split(':', 1)
        fp = pcbnew.FootprintLoad('/usr/share/kicad/footprints/' + library + '.pretty', name)
        if fp is None:
            raise RuntimeError(f'Stock footprint not found: {source}')
        product_name = product_footprint_id(source).split(':', 1)[1]
        fp.SetFPID(pcbnew.LIB_ID('ailink', product_name))
        fp.SetLibDescription(fp.GetLibDescription() + '; ailink-hv2 product: assembly outlines on Fab')
        for item in fp.GraphicalItems():
            if item.GetLayer() == pcbnew.F_SilkS:
                item.SetLayer(pcbnew.F_Fab)
        fp.Reference().SetLayer(pcbnew.F_Fab)
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        if name == 'PinHeader_1x04_P2.54mm_Vertical':
            fp.Models().clear()  # DNP GPIO through-holes: no installed header.
        if name == 'USB_C_Receptacle_HRO_TYPE-C-31-M-12':
            project_model(fp, name + '.step')
        if source == FP['MCU']:
            # KiCad 10 ships UQFN-48 6x6mm P0.4mm STEP (same 6x6mm QFN48 envelope).
            kicad_model(fp, 'Package_DFN_QFN.3dshapes/UQFN-48-1EP_6x6mm_P0.4mm_EP4.45x4.45mm.step')
            # Clear the 2x2 non-VIPPO GND vias at (±0.725, ±0.725) mm: 9 windows 0.95x0.95 mm at {-1.45, 0, +1.45} mm (46% paste).
            for pad in fp.Pads():
                if pad.GetNumber() == '' and pad.IsOnLayer(pcbnew.F_Paste):
                    pos = pad.GetPosition()
                    sx = 1 if pos.x > 0 else (-1 if pos.x < 0 else 0)
                    sy = 1 if pos.y > 0 else (-1 if pos.y < 0 else 0)
                    pad.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(sx * 1.45), pcbnew.FromMM(sy * 1.45)))
                    pad.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.95), pcbnew.FromMM(0.95)))
        if source == FP['RGB']:
            project_model(fp, 'WS2812B-2020-V6.step')
        if source == FP['LED']:
            project_model(fp, 'LTST-C190_clear.step')
        pcbnew.FootprintSave(str(LIB), fp)
        if source == FP['LED']:
            fp.SetFPID(pcbnew.LIB_ID('ailink', FP['PWR_LED'].split(':')[1]))
            project_model(fp, 'KT-0603G.step')
            pcbnew.FootprintSave(str(LIB), fp)


def vbus_esd_footprint():
    """H5VL10B Rev 2.0 p.3, Suggested Pad Layout: J=.55, K=.30, M=.60 mm."""
    name = FP['TVS'].split(':')[1]
    land, gap, width = .55, .30, .60
    center = (land + gap) / 2
    lines = [f'(footprint "{name}" (version 20260206) (generator pcbnew)',
             ' (layer "F.Cu") (attr smd)',
             ' (descr "HJC H5VL10B, DFN1006-2L; Rev 2.0 p.3 lands; generic SOD-882 review model")',
             ' (property "Reference" "D" (at 0 -1) (layer "F.Fab") (hide yes))',
             f' (property "Value" "{name}" (at 0 1) (layer "F.Fab") (hide yes))',
             ' (fp_rect (start -0.50 -0.30) (end 0.50 0.30) (stroke (width 0.05) (type solid)) (fill none) (layer "F.Fab"))',
             ' (fp_rect (start -0.90 -0.50) (end 0.90 0.50) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))']
    for pin, x in enumerate((-center, center), 1):
        lines.append(f' (pad "{pin}" smd rect (at {x:g} 0) (size {land:g} {width:g}) (layers "F.Cu" "F.Mask" "F.Paste"))')
    lines.append(' (model "${KICAD10_3DMODEL_DIR}/Diode_SMD.3dshapes/D_SOD-882.step"'
                 ' (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    return '\n'.join(lines + [')', ''])


def ldo_footprint():
    """BCT2057 Rev 1.5 p.11 recommended lands (DFN2x2-6L, thermal pad 0 = GND)."""
    name = FP['LDO'].split(':')[1]
    lines = [f'(footprint "{name}" (version 20260206) (generator pcbnew) (layer "F.Cu") (attr smd)',
             ' (descr "Broadchip BCT2057 DFN2x2-6L; thermal land 0 = GND; Rev 1.5 p.11")',
             ' (property "Reference" "U" (at 0 -2) (layer "F.Fab") (hide yes))',
             f' (property "Value" "{name}" (at 0 2) (layer "F.Fab") (hide yes))',
             ' (fp_poly (pts (xy -1 -0.65) (xy -0.65 -1) (xy 1 -1) (xy 1 1) (xy -1 1)) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))',
             ' (fp_rect (start -1.45 -1.25) (end 1.45 1.25) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))']
    for pin, x, y, w, h in [(0, 0, 0, .7, 1.2), *[(n, -.9 if n <= 3 else .9, y, .6, .3)
                            for n, y in enumerate((-.65, 0, .65, .65, 0, -.65), 1)]]:
        lines.append(f' (pad "{pin}" smd rect (at {x:g} {y:g}) (size {w:g} {h:g}) (layers "F.Cu" "F.Mask" "F.Paste"))')
    lines.append(' (model "${KICAD10_3DMODEL_DIR}/Package_DFN_QFN.3dshapes/DFN-6-1EP_2x2mm_P0.65mm_EP1x1.6mm.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    return '\n'.join(lines + [')', ''])


def lim_sw_footprint():
    """SGM2593D Rev.B.2 pp.3,12: rotate the land drawing to match the pin-1 top view."""
    name = FP['LIM_SW'].split(':')[1]
    lines = [f'(footprint "{name}" (version 20260206) (generator pcbnew) (layer "F.Cu") (attr smd)',
             ' (descr "SGMICRO SGM2593D TDFN-2x2-6AL; Rev.B.2 p.12 lands; pad 7 = EP GND; 60% EP paste")',
             ' (property "Reference" "U" (at 0 -2) (layer "F.Fab") (hide yes))',
             f' (property "Value" "{name}" (at 0 2) (layer "F.Fab") (hide yes))',
             ' (fp_poly (pts (xy -1 -0.65) (xy -0.65 -1) (xy 1 -1) (xy 1 1) (xy -1 1)) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))',
             ' (fp_rect (start -1.55 -1.25) (end 1.55 1.25) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))']
    lines.append(' (pad "7" smd rect (at 0 0) (size 1 1.6) (layers "F.Cu" "F.Mask"))')
    for y in (-0.4, 0.4):
        lines.append(f' (pad "" smd rect (at 0 {y}) (size 0.8 0.6) (layers "F.Paste"))')
    for pin, y in enumerate((-0.65, 0, 0.65, 0.65, 0, -0.65), 1):
        x = -1.025 if pin <= 3 else 1.025  # 2.60 mm overall span
        lines.append(f' (pad "{pin}" smd rect (at {x} {y}) (size 0.55 0.3) (layers "F.Cu" "F.Mask" "F.Paste"))')
    lines.append(' (model "${KICAD10_3DMODEL_DIR}/Package_DFN_QFN.3dshapes/DFN-6-1EP_2x2mm_P0.65mm_EP1x1.6mm.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    return '\n'.join(lines + [')', ''])


def target_esd_footprint():
    """BORN TPD4S010DQAR-N, rev 2022-Jan-1-A p.4 recommended land pattern."""
    name = FP['TARGET_ESD'].split(':')[1]
    lines = [f'(footprint "{name}" (version 20260206) (generator pcbnew)',
             ' (layer "F.Cu") (attr smd)',
             ' (descr "BORN DFN2510-10L; pins 3 and 8 form the continuous centre ground land")',
             ' (property "Reference" "D" (at 0 -2) (layer "F.Fab") (hide yes))',
             f' (property "Value" "{name}" (at 0 2) (layer "F.Fab") (hide yes))',
             ' (fp_poly (pts (xy -0.5 -1.0) (xy -0.25 -1.25) (xy 0.5 -1.25) (xy 0.5 1.25) (xy -0.5 1.25)) (stroke (width 0.08) (type solid)) (fill none) (layer "F.Fab"))',
             ' (fp_rect (start -1.05 -1.50) (end 1.05 1.50) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))']
    for i in range(5):
        x, length, width = (.3875, .775, .4) if i == 2 else (.4375, .675, .2)
        for pin, cx in ((1+i, -x), (10-i, x)):
            lines.append(f' (pad "{pin}" smd rect (at {cx:g} {(i-2)*.5:g}) (size {length:g} {width:g}) (layers "F.Cu" "F.Mask" "F.Paste"))')
    lines.append(' (model "${KICAD10_3DMODEL_DIR}/Package_DFN_QFN.3dshapes/Diodes_UDFN-10_1x2.5mm_P0.5mm.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    return '\n'.join(lines + [')', ''])


def header():
    parts = ['(footprint "Header_2x06_P2.54mm_Straddle" (version 20260206) (generator pcbnew)',
             ' (layer "F.Cu") (attr smd exclude_from_pos_files)',
             ' (descr "2x6 straight square-pin straddle header; 1.6mm PCB; fixture required")',
             ' (property "Reference" "J" (at -5 0) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.12))))',
             ' (property "Value" "2x6 STRADDLE" (at 1.27 9) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.12))))']
    for side in ('F', 'B'):
        parts += [f' (fp_rect (start -4.2 -8) (end 2.79 8) (stroke (width 0.05) (type solid)) (fill none) (layer "{side}.CrtYd"))',
                  f' (fp_rect (start 0 -7.62) (end 2.54 7.62) (stroke (width 0.1) (type solid)) (fill none) (layer "{side}.Fab"))']
    for col in range(6):
        y = -6.35 + col * 2.54
        for row, side in enumerate(('F', 'B')):
            pin = 1 + col * 2 + row
            parts.append(f' (pad "{pin}" smd roundrect (at -1.8 {y:.2f}) (size 2.6 1.3) '
                         f'(layers "{side}.Cu" "{side}.Mask") (roundrect_rratio 0.15))')
    parts.append(' (model "${KICAD10_3DMODEL_DIR}/Connector_PinHeader_2.54mm.3dshapes/PinHeader_2x06_P2.54mm_Vertical.step" '
                 '(offset (xyz 0 6.35 0.47)) (scale (xyz 1 1 1)) (rotate (xyz 0 -90 0)))')
    parts.append(')')
    return '\n'.join(parts) + '\n'


def contacts(name, rows, cols):
    parts = [f'(footprint "{name}" (version 20260206) (generator pcbnew)',
             ' (layer "F.Cu") (attr smd exclude_from_pos_files exclude_from_bom)',
             ' (property "Reference" "J" (at 0 -1.3) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.12))))',
             f' (property "Value" "{name}" (at 0 5) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.12))))',
             f' (fp_rect (start -0.7 -0.7) (end {(cols-1)*1.27+0.7:.2f} {(rows-1)*1.27+0.7:.2f}) '
             '(stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))']
    for row in range(rows):
        for col in range(cols):
            pin = 1 + row * cols + col
            shape = 'rect' if pin == 1 else 'circle'
            parts.append(f' (pad "{pin}" smd {shape} (at {col*1.27:.2f} {row*1.27:.2f}) '
                         '(size 0.8 0.8) (layers "F.Cu" "F.Mask"))')
    parts.append(')')
    return '\n'.join(parts) + '\n'


def ldo_symbol():
    from symlib import get_symbol
    sym = get_symbol('Regulator_Linear', 'AP2112K-3.3', embed_name=LDO_MPN, value=LDO_MPN,
                     extra_props={'Footprint': FP['LDO'], 'ki_fp_filters': '*BCT2057*',
                                  'Datasheet': 'https://www.broadchip.com/Public/Uploads/uploadfile/files/20240724/BCT2057.pdf',
                                  'Description': 'Broadchip fixed 3.3 V LDO, DFN2x2-6L, exposed ground pad 0'})
    for unit in find_all(sym, 'symbol'):
        for p in find_all(unit, 'pin'):
            num = find(p, 'number')
            old = num[1]
            num[1] = {'1': '6', '2': '3', '3': '4', '4': '2', '5': '1'}[old]
            if old in ('2', '4'):
                extra = copy.deepcopy(p)
                find(extra, 'number')[1] = '0' if old == '2' else '5'
                if old == '2':
                    find(extra, 'name')[1] = 'EP'
                    find(extra, 'at')[1] = 2.54
                else:
                    find(extra, 'at')[2] = -2.54
                unit.append(extra)
    return sym


def lim_sw_symbol():
    """SGM2593DXTDI6G/TR current-limited switch with output discharge (TDFN-2x2-6AL)."""
    font = '(effects (font (size 1.27 1.27)))'
    pin_font = '(effects (font (size 1 1)))'
    name = LIM_SW_MPN
    body = [
        f'(symbol "{name}" (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',
        f'(property "Reference" "U" (at 0 10.16 0) {font})',
        f'(property "Value" "{name}" (at 0 -10.16 0) {font})',
        f'(property "Footprint" "{FP["LIM_SW"]}" (at 0 0 0) (hide yes) {font})',
        f'(property "Datasheet" "https://www.sg-micro.com/rect/assets/4c0699d6-d8dc-4bdd-bbb6-45bdec34c0f8/SGM2593_SGM2593D.pdf" (at 0 0 0) (hide yes) {font})',
        f'(property "Description" "SGMICRO SGM2593D current-limited switch with quick output discharge, TDFN-2x2-6AL" (at 0 0 0) (hide yes) {font})',
        f'(symbol "{name}_0_1" (rectangle (start -7.62 7.62) (end 7.62 -7.62) (stroke (width 0.254) (type default)) (fill (type background))))',
        f'(symbol "{name}_1_1"',
        # Left: IN (6), EN (4), ILIM (2)
        f'(pin power_in line (at -10.16 5.08 0) (length 2.54) (name "VIN" {pin_font}) (number "6" {font}))',
        f'(pin input line (at -10.16 0 0) (length 2.54) (name "EN" {pin_font}) (number "4" {font}))',
        f'(pin passive line (at -10.16 -5.08 0) (length 2.54) (name "ILIM" {pin_font}) (number "2" {font}))',
        # Right: OUT (1), ~{FAULT} (3)
        f'(pin power_out line (at 10.16 5.08 180) (length 2.54) (name "VOUT" {pin_font}) (number "1" {font}))',
        f'(pin open_collector line (at 10.16 -5.08 180) (length 2.54) (name "~{{FAULT}}" {pin_font}) (number "3" {font}))',
        # Bottom: GND (5), EP (7)
        f'(pin power_in line (at -2.54 -10.16 90) (length 2.54) (name "GND" {pin_font}) (number "5" {font}))',
        f'(pin power_in line (at 2.54 -10.16 90) (length 2.54) (name "EP" {pin_font}) (number "7" {font}))',
        '))',
    ]
    return sexp.parse(' '.join(body))


def esd_symbols():
    from symlib import get_symbol
    usb = get_symbol('Power_Protection', 'USBLC6-2P6', embed_name='UMW_USBLC6-2P6', value=USB_ESD_MPN,
                     extra_props={'Reference': 'D', 'Footprint': product_footprint_id(FP['USB_ESD']),
                                  'Datasheet': 'https://www.lcsc.com/datasheet/C29780639.pdf',
                                  'Description': 'UMW two-channel flow-through USB protection, SOT-563',
                                  'ki_fp_filters': '*SOT-563*'})
    usb.append(sexp.parse('(jumper_pin_groups ("1" "6") ("3" "4"))'))
    font = '(effects (font (size 1.27 1.27)))'
    name = TARGET_ESD_MPN
    body = [f'(symbol "{name}" (pin_names (offset 0.635)) (in_bom yes) (on_board yes)',
            f'(property "Reference" "D" (at 0 10.16 0) {font})',
            f'(property "Value" "{name}" (at 0 -10.16 0) {font})',
            f'(property "Footprint" "{FP["TARGET_ESD"]}" (at 0 0 0) (hide yes) {font})',
            f'(property "Datasheet" "https://www.lcsc.com/datasheet/C6165130.pdf" (at 0 0 0) (hide yes) {font})',
            f'(symbol "{name}_0_1" (rectangle (start -13.97 5.08) (end 13.97 -5.08) (stroke (width 0.254) (type default)) (fill (type background))))',
            f'(symbol "{name}_1_1"']
    pins = [(1, 'IO1', -11.43, 7.62, 270), (2, 'IO2', -3.81, 7.62, 270),
            (4, 'IO3', 3.81, 7.62, 270), (5, 'IO4', 11.43, 7.62, 270),
            (3, 'GND', -5.08, -7.62, 90), (8, 'GND', 5.08, -7.62, 90)]
    pins.extend((pin, 'NC', x, 0, 0) for pin, x in zip((6, 7, 9, 10), (-7.62, -2.54, 2.54, 7.62)))
    for pin, label, x, y, angle in pins:
        nc = label == 'NC'
        body.append(f'(pin {"no_connect" if nc else "passive"} line (at {x} {y} {angle}) (length {0 if nc else 2.54}) '
                    f'{"(hide yes)" if nc else ""} (name "{label}" {font}) (number "{pin}" {font}))')
    return usb, sexp.parse(' '.join(body) + '))')


def hpm5301_symbol():
    """HPM5301IEG1 QFN48 top-view symbol matching HPM5300DSV011.pdf Fig. 4."""
    # (pin_num, label, etype)
    specs = {
        # Side 0: Left (1..12 top-to-bottom)
        1:  ("PA04/TDO_CS",   "bidirectional"),
        2:  ("PA08",          "bidirectional"),
        3:  ("PA09",          "bidirectional"),
        4:  ("PA10",          "bidirectional"),
        5:  ("VDD_SOC",       "power_in"),
        6:  ("VIO_B00",       "power_in"),
        7:  ("PA03/BOOT1",    "bidirectional"),
        8:  ("PA02/BOOT0",    "bidirectional"),
        9:  ("VDD_SOC",       "power_in"),
        10: ("VDD_OTPCAP",    "power_out"),
        11: ("PA01/U0_RX",    "bidirectional"),
        12: ("PA00/U0_TX",    "bidirectional"),
        # Side 1: Bottom (13..24 left-to-right)
        13: ("RESETN",        "input"),
        14: ("WAKEUP",        "input"),
        15: ("DCDC_LP",       "power_out"),
        16: ("VPMC",          "power_in"),
        17: ("VDD_PMCCAP",    "power_out"),
        18: ("PY01",          "bidirectional"),
        19: ("PY00",          "bidirectional"),
        20: ("PB15/U3_TX",    "bidirectional"),
        21: ("PB14/U3_RX",    "bidirectional"),
        22: ("PB13/SPI2_MO",  "bidirectional"),
        23: ("PB12/SPI2_MI",  "bidirectional"),
        24: ("PB11/SPI2_CK",  "bidirectional"),
        # Side 2: Right (25..36 bottom-to-top)
        25: ("PB10/SPI2_CS",  "bidirectional"),
        26: ("PB09/U2_RX",    "bidirectional"),
        27: ("PB08/U2_TX",    "bidirectional"),
        28: ("VDD_SOC",       "power_in"),
        29: ("VIO_B01",       "power_in"),
        30: ("VREFL",         "power_in"),
        31: ("VREFH",         "power_in"),
        32: ("VANA",          "power_in"),
        33: ("VDD_SOC",       "power_in"),
        34: ("VIO_B00",       "power_in"),
        35: ("XTALI",         "input"),
        36: ("XTALO",         "output"),
        # Side 3: Top (37..48 right-to-left)
        37: ("PA31",          "bidirectional"),
        38: ("PA30",          "bidirectional"),
        39: ("PA29/I2C_SCL",  "bidirectional"),
        40: ("PA28/I2C_SDA",  "bidirectional"),
        41: ("PA27",          "bidirectional"),
        42: ("PA26",          "bidirectional"),
        43: ("PA25/USB_DM",   "bidirectional"),
        44: ("PA24/USB_DP",   "bidirectional"),
        45: ("VDD_SOC",       "power_in"),
        46: ("PA07/TMS_MO",   "bidirectional"),
        47: ("PA06/TCK_MI",   "bidirectional"),
        48: ("PA05/TDI_CK",   "bidirectional"),
    }
    edge = 34 * G   # 43.18 mm half-width (generous corner clearance)
    tip = 37 * G    # 46.99 mm pin tip
    font = '(effects (font (size 1.05 1.05)))'
    prop_font = '(effects (font (size 1.27 1.27)))'
    parts = [
        f'(symbol "{MCU_SYM_NAME}" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)',
        f'(property "Reference" "U" (at {-edge + 3*G:g} {edge + 5*G:g} 0) {prop_font})',
        f'(property "Value" "{MCU_MPN}" (at {edge - 8*G:g} {edge + 5*G:g} 0) {prop_font})',
        f'(property "Footprint" "{product_footprint_id(FP["MCU"])}" (at 0 0 0) (hide yes) {prop_font})',
        f'(property "Datasheet" "https://www.hpmicro.com/Public/Uploads/uploadfile/files/20250205/HPM5300DSV011.pdf" (at 0 0 0) (hide yes) {prop_font})',
        f'(property "Description" "HPMicro HPM5301IEG1 360MHz RISC-V MCU, 1MB Flash, HS USB PHY, QFN48" (at 0 0 0) (hide yes) {prop_font})',
        f'(symbol "{MCU_SYM_NAME}_0_1"',
        f'(rectangle (start {-edge:g} {edge:g}) (end {edge:g} {-edge:g}) (stroke (width 0.254) (type default)) (fill (type background)))',
        f'(circle (center {-edge + 3*G:g} {edge - 3*G:g}) (radius 0.8) (stroke (width 0.15) (type default)) (fill (type outline)))',
        ')',
        f'(symbol "{MCU_SYM_NAME}_1_1"',
    ]
    for n in range(1, 49):
        side, i = divmod(n - 1, 12)
        # 12 pins spaced by 4*G (5.08 mm): offsets -22*G .. +22*G -> stays well clear of corners (±30*G).
        t = (-22 + 4 * i) * G
        x, y, angle = ((-tip, -t, 0), (t, -tip, 90), (tip, t, 180), (-t, tip, 270))[side]
        label, etype = specs[n]
        parts.append(f'(pin {etype} line (at {x:g} {y:g} {angle}) (length {3*G:g}) (name "{label}" {font}) (number "{n}" {font}))')
    # Exposed pad 49 = VSS on bottom-left corner of bottom edge (t = -26*G).
    parts.append(f'(pin power_in line (at {-26*G:g} {-tip:g} 90) (length {3*G:g}) (name "VSS_EP" {font}) (number "49" {font}))')
    parts.append('))')
    return sexp.parse(' '.join(parts))


def update_symbol_library(dest):
    from symlib import BLUE_BODY_SOURCES, blue_body_symbol
    if dest.exists():
        lib = sexp.parse(dest.read_text())
    else:
        lib = sexp.parse('(kicad_symbol_lib (version 20241209) (generator "gen_product_lib") (generator_version "10.0"))')
    generated = [
        hpm5301_symbol(),
        ldo_symbol(),
        lim_sw_symbol(),
        *esd_symbols(),
        *(blue_body_symbol(n) for n in BLUE_BODY_SOURCES),
    ]
    names = {s[1] for s in generated}
    lib = [s for s in lib if not (isinstance(s, list) and s[0] == 'symbol' and s[1] in names)]
    lib.extend(generated)
    dest.write_text(sexp.dumps(lib) + '\n')


def main():
    LIB.mkdir(parents=True, exist_ok=True)
    (LIB / 'Header_2x06_P2.54mm_Straddle.kicad_mod').write_text(header())
    (LIB / 'Service_2x03_P1.27mm.kicad_mod').write_text(contacts('Service_2x03_P1.27mm', 3, 2))
    (LIB / 'Service_1x04_P1.27mm.kicad_mod').write_text(contacts('Service_1x04_P1.27mm', 1, 4))
    (LIB / (FP['TVS'].split(':')[1] + '.kicad_mod')).write_text(vbus_esd_footprint())
    (LIB / (FP['TARGET_ESD'].split(':')[1] + '.kicad_mod')).write_text(target_esd_footprint())
    (LIB / (FP['LDO'].split(':')[1] + '.kicad_mod')).write_text(ldo_footprint())
    (LIB / (FP['LIM_SW'].split(':')[1] + '.kicad_mod')).write_text(lim_sw_footprint())
    product_variants()
    update_symbol_library(SYM_LIB)
    print(f'Generated {len(list(LIB.glob("*.kicad_mod")))} footprints and updated {SYM_LIB.name}')


if __name__ == '__main__':
    main()
