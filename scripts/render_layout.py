#!/usr/bin/env python3
"""Render the ailink-hv2 product layout from actual PCB positions, without routing copper."""
from pathlib import Path
import xml.etree.ElementTree as ET

import pcbnew
import pcb_common as pc
from product_config import X0, Y0, X1, Y1, CORNER_R, HEADER_Y, J2_PINS, LIMIT_TYP_MA, REVISION, MCU_CENTER, U1_EP_REAR_KEEPOUT, j2_row

NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('', NS)
SCALE = 12


def element(parent, tag, **attrs):
    return ET.SubElement(
        parent,
        '{' + NS + '}' + tag,
        {key.replace('_', '-'): str(value) for key, value in attrs.items()},
    )


def label(parent, x, y, value, size=15, color='#42566b', anchor='start', **attrs):
    e = element(parent, 'text', x=x, y=y, fill=color, font_size=size, text_anchor=anchor, **attrs)
    e.text = value
    return e


def main():
    board = pcbnew.LoadBoard(pc.PCB)
    length, width = X1 - X0, Y1 - Y0
    size = f'{length:g} × {width:g} mm'
    root = ET.Element(
        '{' + NS + '}svg',
        width='1600',
        height='780',
        viewBox='0 0 1600 780',
        role='img',
        attrib={'aria-labelledby': 'title desc'},
    )
    element(root, 'title', id='title').text = f'ailink {REVISION} · HPM5301 实际 PCB 正反面布局'
    element(root, 'desc', id='desc').text = (
        f'同一块 {size} 四层产品板（无 VIPPO、无外置 Flash、无外置 USB PHY）。USB-C 在左，2×6 夹板针在右。'
        '正面为 HPM5301IEG1、正面内联 USB ESD D1、正面零换层 24 MHz 无源晶振 Y1、双 UART 与逐针对齐的四颗通信灯，PWR 与 RGB STATUS 在 USB 两侧。'
        '背面沿长轴翻面显示 USB-C 端沉金横标、BCT2057 LDO、双路 SGM2593D 限流开关、超薄 DCDC 电感 L1、ESD、ISP/JTAG 触点。'
        '长边各四个可选焊接 GPIO 孔，无用户按键。元件中心和焊盘来自 PCB，器件本体为示意。'
    )
    element(root, 'style').text = 'text{font-family:"Noto Sans CJK SC","DejaVu Sans",sans-serif}'
    element(root, 'rect', width=1600, height=780, fill='#f5f7fa')
    label(root, 60, 45, 'ailink-hv2 · 产品版布局', 29, '#172838', font_weight=700)
    label(root, 1530, 44, f'{REVISION} / HPM5301 / {size} / 无用户按键', 17, anchor='end')

    copper = '#cfb574'
    bodies = {
        'U1': (6.0, 6.0),
        'U3': (2.0, 2.0),
        'U4': (2.0, 2.0),
        'U5': (2.0, 2.0),
        'C16': (2.0, 1.25), 'C18': (2.0, 1.25),
        'L1': (2.0, 1.6),
        'Y1': (3.2, 2.5),
        'D1': (1.2, 1.6),
        'D7': (1.0, 0.6),
        'D8': (2.0, 2.0),
        **dict.fromkeys(('RN1', 'RN2', 'RN3', 'RN4'), (1.0, 2.0)),
        **dict.fromkeys(('D2', 'D3', 'D4', 'D5'), (1.0, 2.5)),
    }
    names = {
        'U1': 'HPM5301',
        'U3': 'LDO',
        'U4': '5V LIM',
        'U5': '3V3 LIM',
        'L1': '4.7uH',
        'Y1': '24 MHz',
        'D1': 'D1',
        'D2': 'D2',
        'D3': 'D3',
        'D4': 'D4',
        'D5': 'D5',
        'D7': 'TVS',
    }

    for side, ox in [('F', 60), ('B', 830)]:
        oy = 185
        front = side == 'F'
        layer = pcbnew.F_Cu if front else pcbnew.B_Cu

        def project(x, y):
            return ox + (x - X0) * SCALE, oy + ((y - Y0) if front else (Y1 - y)) * SCALE

        def rect(x, y, w, h, fill, **attrs):
            px, py = project(x, y)
            return element(
                root, 'rect',
                x=px - w * SCALE / 2, y=py - h * SCALE / 2,
                width=w * SCALE, height=h * SCALE,
                fill=fill, **attrs,
            )

        label(root, ox, 104, '正面' if front else '背面', 23, '#172838', font_weight=700)
        label(
            root, ox, 136,
            'HPM5301 · 正面 USB HS / 24 MHz 零换层直连 · 通信灯正对针位' if front else '双路限流 / DCDC / 保护 · 沿长轴翻面，USB 在左',
            16,
        )
        element(root, 'path', d=f'M {ox} 177 V 157 H {ox + length * SCALE} V 177', fill='none', stroke='#8191a3')
        label(root, ox + length * SCALE / 2, 151, f'{length:g} mm', 14, anchor='middle')
        element(
            root, 'rect',
            x=ox, y=oy, width=length * SCALE, height=width * SCALE,
            rx=CORNER_R * SCALE, fill='#1c2b30', stroke='#53656b', stroke_width=2,
            id=side + '-board', data_width_mm=length, data_height_mm=width,
        )
        y_mid = (Y0 + Y1) / 2
        if not front:
            # Show USB shell outline and U1 EP backside non-VIPPO keepout window (2x2 vias)
            ep_w = U1_EP_REAR_KEEPOUT[2] - U1_EP_REAR_KEEPOUT[0]
            ep_h = U1_EP_REAR_KEEPOUT[3] - U1_EP_REAR_KEEPOUT[1]
            rect(103.65, y_mid, 8.6, 9.0, 'none', stroke='#6c8188', stroke_dasharray='5 5')
            rect(MCU_CENTER[0], MCU_CENTER[1], ep_w, ep_h, 'none', stroke='#577078', stroke_dasharray='5 5')

        # Straddle header body and outward pins (illustrative; PCB pads are exact).
        rect(X1 + 1.27, (HEADER_Y[0] + HEADER_Y[-1]) / 2, 2.54, 15.24, '#182029', rx=2)
        for y in HEADER_Y:
            px, py = project(X1, y)
            qx, _ = project(X1 + 8.5, y)
            element(root, 'path', d=f'M {px - 2.8 * SCALE} {py} H {qx}', stroke='#d5bf85', stroke_width=0.64 * SCALE)

        footprints = sorted(board.GetFootprints(), key=lambda fp: fp.GetReference())
        for fp in footprints:
            for pad in fp.Pads():
                if not pad.IsOnLayer(layer):
                    continue
                pos = pad.GetPosition()
                x, y = pc.to_mm(pos.x), pc.to_mm(pos.y)
                bb = pad.GetBoundingBox()
                w, h = pc.to_mm(bb.GetWidth()), pc.to_mm(bb.GetHeight())
                px, py = project(x, y)
                if pad.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
                    element(root, 'circle', cx=px, cy=py, r=w * SCALE / 2, fill=copper)
                else:
                    rect(x, y, w, h, copper, rx=min(w, h) * SCALE * 0.15)
                if pad.GetDrillSize().x:
                    ds = pad.GetDrillSize()
                    dw, dh = pc.to_mm(ds.x), pc.to_mm(ds.y)
                    if abs(dw - dh) < 0.01:
                        element(root, 'circle', cx=px, cy=py, r=dw * SCALE / 2, fill='#f5f7fa')
                    else:
                        rect(x, y, dw, dh, '#f5f7fa', rx=min(dw, dh) * SCALE / 2)

        for fp in footprints:
            ref = fp.GetReference()
            if fp.GetLayer() != layer or ref.startswith(('J', 'TP')):
                continue
            pos = fp.GetPosition()
            x, y = pc.to_mm(pos.x), pc.to_mm(pos.y)
            if ref in bodies:
                w, h = bodies[ref]
            elif ref.startswith(('D', 'U')):
                w, h = (1.6, 0.8) if ref in ('D9', 'D10', 'D11', 'D12', 'D13') else (1.7, 2.9)
            elif ref.startswith('R') or '0402' in str(fp.GetFPID()):
                w, h = 1.0, 0.5
            else:
                w, h = 1.6, 0.8
            if round(fp.GetOrientationDegrees()) % 180 == 90:
                w, h = h, w
            fill = '#0b131b'
            if ref.startswith(('C', 'FB')):
                fill = '#8c7657'
            if ref == 'L1':
                fill = '#3b4a56'
            if ref == 'Y1':
                fill = '#a4b1b8'
            if ref in ('D9', 'D11', 'D13'):
                fill = '#75c799'
            if ref in ('D10', 'D12'):
                fill = '#e5ad5f'
            if ref == 'D8':
                fill = '#a9d4d3'
            item = rect(
                x, y, w, h, fill, rx=1.5, stroke='#96a3aa', stroke_width=0.5,
                id=side + '-' + ref, data_ref=ref,
                data_center_x_mm=x - X0, data_center_y_mm=y - Y0,
            )
            element(item, 'title').text = ref + ' ' + fp.GetValue()
            if ref == 'U1':
                pin1 = fp.FindPadByNumber('1').GetPosition()
                px, py = project(
                    x + (1 if pin1.x > pos.x else -1) * (w / 2 - 0.7),
                    y + (1 if pin1.y > pos.y else -1) * (h / 2 - 0.7),
                )
                mark = element(root, 'circle', cx=px, cy=py, r=3, fill='#c7cfd1')
                element(mark, 'title').text = 'U1 pin 1'
            if ref in names:
                px, py = project(x, y)
                fs = 13 if ref == 'U1' else (8.5 if ref in ('U4', 'U5', 'L1') else 10)
                label(
                    root, px, py + 12 if ref == 'D7' else py + 3, names[ref], fs,
                    '#e2eaf0' if ref != 'Y1' else '#172838', anchor='middle',
                )

        if front:
            rect(103.65, y_mid, 7.3, 8.94, '#c5ced4', rx=5, stroke='#788b99', stroke_width=1)
            rect(100.45, y_mid, 0.7, 7.5, '#25333d', rx=2)
            px, py = project(103.65, y_mid)
            label(root, px, py + 5, 'USB-C', 13, '#344a5a', anchor='middle')

        for item in board.GetDrawings():
            if not front and item.GetLayer() == pcbnew.B_Mask and isinstance(item, pcbnew.PCB_SHAPE):
                strokes = item.GetPolyShape()
                color, attrs = copper, {'data_mask': 'B.Mask'}
            elif item.GetClass() == 'PCB_TEXT' and item.GetLayer() == (pcbnew.F_SilkS if front else pcbnew.B_SilkS):
                strokes = pcbnew.SHAPE_POLY_SET()
                item.TransformTextToPolySet(strokes, 0, pc.mm(0.005), pcbnew.ERROR_INSIDE)
                color, attrs = '#e3edf0', {'data_silk': item.GetText()}
            else:
                continue

            def outline(chain):
                pts = [chain.CPoint(i) for i in range(chain.PointCount())]
                return 'M' + 'L'.join('%.2f,%.2f' % project(pc.to_mm(p.x), pc.to_mm(p.y)) for p in pts) + 'Z'

            for i in range(strokes.OutlineCount()):
                shape = outline(strokes.Outline(i)) + ''.join(
                    outline(strokes.Hole(i, j)) for j in range(strokes.HoleCount(i))
                )
                element(root, 'path', d=shape, fill=color, fill_rule='evenodd', **attrs)

        for pin, _net, face, name in J2_PINS:
            if face != side:
                continue
            px, py = project(X1 + 9, HEADER_Y[j2_row(pin)])
            label(root, px, py + 4, f'{pin:2}  {name}', 12, '#334b60')

    label(root, 60, 483, '器件中心与焊盘来自当前 PCB；省略走线。本体、USB 外壳和夹板针为外观示意。', 16)
    cards = [
        (60, '正面：主控、USB HS 与晶振', [
            'HPM5301IEG1 + 正面 D1 与 24 MHz 晶振 Y1 零换层直连',
            'USB 两侧 PWR / RGB STATUS；4 颗 UART 灯与 J2 逐针对齐',
            '上长边 G4～G7（I2C3/CAN）、下长边 G0～G3（SPI2/4×ADC）',
        ]),
        (560, '背面：供电、限流与维护', [
            f'典型限流 · 5 V ≈ {LIMIT_TYP_MA["R36"]} mA / 3.3 V ≈ {LIMIT_TYP_MA["R37"]} mA，供电二选一',
            '片内 DCDC 1.0 mm 超薄电感 L1 与近端去耦电容阵',
            'U1 EP 2×2 常规过孔背面避空（去 VIPPO）；内移 J6 / J7 触点',
        ]),
        (1060, '结构与电气边界', [
            f'{size} · 四层 · 1.6 mm · R{CORNER_R:g} · 无用户按键',
            '全部 15 路外部目标脚均落于复位高阻普通 GPIO，3.3 V 电平',
            '目标板自供电时勿接 J2 5 V / 3.3 V 针，仅共地连接',
        ]),
    ]
    for x, title, lines in cards:
        element(root, 'rect', x=x, y=524, width=470, height=166, rx=12, fill='#e8eef3')
        label(root, x + 20, 557, title, 19, '#20384a', font_weight=700)
        for i, line in enumerate(lines):
            label(root, x + 20, 591 + i * 29, line, 14)

    label(root, 60, 739, '前后面表示同一块板。正面上长边为 G4～G7，下长边为 G0～G3；背面上长边为 G0～G3，尾针自上而下为 12、10、8、6、4、2。', 16)
    dest = Path(__file__).resolve().parents[1] / 'docs/design/layout-options.svg'
    dest.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root)
    ET.ElementTree(root).write(dest, encoding='unicode')
    print(dest)


if __name__ == '__main__':
    main()
