#!/usr/bin/env python3
"""Measure the Front-L1 USB 2.0 HS differential paths (J1 -> D1 -> U1).

Geometric and reference-plane verification only; not an impedance or HS eye simulation.
"""
import hashlib
import heapq
import math
import sys
from collections import defaultdict
from pathlib import Path

import pcbnew
import pcb_common as pc
from sexp import find
from product_config import pcb_net_name

USB_CHANNELS = {
    'DN': {'j_pins': ('A7', 'B7'), 'd1_pins': ('1', '6'), 'u1_pin': '43'},
    'DP': {'j_pins': ('A6', 'B6'), 'd1_pins': ('3', '4'), 'u1_pin': '44'},
}


def xy(pos):
    return (pos.x, pos.y)


def graph(board, net):
    """Layer-aware graph with T-junctions at pads, vias and trace endpoints (nm)."""
    adj = defaultdict(list)
    points = defaultdict(set)
    traces, vias = [], []
    outer = (pcbnew.F_Cu, pcbnew.B_Cu)
    pads = {}
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() == net:
                layer = next((l for l in outer if p.IsOnLayer(l)), None)
                if layer is None:
                    continue
                key = (layer, *xy(p.GetPosition()))
                pads[fp.GetReference(), p.GetNumber()] = key
                points[layer].add(key[1:])
    for t in board.GetTracks():
        if t.GetNetname() != net:
            continue
        a, b = xy(t.GetStart()), xy(t.GetEnd())
        if t.GetClass() == 'PCB_VIA':
            vias.append(a)
            for l in outer:
                points[l].add(a)
        else:
            l = t.GetLayer()
            if l in outer:
                points[l].update((a, b))
                traces.append((l, a, b))

    def link(a, b, mm_len):
        adj[a].append((b, mm_len))
        adj[b].append((a, mm_len))

    for l, a, b in traces:
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        if not length:
            continue
        hits = []
        for x, y in points[l]:
            u, v = x - a[0], y - a[1]
            along = (u * dx + v * dy) / length
            if 0 <= u * dx + v * dy <= dx * dx + dy * dy and abs(u * dy - v * dx) / length < 1000:
                hits.append((along, (l, x, y)))
        hits.sort()
        for (s, p), (e, q) in zip(hits, hits[1:]):
            link(p, q, (e - s) / 1e6)

    thickness = pc.to_mm(board.GetDesignSettings().GetBoardThickness())
    for v in vias:
        link((outer[0], *v), (outer[1], *v), thickness)
    return adj, pads


def path(g, src, dst):
    adj, pads = g
    if src not in pads or dst not in pads:
        return None
    start, goal = pads[src], pads[dst]
    todo, prev, dist = [(0, start)], {}, {start: 0}
    while todo:
        d, n = heapq.heappop(todo)
        if d != dist[n]:
            continue
        if n == goal:
            nodes = [n]
            while n != start:
                n = prev[n]
                nodes.append(n)
            return d, nodes[::-1]
        for q, w in adj[n]:
            if d + w < dist.get(q, math.inf):
                dist[q], prev[q] = d + w, n
                heapq.heappush(todo, (d + w, q))
    return None


