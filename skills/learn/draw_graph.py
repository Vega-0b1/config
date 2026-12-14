#!/usr/bin/env python3
"""Draw a small weighted graph for a /learn GRIND variant.

Usage: draw_graph.py OUT.png EDGE [EDGE ...]
  EDGE is <a>-<b>:<label>, for example u-v:2 or v-z:dv(z)=5.
  Append ~ to the label for a dashed edge (a known distance, not a link):
  v-z:dv(z)=5~

Nodes sit on an uneven ellipse in first-seen order, drawn in the homework
style: thin lines, uppercase node names in roomy circles, small cost labels. Each cost label goes beside its
edge, at the point along the edge farthest from the other labels and nodes.
Writes OUT.svg (the drawn source) and OUT.png (rsvg-convert render).
"""

from dataclasses import dataclass
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys

RADIUS: int = 22
WIDTH: int = 480
HEIGHT: int = 380
RING_X: int = 180
RING_Y: int = 135
STROKE: str = '1.1'
# Per-node radial scale and angle nudge (radians) so the layout is not a regular polygon.
RING_SCALE: tuple[float, ...] = (1.0, 0.86, 1.04, 0.9, 1.06, 0.88)
ANGLE_NUDGE: tuple[float, ...] = (0.0, 0.2, -0.14, 0.24, -0.18, 0.12)
EDGE_PATTERN: re.Pattern[str] = re.compile(r'^([^-:\s]+)-([^-:\s]+):(.+)$')
LABEL_POSITIONS: tuple[float, ...] = (0.5, 0.35, 0.65, 0.25, 0.75)


@dataclass(frozen=True)
class Edge:
    a: str
    b: str
    label: str
    dashed: bool


def parse_edges(args: list[str]) -> list[Edge]:
    edges: list[Edge] = []
    for arg in args:
        match: re.Match[str] | None = EDGE_PATTERN.match(arg)
        if match is None:
            raise ValueError(f'bad edge {arg!r}: expected <a>-<b>:<label>')
        a, b, label = match.groups()
        if a == b:
            raise ValueError(f'bad edge {arg!r}: both ends are {a}')
        dashed: bool = label.endswith('~')
        edges.append(Edge(a, b, label.rstrip('~'), dashed))
    if not edges:
        raise ValueError('no edges given')
    return edges


def layout(edges: list[Edge]) -> dict[str, tuple[float, float]]:
    names: list[str] = []
    for edge in edges:
        for name in (edge.a, edge.b):
            if name not in names:
                names.append(name)
    cx: float = WIDTH / 2
    cy: float = HEIGHT / 2
    count: int = len(names)
    nodes: dict[str, tuple[float, float]] = {}
    # Start at the left so the source node (named first) sits on the left edge.
    for i, name in enumerate(names):
        angle: float = 2 * math.pi * i / count + ANGLE_NUDGE[i % len(ANGLE_NUDGE)]
        scale: float = RING_SCALE[i % len(RING_SCALE)]
        nodes[name] = (cx - RING_X * scale * math.cos(angle), cy - RING_Y * scale * math.sin(angle))
    return nodes


def segment_distance(point: tuple[float, float],
                     segment: tuple[tuple[float, float], tuple[float, float]]) -> float:
    (ax, ay), (bx, by) = segment
    px, py = point
    span: float = (bx - ax) ** 2 + (by - ay) ** 2
    t: float = 0.0 if span == 0 else max(0.0, min(1.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / span))
    return math.dist(point, (ax + (bx - ax) * t, ay + (by - ay) * t))


def place_label(start: tuple[float, float], end: tuple[float, float], offset: float,
                taken: list[tuple[float, float]],
                others: list[tuple[tuple[float, float], tuple[float, float]]]) -> tuple[float, float]:
    ax, ay = start
    bx, by = end
    length: float = math.hypot(bx - ax, by - ay)
    nx, ny = -(by - ay) / length, (bx - ax) / length
    best: tuple[float, float] = (ax, ay)
    best_gap: float = -1.0
    for t in LABEL_POSITIONS:
        for side in (1, -1):
            point: tuple[float, float] = (ax + (bx - ax) * t + nx * offset * side,
                                          ay + (by - ay) * t + ny * offset * side)
            # Keep clear of nodes, earlier labels, and every other edge's line (so no label sits on a crossing).
            gap: float = min(min((math.dist(point, other) for other in taken), default=math.inf),
                             min((segment_distance(point, line) for line in others), default=math.inf))
            if gap > best_gap:
                best, best_gap = point, gap
    return best


def graph_svg(edges: list[Edge]) -> str:
    nodes: dict[str, tuple[float, float]] = layout(edges)
    taken: list[tuple[float, float]] = list(nodes.values())
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" font-family="DejaVu Sans, sans-serif">\n',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#fff"/>\n',
    ]
    for edge in edges:
        ax, ay = nodes[edge.a]
        bx, by = nodes[edge.b]
        length: float = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / length, (by - ay) / length
        dash: str = ' stroke-dasharray="6 5"' if edge.dashed else ''
        parts.append(f'<line x1="{ax + ux * RADIUS:.1f}" y1="{ay + uy * RADIUS:.1f}" '
                     f'x2="{bx - ux * RADIUS:.1f}" y2="{by - uy * RADIUS:.1f}" '
                     f'stroke="#333" stroke-width="{STROKE}"{dash}/>\n')
        # A label is wider than it is tall, so it needs more room beside a steep line than a flat one.
        offset: float = 11 + max(0.0, len(edge.label) * 3.9 - 4) * abs(uy)
        others: list[tuple[tuple[float, float], tuple[float, float]]] = [
            (nodes[other.a], nodes[other.b]) for other in edges if other is not edge]
        lx, ly = place_label((ax, ay), (bx, by), offset, taken, others)
        taken.append((lx, ly))
        parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="13" fill="#222" text-anchor="middle" '
                     f'dominant-baseline="central">{edge.label}</text>\n')
    for name, (x, y) in nodes.items():
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{RADIUS}" fill="#fff" stroke="#333" '
                     f'stroke-width="{STROKE}"/>\n'
                     f'<text x="{x:.1f}" y="{y:.1f}" font-size="12" fill="#222" text-anchor="middle" '
                     f'dominant-baseline="central">{name.upper()}</text>\n')
    parts.append('</svg>\n')
    return ''.join(parts)


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        print(__doc__, file=sys.stderr)
        return 2
    converter: str | None = shutil.which('rsvg-convert')
    if converter is None:
        print('error: rsvg-convert not found', file=sys.stderr)
        return 2
    try:
        edges: list[Edge] = parse_edges(argv[2:])
    except ValueError as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    png: Path = Path(argv[1]).resolve()
    svg: Path = png.with_suffix('.svg')
    svg.parent.mkdir(parents=True, exist_ok=True)
    svg.write_text(graph_svg(edges), encoding='utf-8')
    subprocess.run([converter, '--zoom', '1.5', '-o', str(png), str(svg)], check=True)
    print(png)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
