#!/usr/bin/env python3
"""Check the fitted HV2 BOM, native placement centres, MPN locks and paste."""
import csv
from pathlib import Path
import re
import sys

import pcbnew
import product_config as cfg


def read_rows(path):
    with path.open(newline='') as f:
        rows = list(csv.DictReader(f))
    by_ref = {row['Ref']: row for row in rows}
    if len(rows) != len(by_ref):
        raise ValueError(f'{path.name}: duplicate reference')
    return by_ref


def check(directory, board_path):
    board = pcbnew.LoadBoard(str(board_path))
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    bom = read_rows(directory / 'ailink-hv2-bom.csv')
    positions = read_rows(directory / 'ailink-hv2-positions.csv')

    fitted = {ref for ref, fp in fps.items() if not fp.GetAttributes() & pcbnew.FP_DNP}
    required_bom = {
        'U1', 'U3', 'U4', 'U5', 'Y1', 'L1', 'FB1',
        'D1', 'D2', 'D3', 'D4', 'D5', 'D7', 'D8', 'D9', 'D10', 'D11', 'D12', 'D13',
        'J1', 'J2', 'RN1', 'RN2', 'RN3', 'RN4', 'R36', 'R37',
        'C15', 'C16', 'C17', 'C18', 'C19', 'C20',
    }
    required_pos = required_bom - {'J2'}
    if not (fps['J2'].GetAttributes() & pcbnew.FP_EXCLUDE_FROM_POS_FILES):
        raise ValueError('J2 straddle header must carry FP_EXCLUDE_FROM_POS_FILES (secondary solder)')
    legacy_forbidden = {'U2', 'U6', 'JP1', 'JP2'} & set(fps)
    if legacy_forbidden:
        raise ValueError(f'legacy v1 footprints present: {sorted(legacy_forbidden)}')

    for rows, flag, req, kind in (
        (bom, pcbnew.FP_EXCLUDE_FROM_BOM, required_bom, 'BOM'),
        (positions, pcbnew.FP_EXCLUDE_FROM_POS_FILES, required_pos, 'positions'),
    ):
        expected = {ref for ref in fitted if not fps[ref].GetAttributes() & flag}
        if set(rows) != expected or not req <= rows.keys():
            raise ValueError(
                f'{kind}: missing {sorted((expected | req) - rows.keys())}, '
                f'unexpected {sorted(rows.keys() - expected)}'
            )
    if positions.keys() - bom.keys():
        raise ValueError('placement includes non-BOM references')

    # Verify locked and frozen key MPNs right in the exported BOM CSV.
    mpn_checks = [
        (('U1',), cfg.MCU_MPN),
        (('L1',), cfg.DCDC_L_MPN),
        (('Y1',), cfg.XTAL_MPN),
        (('U4', 'U5'), cfg.LIM_SW_MPN),
        (('C16', 'C18'), cfg.LIM_OUT_MPN),
        (('U3',), cfg.LDO_MPN),
        (('D1',), cfg.USB_ESD_MPN),
        (('D2', 'D3', 'D4', 'D5'), cfg.TARGET_ESD_MPN),
        (('D7',), cfg.VBUS_ESD_MPN),
        (('D8',), cfg.STATUS_MPN),
        (('RN1', 'RN2', 'RN3', 'RN4'), cfg.PACK_MPN),
    ]
    for refs, expected_mpn in mpn_checks:
        for ref in refs:
            actual = bom[ref].get('MPN', '').strip()
            if actual != expected_mpn:
                raise ValueError(f'{ref}: MPN {actual!r} != locked {expected_mpn!r}')

    for ref in ('U4', 'U5', 'C16', 'C18'):
        if (fps[ref].GetFieldText('MPN') != bom[ref]['MPN'] or positions[ref]['Val'] != bom[ref]['Value']
                or fps[ref].GetValue() != bom[ref]['Value']):
            raise ValueError(f'{ref}: inconsistent limiter part in BOM, PCB or placement')
    for ref in ('U4', 'U5'):
        fp = fps[ref]
        paste = [p for p in fp.Pads() if p.IsOnLayer(pcbnew.B_Paste)]
        windows = [pcbnew.ToMM(p.GetSize()) for p in paste if not p.GetNumber()]
        if (sorted(p.GetNumber() for p in paste) != ['', '', '1', '2', '3', '4', '5', '6']
                or windows != [(0.8, 0.6)] * 2 or any(p.IsOnLayer(pcbnew.F_Paste) for p in fp.Pads())):
            raise ValueError(f'{ref}: expected 6 rear leads and 60% split EP paste')

    for ref, (kohm, mpn, code) in cfg.LIMIT_RESISTORS.items():
        expected_value = f'{kohm}k'
        if (bom[ref]['MPN'] != mpn or bom[ref]['Value'] != expected_value
                or positions[ref]['Val'] != expected_value
                or fps[ref].GetValue() != expected_value or fps[ref].GetFieldText('MPN') != mpn):
            raise ValueError(f'{ref}: expected {expected_value} / {mpn} in BOM, PCB and placement data')

        for source, spec in (('BOM', bom[ref]['Spec']), ('PCB', fps[ref].GetFieldText('Spec'))):
            if not re.search(rf'\b{code}\b', spec):
                raise ValueError(f'{ref}: expected {code} in {source} spec')

    # DNP footprints (J3, J4) must not carry paste apertures.
    for ref in fps.keys() - fitted:
        if any(p.IsOnLayer(layer) for p in fps[ref].Pads() for layer in (pcbnew.F_Paste, pcbnew.B_Paste)):
            raise ValueError(f'{ref}: DNP footprint has a paste aperture')

    # U1 QFN48 exposed pad must have segmented paste windows on F.Paste (non-VIPPO),
    # zero B.Paste, and >= 0.10 mm clearance from every EP via copper pad to every paste window.
    u1 = fps['U1']
    u1_ep_paste = [
        p for p in u1.Pads()
        if p.GetNumber() in ('', '49') and p.IsOnLayer(pcbnew.F_Paste)
        and abs(pcbnew.ToMM(p.GetPosition().x - u1.GetPosition().x)) < 2.2
        and abs(pcbnew.ToMM(p.GetPosition().y - u1.GetPosition().y)) < 2.2
    ]
    if len(u1_ep_paste) < 4:
        raise ValueError(f'U1 EP must use segmented F.Paste windowing (>=4 apertures), found {len(u1_ep_paste)}')
    if any(p.IsOnLayer(pcbnew.B_Paste) for p in u1.Pads()):
        raise ValueError('U1 must not have B.Paste apertures')
    u1_ep_pad = next(p for p in u1.Pads() if p.GetNumber() == '49' and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD)
    u1_ep_vias = [t for t in board.GetTracks() if isinstance(t, pcbnew.PCB_VIA) and u1_ep_pad.HitTest(t.GetPosition())]
    for v in u1_ep_vias:
        vx, vy = pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y)
        vr = pcbnew.ToMM(v.GetWidth(pcbnew.F_Cu)) / 2
        for pp in u1_ep_paste:
            px, py = pcbnew.ToMM(pp.GetPosition().x), pcbnew.ToMM(pp.GetPosition().y)
            hx, hy = pcbnew.ToMM(pp.GetSize().x) / 2, pcbnew.ToMM(pp.GetSize().y) / 2
            dx, dy = max(0.0, abs(vx - px) - hx), max(0.0, abs(vy - py) - hy)
            clr = (dx * dx + dy * dy) ** 0.5 - vr
            if clr < 0.10:
                raise ValueError(
                    f'U1 EP via ({vx:.3f}, {vy:.3f}) too close to F.Paste window ({px:.3f}, {py:.3f}): '
                    f'pad-to-paste clearance {clr:.3f} mm < 0.10 mm'
                )

    print(
        f'PASS: ailink-hv2 {cfg.REVISION}, {len(bom)} BOM references, {len(positions)} placements; '
        'locked MPNs, R36/R37 codes and SGM2593D split EP paste verified; '
        f'DNP paste clean; U1 EP {len(u1_ep_paste)}-window paste clear of {len(u1_ep_vias)} vias'
    )


if __name__ == '__main__':
    check(Path(sys.argv[1]), Path(sys.argv[2]))