def report(board_path):
    board = pcbnew.LoadBoard(str(board_path))
    lines = [f'USB geometry: {board_path} SHA-256 {hashlib.sha256(Path(board_path).read_bytes()).hexdigest()}']
    ok = True

    d1 = board.FindFootprintByReference('D1')
    d1_front = d1 is not None and d1.GetLayer() == pcbnew.F_Cu
    lines.append(f'D1 front placement: {d1_front}')
    ok &= d1_front

    groups = find(pc.footprint_expr(d1), 'jumper_pad_groups') or [] if d1 else []
    l2_zones = [
        z for z in board.Zones()
        if not z.GetIsRuleArea() and z.GetNetname() == 'GND' and z.IsOnLayer(pcbnew.In1_Cu)
    ]

    pol_paths = {}
    for pol, spec in USB_CHANNELS.items():
        net = pcb_net_name('USB_' + pol)
        g = graph(board, net)
        adj, pads = g
        p_in, p_out = spec['d1_pins']
        if (any(set(grp) == {p_in, p_out} for grp in groups[1:])
                and ('D1', p_in) in pads and ('D1', p_out) in pads):
            a, b = pads['D1', p_in], pads['D1', p_out]
            adj[a].append((b, 0.0))
            adj[b].append((a, 0.0))

        routes = {}
        for face, jpin in zip('AB', spec['j_pins']):
            routes[face] = path(g, ('J1', jpin), ('U1', spec['u1_pin']))
        pol_paths[pol] = (g, routes)

        # Every routed edge on USB_DN/USB_DP must lie on J1.A/B -> U1 (no stubs).
        edges = {frozenset((p, q)) for p, nbrs in adj.items() for q, _ in nbrs}
        used = {
            frozenset((p, q))
            for route in routes.values() if route
            for p, q in zip(route[1], route[1][1:])
        }
        if edges - used:
            lines.append(f'FAIL USB_{pol}: copper outside J1.A/B -> U1.{spec["u1_pin"]} paths ({len(edges - used)} extra edges)')
            ok = False

        # Verify continuous filled L2 (In1.Cu) GND directly beneath all USB_DN/USB_DP segments.
        missing_ref = 0
        non_front = 0
        for t in board.GetTracks():
            if t.GetNetname() != net:
                continue
            if t.GetClass() == 'PCB_VIA' or t.GetLayer() != pcbnew.F_Cu:
                non_front += 1
                continue
            lmm = t.GetLength() / 1e6
            n = max(4, int(lmm / 0.1))
            a, b = t.GetStart(), t.GetEnd()
            for i in range(n + 1):
                pt_i = pcbnew.VECTOR2I(int(a.x + (b.x - a.x) * i / n), int(a.y + (b.y - a.y) * i / n))
                if not any(z.HitTestFilledArea(pcbnew.In1_Cu, pt_i) for z in l2_zones):
                    missing_ref += 1
        if non_front:
            lines.append(f'FAIL USB_{pol}: {non_front} non-F.Cu tracks/vias on Front-L1 USB path')
            ok = False
        if missing_ref:
            lines.append(f'FAIL USB_{pol}: {missing_ref} sample points missing filled L2 GND reference')
            ok = False

    for face in 'AB':
        lengths = []
        for pol, spec in USB_CHANNELS.items():
            g, routes = pol_paths[pol]
            route = routes[face]
            if not route:
                lines.append(f'FAIL HS/{face} {pol}: no routed path J1.{spec["j_pins"][0 if face == "A" else 1]} -> U1.{spec["u1_pin"]}')
                ok = False
                continue
            length_mm, nodes = route
            protected = all(g[1].get(('D1', p)) in nodes for p in spec['d1_pins'])
            vias = sum(p[0] != q[0] for p, q in zip(nodes, nodes[1:]))
            all_front = all(node[0] == pcbnew.F_Cu for node in nodes)
            ok &= protected and vias == 0 and all_front
            lengths.append(length_mm)
            lines.append(
                f'HS/{face} {pol}: {length_mm:.3f} mm; D1 inline={protected}; '
                f'F.Cu only={all_front}; outer-layer changes={vias}'
            )
        if len(lengths) == 2:
            skew = abs(lengths[0] - lengths[1])
            ok &= skew <= 2.0
            lines.append(f'HS/{face} skew {skew:.3f} mm (limit 2.000 mm)')

    lines.append('GEOMETRY RESULT: ' + ('PASS' if ok else 'FAIL'))
    return '\n'.join(lines) + '\n', ok


if __name__ == '__main__':
    text, ok = report(sys.argv[1] if len(sys.argv) > 1 else pc.PCB)
    print(text, end='')
    sys.exit(not ok)
