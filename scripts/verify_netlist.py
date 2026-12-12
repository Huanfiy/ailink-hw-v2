#!/usr/bin/env python3
"""Golden connectivity check for ailink-hv2 (v2.0): asserts the native schematic
netlist matches docs/design/hpm5301-pinout.md and frozen protection/limit topology."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netlist
from product_config import (
    CLOCK_NETS,
    DCDC_L_MPN,
    FP,
    GPIO_BANKS,
    J2_PINS,
    J6_PINS,
    J7_PINS,
    LDO_CAP_MPN,
    LDO_MPN,
    LIM_SW_MPN,
    LIM_OUT_MPN,
    LIMIT_RESISTORS,
    LIMIT_TYP_MA,
    MCU_MPN,
    PACK_MPN,
    PACK_SIGNALS,
    PROJECT_NAME,
    SERVICE_R_MPN,
    STATUS_MPN,
    TARGET_ESD_MPN,
    USB_ESD_MPN,
    VBUS_ESD_MPN,
    XTAL_MPN,
    pcb_net_name,
    product_footprint_id,
)

HW = os.environ.get('AILINK_HW', os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hardware"))
SCH = os.path.join(HW, f"{PROJECT_NAME}.kicad_sch")


def load_nets():
    exported = netlist.export(SCH)
    nets = {name: set(nodes) for name, nodes in netlist.nets(exported).items()}
    pad2net = {node: name for name, nodes in nets.items() for node in nodes}
    return nets, pad2net, netlist.components(exported)


FAIL = []


def expect(nets, pad2net, netname, *pads):
    netname = pcb_net_name(netname)
    for p in pads:
        ref, pin = p.split("-", 1)
        actual = pad2net.get((ref, pin))
        if actual != netname:
            FAIL.append(f"{p}: expected net '{netname}', got '{actual}'")


def expect_nc(pad2net, *pads):
    for p in pads:
        ref, pin = p.split("-", 1)
        actual = pad2net.get((ref, pin), "<absent>")
        if actual != "<absent>" and not actual.startswith("unconnected-"):
            FAIL.append(f"{p}: expected unconnected, got '{actual}'")


def main():
    nets, pad2net, components = load_nets()

    # ---- HPM5301IEG1 QFN48 complete 29-GPIO pinout ----
    pinmap = {
        "44": "USB_DP", "43": "USB_DN",
        "12": "ISP_UART0_TX", "11": "ISP_UART0_RX", "8": "BOOT0",
        "27": "TX2", "26": "RX2", "20": "TX1", "21": "RX1",
        "41": "T_SWCLK", "42": "T_SWDIO", "4": "T_nRESET",
        "22": "TGPIO0", "23": "TGPIO1", "24": "TGPIO2", "25": "TGPIO3",
        "40": "TGPIO4", "39": "TGPIO5", "38": "TGPIO6", "37": "TGPIO7",
        "1": "JTAG_TDO_SPI0_CS", "48": "JTAG_TDI_SPI0_SCK",
        "47": "JTAG_TCK_SPI0_MISO", "46": "JTAG_TMS_SPI0_MOSI",
        "7": "RGB_DI",
        "19": "LED_TX1", "18": "LED_RX1", "2": "LED_TX2", "3": "LED_RX2",
        "13": "MCU_RESETN", "14": "MCU_WAKEUP",
        "15": "DCDC_LP", "17": "VDD_PMCCAP", "10": "VDD_OTPCAP",
        "35": "XTAL24M_IN", "36": "XTAL24M_OUT",
    }
    for pad, net in pinmap.items():
        expect(nets, pad2net, net, f"U1-{pad}")

    # ---- MCU Power, DCDC, Analog & Crystal ----
    expect(nets, pad2net, "VDD_SOC", "U1-5", "U1-9", "U1-28", "U1-33", "U1-45",
           "L1-2", "C19-1", "C20-1", "C3-1", "C4-1", "C5-1", "C6-1", "C21-1")
    expect(nets, pad2net, "DCDC_LP", "U1-15", "L1-1")
    expect(nets, pad2net, "+3V3", "U1-6", "U1-16", "U1-29", "U1-34",
           "FB1-1", "C27-1", "C28-1", "C22-1", "C23-1", "C24-1")
    expect(nets, pad2net, "VDDA", "U1-31", "U1-32", "FB1-2", "C8-1", "C9-1")
    expect(nets, pad2net, "GND", "U1-30", "U1-49", "Y1-2", "Y1-4",
           "C10-2", "C11-2", "C19-2", "C20-2", "C3-2", "C4-2", "C5-2", "C6-2", "C21-2",
           "C22-2", "C23-2", "C24-2", "C27-2", "C28-2", "C7-2", "C14-2", "C25-2", "C26-2",
           "C8-2", "C9-2")
    if nets.get(pcb_net_name("VDD_PMCCAP")) != {("U1", "17"), ("C7", "1"), ("C14", "1")}:
        FAIL.append("VDD_PMCCAP must connect only to U1.17, C7 (4.7uF) and C14 (100nF)")
    if nets.get(pcb_net_name("VDD_OTPCAP")) != {("U1", "10"), ("C25", "1"), ("C26", "1")}:
        FAIL.append("VDD_OTPCAP must connect only to U1.10, C25 (4.7uF) and C26 (100nF)")
    expect(nets, pad2net, "XTAL24M_IN", "U1-35", "Y1-1", "C10-1")
    expect(nets, pad2net, "XTAL24M_OUT", "U1-36", "Y1-3", "C11-1")

    # ---- Boot, Reset, Wakeup ----
    if nets.get(pcb_net_name("BOOT0")) != {("U1", "8"), ("R4", "1"), ("J6", "6")}:
        FAIL.append("BOOT0 must connect only to U1.8, R4 pull-down and J6.6")
    if nets.get(pcb_net_name("RGB_DI")) != {("U1", "7"), ("R5", "1"), ("D8", "3")}:
        FAIL.append("RGB_DI (PA03/BOOT1) must connect only to U1.7, R5 pull-down and D8.3")
    if nets.get(pcb_net_name("MCU_RESETN")) != {("U1", "13"), ("R31", "2"), ("C12", "1"), ("J6", "5")}:
        FAIL.append("MCU_RESETN must connect only to U1.13, R31, C12 and J6.5")
    if nets.get(pcb_net_name("MCU_WAKEUP")) != {("U1", "14"), ("R6", "2")}:
        FAIL.append("MCU_WAKEUP must connect only to U1.14 and R6 pull-up")
    expect(nets, pad2net, "GND", "R4-2", "R5-2", "C12-2")
    expect(nets, pad2net, "+3V3", "R31-1", "R6-1")

    # ---- Direct USB-C -> Front D1 -> HPM5301 USB0 ----
    for name, pads in [
        ("USB_DN", ("J1-A7", "J1-B7", "D1-1", "D1-6", "U1-43")),
        ("USB_DP", ("J1-A6", "J1-B6", "D1-3", "D1-4", "U1-44")),
        ("VBUS", ("J1-A4", "J1-A9", "J1-B4", "J1-B9", "D1-5", "D7-1",
                  "U3-6", "U3-4", "C1-1", "U4-6", "U4-4", "C15-1")),
    ]:
        if nets.get(pcb_net_name(name)) != {tuple(p.split("-")) for p in pads}:
            FAIL.append(f"{name}: expected {sorted(pads)}, got {sorted(nets.get(pcb_net_name(name), ()))}")
    expect(nets, pad2net, "CC1", "J1-A5", "R1-1")
    expect(nets, pad2net, "CC2", "J1-B5", "R2-1")
    expect(nets, pad2net, "SHIELD", "J1-SH", "R3-1", "C13-1")
    expect(nets, pad2net, "GND", "J1-A1", "J1-A12", "J1-B1", "J1-B12",
           "R1-2", "R2-2", "R3-2", "C13-2", "D1-2", "D7-2")

    # ---- 3.3V LDO (U3) & Dual SGM2593D Current Limiters (U4 5V, U5 3.3V) ----
    expect(nets, pad2net, "+3V3", "U3-1", "C2-1", "U5-6", "U5-4", "C17-1")
    expect(nets, pad2net, "GND", "U3-3", "U3-0", "C1-2", "C2-2",
           "U4-5", "U4-7", "C15-2", "C16-2", "R36-2",
           "U5-5", "U5-7", "C17-2", "C18-2", "R37-2")
    expect_nc(pad2net, "U3-2", "U3-5", "U4-3", "U5-3", "J1-A8", "J1-B8")
    if nets.get(pcb_net_name("+5V_OUT")) != {("U4", "1"), ("C16", "1"), ("J2", "2")}:
        FAIL.append("+5V_OUT must connect only to U4.1, C16.1 and J2.2")
    if nets.get(pcb_net_name("+3V3_OUT")) != {("U5", "1"), ("C18", "1"), ("J2", "6")}:
        FAIL.append("+3V3_OUT must connect only to U5.1, C18.1 and J2.6")
    for switch, resistor in (("U4", "R36"), ("U5", "R37")):
        if nets.get(pad2net.get((switch, "2"))) != {(switch, "2"), (resistor, "1")}:
            FAIL.append(f"{switch}.ILIM must connect only to {resistor}")

    # ---- LEDs (all 4 UART activity LEDs uniformly low-active) ----
    expect(nets, pad2net, "+3V3", "D8-4", "C29-1", "R30-1")
    expect(nets, pad2net, "GND", "D8-2", "C29-2", "D9-1")
    expect_nc(pad2net, "D8-1")
    expect(nets, pad2net, "PWRLED", "R30-2", "D9-2")
    for i, name in enumerate(("TX1", "RX1", "TX2", "RX2")):
        expect(nets, pad2net, "+3V3", f"R{32+i}-1")
        expect(nets, pad2net, f"ACT_{name}_A", f"R{32+i}-2", f"D{10+i}-2")
        expect(nets, pad2net, f"LED_{name}", f"D{10+i}-1")

    # ---- Obsolete legacy parts must not exist ----
    for ref in ("U2", "U6", "JP1", "JP2", "R7", "R8", "R9", "R43", "R44", "R45"):
        if ref in components:
            FAIL.append(f"obsolete v0.5 component {ref} remains")

    # ---- Key locked & frozen MPNs / footprints ----
    checks = [
        ("U1", MCU_MPN, MCU_MPN, "MCU"),
        ("L1", DCDC_L_MPN, "4.7uH", "DCDC_L"),
        ("Y1", XTAL_MPN, "24MHz", "XTAL"),
        ("U3", LDO_MPN, LDO_MPN, "LDO"),
        ("U4", LIM_SW_MPN, LIM_SW_MPN, "LIM_SW"),
        ("U5", LIM_SW_MPN, LIM_SW_MPN, "LIM_SW"),
        *((r, mpn, f"{kohm}k", "R") for r, (kohm, mpn, _) in LIMIT_RESISTORS.items()),
        ("D1", USB_ESD_MPN, USB_ESD_MPN, "USB_ESD"),
        ("D7", VBUS_ESD_MPN, VBUS_ESD_MPN, "TVS"),
        ("D8", STATUS_MPN, STATUS_MPN, "RGB"),
        *((r, TARGET_ESD_MPN, TARGET_ESD_MPN, "TARGET_ESD") for r in ("D2", "D3", "D4", "D5")),
        *((r, PACK_MPN, "100", "PACK") for r in PACK_SIGNALS),
        *((r, LDO_CAP_MPN, "4.7uF", "C") for r in ("C1", "C2", "C15")),
        ("C17", "GRM188R60J475KE19D", "4.7uF", "C"),
        *((r, LIM_OUT_MPN, "47uF", "C0805") for r in ("C16", "C18")),
        *((r, SERVICE_R_MPN, "220", "R") for r in ("R25", "R26")),
    ]
    for ref, mpn, val, role in checks:
        p = components.get(ref, {})
        if (p.get("properties", {}).get("MPN") != mpn
                or p.get("footprint") != product_footprint_id(FP[role])
                or p.get("value") != val or p.get("dnp")):
            FAIL.append(f"{ref}: expected fitted {val} ({mpn}, {product_footprint_id(FP[role])}), got {p}")

    # ---- J2 straddle header, RN1-RN4, D2-D5, J3/J4, J6, J7 ----
    for pin, net, _face, _label in J2_PINS:
        expect(nets, pad2net, net, f"J2-{pin}")
    arrays = {"D2": "RN1", "D3": "RN2", "D4": "RN3", "D5": "RN4"}
    expect_nc(pad2net, "RN1-4", "RN1-5")
    for array, pack in arrays.items():
        expected_io = []
        for i, signal in enumerate(PACK_SIGNALS[pack]):
            net = signal + "_J"
            expect(nets, pad2net, signal, f"{pack}-{i+1}")
            expect(nets, pad2net, net, f"{pack}-{8-i}")
            expected_io.append(pcb_net_name(net))
        io = [pad2net.get((array, p)) for p in ("1", "2", "4", "5")]
        routed = sorted(n for n in io if n is not None and not n.startswith("unconnected-"))
        if routed != sorted(expected_io):
            FAIL.append(f"{array}: expected protected nets {expected_io}, got {io}")
        expect(nets, pad2net, "GND", f"{array}-3", f"{array}-8")
        expect_nc(pad2net, *(f"{array}-{p}" for p in (6, 7, 9, 10)))
    expect_nc(pad2net, "D2-1")
    for header, first in GPIO_BANKS:
        for i in range(4):
            expect(nets, pad2net, f"TGPIO{first+i}_J", f"{header}-{i+1}")
    for signal, ref in [("ISP_UART0_TX", "R25"), ("ISP_UART0_RX", "R26")]:
        pin = str(J6_PINS[signal + "_J"])
        expect(nets, pad2net, signal, f"{ref}-1")
        if nets.get(pcb_net_name(signal + "_J")) != {(ref, "2"), ("J6", pin)}:
            FAIL.append(f"J6-{pin}: expected series connection via {ref}")
    for net, pin in J6_PINS.items():
        expect(nets, pad2net, net, f"J6-{pin}")
    for net, pin in J7_PINS.items():
        expect(nets, pad2net, net, f"J7-{pin}")

    for n in map(pcb_net_name, ["+3V3", "GND", "VBUS", "VDDA", "+5V_OUT", "+3V3_OUT",
                                "VDD_SOC", "DCDC_LP", "USB_DP", "USB_DN", *CLOCK_NETS, "BOOT0", "MCU_RESETN"]):
        if n not in nets:
            FAIL.append(f"net '{n}' missing")

    if FAIL:
        print(f"VERIFY FAILED: {len(FAIL)} problems")
        for f in FAIL:
            print("  -", f)
        sys.exit(1)
    for ref, (kohm, _, _) in LIMIT_RESISTORS.items():
        print(f"{ref} = {kohm}k, SGM2593D nominal ILIM ~{LIMIT_TYP_MA[ref]} mA")
    print(f"VERIFY OK: all HPM5301IEG1 pinout, protection, DCDC & dual-limiter assertions passed ({len(nets)} nets, {len(components)} components)")


if __name__ == "__main__":
    main()
