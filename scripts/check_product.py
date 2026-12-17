#!/usr/bin/env python3
"""Board-level ailink-hv2 product acceptance checks complementing native ERC/DRC."""

from collections import defaultdict
import sys
import pcbnew
import pcb_common as pc
from product_config import (
    APPROVED_DRILLED_PADS,
    CLOCK_NETS,
    COPPER_CLEARANCE_MM,
    ENIG_GROUP,
    HEADER_Y,
    J2_PINS,
    J6_PINS,
    J7_PINS,
    MAIN_TRUNK_PADS,
    MCU_CENTER,
    POWER_DFNS,
    SERVICE_PITCH_MM,
    SILK_VERSION,
    U1_EP_REAR_KEEPOUT,
    UART_LED_PINS,
    USB_NETS,
    USB_PAIRS,
    X0,
    X1,
    XTAL_BODY,
    Y0,
    Y1,
    j2_row,
    pcb_net_name,
)

FACE = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu}


def collides(a, b, clearance_mm=0.0):
    return pcbnew.SHAPE.Collide(a, b, pc.mm(clearance_mm))


def rear_mark_ok(board, vias):
    # Mask artwork alone can pass DRC even when the copper beneath it disappears.
    items = next((g.GetItems() for g in board.Groups() if g.GetName() == ENIG_GROUP), ())
    windows = pcbnew.SHAPE_POLY_SET()
    for item in items:
        if item.GetLayer() == pcbnew.B_Mask:
            windows.BooleanAdd(item.GetPolyShape())
    zone = next((z for z in items if isinstance(z, pcbnew.ZONE) and z.GetLayer() == pcbnew.B_Cu), None)
    if windows.IsEmpty() or not zone or zone.GetNetname() != 'GND':
        return False
    fill = zone.GetFilledPolysList(pcbnew.B_Cu)
    if fill.OutlineCount() != 1 or not any(v.GetNetname() == 'GND' and fill.Contains(v.GetPosition()) for v in vias):
        return False
    if any(windows.SquaredDistance(v.GetPosition()) <= (v.GetDrillValue() // 2) ** 2 for v in vias):
        return False
    windows.BooleanSubtract(fill)
    return windows.IsEmpty()


def main():
    board = pcbnew.LoadBoard(pc.PCB)
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    failures = []
    checks = 0

    def check(ok, message):
        nonlocal checks
        checks += 1
        print(("PASS " if ok else "FAIL ") + message)
        if not ok:
            failures.append(message)

    components = pc.load_netlist()[0]
    check(
        len(board.GetFootprints()) == len(components) and fps.keys() == components.keys(),
        f"{len(components)} product footprints match the schematic",
    )
    bad_links = sorted(
        ref for ref in fps.keys() & components.keys()
        if fps[ref].GetPath().AsString() not in components[ref]["paths"]
    )
    check(not bad_links, f"Native F8 symbol associations; mismatched paths: {bad_links}")
    check(
        not any(ref.startswith(("SW", "H")) for ref in fps)
        and not ({"U2", "U6", "JP1", "JP2"} & set(fps)),
        "No user buttons, mounting holes, or legacy v1 (U2/U6/JP1/JP2) footprints",
    )

    outline = pcbnew.SHAPE_POLY_SET()
    valid = board.GetBoardPolygonOutlines(outline, False)
    box = outline.BBox()
    check(
        valid and box.GetOrigin() == pc.pt(X0, Y0) and box.GetEnd() == pc.pt(X1, Y1),
        f"Edge.Cuts centreline bounds: ({X0:g}, {Y0:g}) to ({X1:g}, {Y1:g}) mm",
    )
    check(
        board.GetDesignSettings().GetAuxOrigin() == pc.pt(X0, Y1),
        "Placement/drill origin at lower left of outline",
    )
    check(board.GetCopperLayerCount() == 4, "Four copper layers")
    check(
        abs(pc.to_mm(board.GetDesignSettings().GetBoardThickness()) - 1.6) <= 0.05,
        "1.6 mm nominal board thickness (±0.05 mm)",
    )

    # Silkscreen version check (brand + version lives solely in rear B.Mask opening)
    silks = [
        item.GetText()
        for item in board.GetDrawings()
        if item.GetClass() == "PCB_TEXT" and item.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)
    ]
    check(
        not any(SILK_VERSION in s or "v1.0" in s or "ailink" in s.lower() for s in silks),
        f"No duplicate silkscreen version text ('{SILK_VERSION}' lives only in rear opening)",
    )

    # Component face checks
    for ref in ("U1", "D1", "J1", "Y1", "C10", "C11", "D8", "D9", "D10", "D11", "D12", "D13", "RN3", "RN4"):
        check(fps[ref].GetLayer() == pcbnew.F_Cu, ref + " on front")
    for ref in (
        "U3", "U4", "U5", "L1", "D2", "D3", "D4", "D5", "D7",
        "RN1", "RN2", "J6", "J7", "R32", "R33", "R34", "R35", "R36", "R37",
    ):
        check(fps[ref].GetLayer() == pcbnew.B_Cu, ref + " on back")

    # U1 QFN48 orientation & position
    u1 = fps["U1"]
    p1, center = u1.FindPadByNumber("1").GetPosition(), u1.GetPosition()
    check(
        u1.GetLayer() == pcbnew.F_Cu
        and u1.GetOrientationDegrees() == 90
        and abs(pc.to_mm(center.x) - MCU_CENTER[0]) < 0.01
        and abs(pc.to_mm(center.y) - MCU_CENTER[1]) < 0.01
        and p1.x < center.x and p1.y > center.y,
        "U1 HPM5301 front at MCU_CENTER, pin 1 lower left (USB facing left toward D1/J1)",
    )

    # Longitudinal centreline symmetry (looking at board, y_mid = 110.0 mm)
    y_sum = box.GetOrigin().y + box.GetEnd().y
    for top, bot in (
        ("R1", "R2"),
        ("C1", "C2"),
        ("U4", "U5"),
        ("C15", "C17"),
        ("C16", "C18"),
        ("R36", "R37"),
        ("D5", "D4"),
        ("D3", "D2"),
        ("RN2", "RN1"),
        ("R34", "R32"),
        ("R35", "R33"),
    ):
        a, b = fps[top].GetPosition(), fps[bot].GetPosition()
        check(
            a.x == b.x and a.y < b.y and abs((a.y + b.y) - y_sum) <= pc.mm(0.02),
            f"{top}/{bot} mirrored about longitudinal board centreline",
        )

    # J2 rear protection layout order & orientation
    row = [fps[r].GetPosition() for r in ("D3", "RN2", "RN1", "D2")]
    check(
        all(a.y < b.y for a, b in zip(row, row[1:]))
        and row[0].x == row[-1].x
        and fps["R32"].GetPosition().x > max(p.x for p in row),
        "J2 rear: D3 and D2 flank RN2/RN1; LED resistors form a separate column toward J2",
    )
    check(
        all(fps[r].FindPadByNumber("1").GetPosition().x < fps[r].FindPadByNumber("8").GetPosition().x for r in ("RN1", "RN2"))
        and all(
            (fps[r].FindPadByNumber("1").GetPosition().y - fps[r].FindPadByNumber("10").GetPosition().y)
            * (fps[pack].GetPosition().y - fps[r].GetPosition().y) > 0
            for r, pack in (("D3", "RN2"), ("D2", "RN1"))
        ),
        "J2 packs face MCU in / header out; both ESD I/O banks face their series packs",
    )

    # J2 2x6 straddle header & UART activity LEDs
    pads = {int(p.GetNumber()): p for p in fps["J2"].Pads()}
    check(set(pads) == {pin for pin, *_ in J2_PINS}, "J2 exactly 2 x 6 independently numbered pads")
    for pin, net, face, _label in J2_PINS:
        pad = pads[pin]
        other = FACE["B" if face == "F" else "F"]
        check(
            pad.GetNetname() == pcb_net_name(net) and pad.IsOnLayer(FACE[face]) and not pad.IsOnLayer(other),
            f"J2.{pin} {net} correct face",
        )
        check(
            abs(pc.to_mm(pad.GetPosition().y) - HEADER_Y[j2_row(pin)]) < 0.001,
            f"J2.{pin} 2.54 mm pitch",
        )
    for ref, pin in UART_LED_PINS.items():
        check(
            fps[ref].GetLayer() == pcbnew.F_Cu
            and abs(fps[ref].GetPosition().y - pads[pin].GetPosition().y) < 1000,
            f"{ref} directly aligned with J2.{pin}",
        )

    # J3 / J4 optional GPIO headers, J6 inward ISP pads, J7 reserved 4-wire JTAG/SPI0 pads
    for ref in ("J3", "J4"):
        ps = list(fps[ref].Pads())
        check(
            len(ps) == 4 and all(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in ps),
            ref + " exactly four GPIO PTH holes",
        )
        check(bool(fps[ref].GetAttributes() & pcbnew.FP_DNP), ref + " header DNP")

    def pad_center(ref, pin):
        return fps[ref].FindPadByNumber(str(pin)).GetPosition()

    gpio_pairs = [(pad_center("J3", i), pad_center("J4", i)) for i in range(1, 5)]
    check(
        all(top.x == bottom.x and top.y + bottom.y == y_sum for top, bottom in gpio_pairs),
        "J3/J4 matching GPIO holes share columns and mirror across the centreline",
    )
    j6_pads = list(fps["J6"].Pads())
    j6_min_edge = min(
        min(
            pc.to_mm(p.GetBoundingBox().GetLeft()) - X0,
            X1 - pc.to_mm(p.GetBoundingBox().GetRight()),
            pc.to_mm(p.GetBoundingBox().GetTop()) - Y0,
            Y1 - pc.to_mm(p.GetBoundingBox().GetBottom()),
        )
        for p in j6_pads
    )
    check(
        len(j6_pads) == len(J6_PINS) and j6_min_edge >= 0.30,
        f"J6 has {len(J6_PINS)} backside ISP pads, moved inward (edge clearance {j6_min_edge:.2f} mm >= 0.30 mm)",
    )
    check(
        len(list(fps["J7"].Pads())) == len(J7_PINS),
        f"J7 has {len(J7_PINS)} backside JTAG/SPI0 pads",
    )

    pitch = pc.mm(SERVICE_PITCH_MM)
    outer_row = [pad_center("J7", pin) for pin in J7_PINS.values()]
    outer_row.extend(pad_center("J6", pin) for pin in (5, 3, 1))
    origin = outer_row[0]
    check(
        all(p.y == origin.y and (p.x - origin.x) % pitch == 0 for p in outer_row),
        f"J6 and J7 outer rows aligned on a common {SERVICE_PITCH_MM:g} mm probe grid",
    )

    # Clearances, USB diff pair, trace widths
    clearance = pc.mm(COPPER_CLEARANCE_MM)
    check(
        board.GetDesignSettings().m_MinClearance == clearance
        and all(
            net.GetNetClassSlow().GetClearance() == clearance
            for net in board.GetNetsByName().values()
            if net.GetNetname()
        ),
        f"Board and effective netclass copper clearances: {COPPER_CLEARANCE_MM:.2f} mm",
    )

    tracks = list(board.GetTracks())
    signal, local, main_rail = map(pcbnew.FromMils, (4, 8, 16))
    for pos, neg in USB_PAIRS:
        p, n = board.FindNet(pos), board.FindNet(neg)
        mate = board.DpCoupledNet(p) if p else None
        check(
            mate and n and mate.GetNetCode() == n.GetNetCode()
            and all(
                item.GetNetClassSlow().GetDiffPairWidth() == local
                and item.GetNetClassSlow().GetDiffPairGap() == pc.mm(0.15)
                for item in (p, n)
            ),
            f"{pos} / {neg}: KiCad differential pair, 8 mil width and 0.15 mm gap",
        )

    main_nets = {"VBUS", "+3V3", pcb_net_name("+5V_OUT"), pcb_net_name("+3V3_OUT")}
    local_nets = {
        "GND", "VDDA",
        pcb_net_name("VDD_SOC"), pcb_net_name("DCDC_LP"),
        pcb_net_name("VDD_PMCCAP"), pcb_net_name("VDD_OTPCAP"),
        pcb_net_name("SHIELD"),
    }
    expected = {**dict.fromkeys(local_nets | set(USB_NETS), local), **dict.fromkeys(main_nets, main_rail)}
    bad_defaults = [
        n.GetNetname()
        for n in board.GetNetsByName().values()
        if n.GetNetname() and n.GetNetClassSlow().GetTrackWidth() != expected.get(n.GetNetname(), signal)
    ]
    check(not bad_defaults, f"Effective netclass widths: 4/8/16 mil; wrong defaults: {bad_defaults}")

    power_nets = main_nets | local_nets
    vias = [t for t in tracks if t.GetClass() == "PCB_VIA"]
    check(rear_mark_ok(board, vias), f'{ENIG_GROUP}: rear ENIG windows on connected GND, clear of via drills')
    pads_by_net = defaultdict(list)
    smd = []
    for pad in board.GetPads():
        pads_by_net[pad.GetNetname()].append(pad)
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
            smd.append(pad)

    bad_widths = set()
    contacts = defaultdict(set)
    oversized = set()
    endpoints = defaultdict(list)
    for t in tracks:
        if t.GetClass() == "PCB_VIA":
            continue
        net, layer, w = t.GetNetname(), t.GetLayer(), t.GetWidth()
        if net in USB_NETS:
            ok_w = w == local
        elif net in power_nets:
            ok_w = w in (signal, local, main_rail)
        else:
            ok_w = w in (signal, local)
        if not ok_w:
            bad_widths.add((net, w))

        for point in (t.GetStart(), t.GetEnd()):
            endpoints[net, layer, point.x, point.y].append(w)
        if net not in power_nets:
            continue
        # Same-net overlaps pass native clearance checks. Inspect actual copper
        # contact, including off-centre entries and segments crossing a land.
        shape = t.GetEffectiveShape(layer)
        for pad in pads_by_net[net]:
            if not pad.IsOnLayer(layer) or not collides(shape, pad.GetEffectiveShape(layer)):
                continue
            key = (pad.GetParentFootprint().GetReference(), pad.GetNumber())
            contacts[key].add(w)
            size = pad.GetSize()
            if w > min(size.x, size.y):
                oversized.add(key)
    check(not bad_widths, f"Routed widths: USB exact 8 mil, power 4/8/16 mil, signal 4/8 mil; off-policy: {sorted(bad_widths)}")
    check(not oversized, f"Power/GND entries within the pad short side; oversized: {sorted(oversized)}")

    # A two-segment join is not a load split. Keep its width unless it lands
    # on a pad or via. Three or more incident segments form a branch.
    via_points = {(v.GetNetname(), v.GetPosition().x, v.GetPosition().y) for v in vias}
    steps = []
    for (net, layer, x, y), widths in endpoints.items():
        if len(widths) != 2 or widths[0] == widths[1] or (net, x, y) in via_points:
            continue
        if not any(p.IsOnLayer(layer) and p.HitTest(pcbnew.VECTOR2I(x, y)) for p in pads_by_net[net]):
            steps.append((net, board.GetLayerName(layer), pc.to_mm(x), pc.to_mm(y)))
    check(not steps, f"Width changes only at pads, vias or branches; mid-run changes: {steps}")

    # Require wide trunks outside the small DFNs, with separate checks on their leads.
    missing = [pad for pad in MAIN_TRUNK_PADS if main_rail not in contacts[pad]]
    for net in (pcb_net_name("+5V_OUT"), pcb_net_name("+3V3_OUT")):
        widths = {
            t.GetWidth() for t in tracks
            if t.GetClass() != "PCB_VIA" and t.GetNetname() == net and t.GetLayer() == pcbnew.In2_Cu
        }
        if widths != {main_rail}:
            missing.append((net, "In2.Cu"))
    check(not missing, f"16 mil supply trunks at connectors, capacitors and L3 outputs; missing: {missing}")
    wrong_leads = [
        (ref, pin) for ref in POWER_DFNS
        for pin, width in (("6", local), ("1", local), ("4", signal))
        if contacts[ref, pin] != {width}
    ]
    check(not wrong_leads, f"Power DFNs: IN/OUT 8 mil, EN 4 mil; mismatched pads: {wrong_leads}")

    # All vias 0.50 / 0.30 mm and tented both sides
    copper_layers = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)
    check(
        all(
            v.GetDrillValue() == pc.mm(0.30)
            and all(v.GetWidth(layer) == pc.mm(0.50) for layer in copper_layers)
            for v in vias
        ),
        f"All {len(vias)} routing vias use 0.50 mm land and 0.30 mm hole",
    )
    untented = [
        v for v in vias
        if v.GetFrontTentingMode() != pcbnew.TENTING_MODE_TENTED
        or v.GetBackTentingMode() != pcbnew.TENTING_MODE_TENTED
    ]
    check(not untented, f"All {len(vias)} routing vias tented on F.Mask and B.Mask (untented={len(untented)})")

    # Non-VIPPO U1 EP: >=4 (2x2) GND vias inside pad 49 + strictly zero backside components in U1_EP_REAR_KEEPOUT
    ep = next(p for p in u1.Pads() if p.GetNumber() == "49" and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD)
    ep_vias = [v for v in vias if v.GetNetname() == "GND" and ep.HitTest(v.GetPosition())]
    check(len(ep_vias) >= 4, f"U1 EP has non-VIPPO 2x2 GND via array ({len(ep_vias)} vias >= 4)")
    ep_keepout = pc.rect_shape(U1_EP_REAR_KEEPOUT)
    rear_hits = []
    for ref, fp in fps.items():
        if fp.GetLayer() != pcbnew.B_Cu or ref == "J2":
            continue
        for pad in fp.Pads():
            if pad.IsOnLayer(pcbnew.B_Cu) and collides(pad.GetEffectiveShape(pcbnew.B_Cu), ep_keepout, 0):
                rear_hits.append(f"{ref}.{pad.GetNumber()}")
    check(not rear_hits, f"U1 EP backside strictly clear of components (non-VIPPO): hits={rear_hits}")

    # Front 24 MHz passive crystal checks (Y1 + C10/C11 -> U1.35/36 strictly Front F.Cu, 0 vias, clean Y1 body)
    clock = set(CLOCK_NETS)
    clock_tracks = [t for t in tracks if t.GetNetname() in clock]
    clock_vias = [t for t in clock_tracks if t.GetClass() == "PCB_VIA"]
    check(
        len(clock_vias) == 0
        and len(clock_tracks) > 0
        and all(t.GetClass() != "PCB_VIA" and t.GetLayer() == pcbnew.F_Cu for t in clock_tracks),
        f"24 MHz passive crystal pair runs strictly on Front F.Cu with zero vias ({len(clock_vias)} vias)",
    )
    crystal = pc.rect_shape(XTAL_BODY)
    foreign = []
    for t in tracks:
        if t.GetNetname() in clock | {"GND"}:
            continue
        if t.GetClass() == "PCB_VIA":
            shape = pcbnew.SHAPE_CIRCLE(t.GetPosition(), t.GetFrontWidth() // 2)
        elif t.GetLayer() == pcbnew.F_Cu:
            shape = pcbnew.SHAPE_SEGMENT(t.GetStart(), t.GetEnd(), t.GetWidth())
        else:
            continue
        if collides(shape, crystal, 0):
            foreign.append(t.GetNetname())
    check(not foreign, f"No unrelated Front copper or vias through Y1 crystal body: {sorted(set(foreign))}")

    # Reference planes: L2 solid GND (0 tracks), continuous filled L2 GND under Front USB
    check(
        not any(t.GetClass() != "PCB_VIA" and t.GetLayer() == pcbnew.In1_Cu for t in tracks),
        "L2 (In1.Cu) ground reference plane has zero signal tracks",
    )
    l2_zones = [
        z for z in board.Zones()
        if not z.GetIsRuleArea() and z.GetNetname() == "GND" and z.IsOnLayer(pcbnew.In1_Cu)
    ]
    missing_usb_ref = set()
    for t in tracks:
        if t.GetClass() == "PCB_VIA" or t.GetNetname() not in USB_NETS:
            continue
        lmm = t.GetLength() / 1e6
        n = max(4, int(lmm / 0.1))
        a, b = t.GetStart(), t.GetEnd()
        for i in range(n + 1):
            p = pcbnew.VECTOR2I(int(a.x + (b.x - a.x) * i / n), int(a.y + (b.y - a.y) * i / n))
            if not any(z.HitTestFilledArea(pcbnew.In1_Cu, p) for z in l2_zones):
                missing_usb_ref.add(t.GetNetname())
    check(not missing_usb_ref, f"Filled L2 GND continuously beneath Front USB HS pair: missing={sorted(missing_usb_ref)}")

    # Unapproved SMT via-in-pad check (only APPROVED_DRILLED_PADS allowed; U1.49 EP array allowed anywhere inside pad 49)
    in_pad = []
    released = set()
    for v in vias:
        hole = pcbnew.SHAPE_CIRCLE(v.GetPosition(), v.GetDrillValue() // 2)
        for pad in smd:
            if any(
                pad.IsOnLayer(layer) and collides(hole, pad.GetEffectiveShape(layer), 0.025)
                for layer in (pcbnew.F_Cu, pcbnew.B_Cu)
            ):
                ref, pin = pad.GetParentFootprint().GetReference(), pad.GetNumber()
                is_u1_ep = (ref == "U1" and pin == "49" and v.GetNetCode() == pad.GetNetCode())
                is_centered_approved = (
                    pin in APPROVED_DRILLED_PADS.get(ref, ())
                    and v.GetNetCode() == pad.GetNetCode()
                    and (v.GetPosition() - pad.GetPosition()).EuclideanNorm() <= pc.mm(0.001)
                )
                if is_u1_ep or is_centered_approved:
                    released.add(v.m_Uuid.AsString())
                else:
                    in_pad.append((ref, pin, round(pc.to_mm(v.GetPosition().x), 3), round(pc.to_mm(v.GetPosition().y), 3)))
    check(not in_pad, f"SMT drill openings: {len(released)} approved (U1 EP array); unapproved in/within 0.025 mm: {in_pad}")

    print(f"{checks} product checks; {len(failures)} failed")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
