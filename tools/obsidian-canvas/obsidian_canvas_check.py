#!/usr/bin/env python3
"""Check a JSON Canvas file against Obsidian's real canvas layout rules.

Obsidian (checked against 1.15.1 app.css/app.js) draws some things at a size
that does NOT follow the canvas zoom:

* zoom multiplier ``zm = 1 / sqrt(scale)``. When zoomed out, edge labels and
  group titles grow in canvas units by ``zm`` (they shrink on screen more slowly
  than cards do).
* Edge label: font 20px (``--font-ui-large``), line-height 1.3, padding 6px,
  max-width 17em, all multiplied by ``zm``; centred on the bezier midpoint.
  ``\n`` in a label is a real line break (``white-space: pre-wrap``).
* Edge path: cubic bezier from the side midpoints, control points pushed out
  along each side by ``clamp(distance / 2, 70, 150)``.
* Group title: 1.5em (24px) text plus 4px/8px padding, scaled by ``zm``, sits
  above the group's top-left corner and is clipped (ellipsis) to the group
  width.
* "Zoom to fit" scale = min(viewW / (bboxW * 1.1), viewH / (bboxH * 1.1)).
  Below scale ~0.31 (zoom log2 <= -1.7) Obsidian hides card text and shows
  blank placeholders.

So a layout that is clean at 100% zoom can still collide at "zoom to fit".
This script checks at the fit scale of a given viewport (default: the canvas
area of a ~940x660 window). A layout clean at that scale is clean at every
closer zoom, because labels only get smaller in canvas units as you zoom in.

Usage: obsidian_canvas_check.py FILE.canvas [--view 894x583] [--view 1400x830]
Exit status 1 on any problem; "warning" lines (a route drawn underneath
another route's label) are worth fixing but do not fail. Text widths are
estimated with DejaVu Sans plus a margin; confirm in Obsidian (see README.md).
"""
import argparse
import json
import math
import sys
from itertools import combinations
from pathlib import Path

try:
    from PIL import ImageFont
except ImportError:  # pragma: no cover
    ImageFont = None

# (font file, width factor). DejaVu Sans is ~10% wider than the Inter / SF /
# Segoe UI fonts Obsidian normally uses; with an 8% margin on top it gives a safe estimate
# and the same answer on any machine that has it.
FONTS = [
    ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 1.08),
    ('/usr/share/fonts/TTF/DejaVuSans.ttf', 1.08),
    ('/Library/Fonts/DejaVuSans.ttf', 1.08),
]
FALLBACK_EM = 0.62  # average character width in em when no font file is found
GAP = 12            # minimum clear space between label boxes and other things
_font_cache = {}


def text_width(text, px):
    if ImageFont:
        for path, factor in FONTS:
            if Path(path).exists():
                key = (path, px)
                if key not in _font_cache:
                    _font_cache[key] = ImageFont.truetype(path, px)
                return _font_cache[key].getlength(text) * factor
    return len(text) * px * FALLBACK_EM


def wrap_lines(text, px, max_w):
    out = []
    for para in text.split('\n'):
        line = ''
        for word in para.split(' '):
            trial = (line + ' ' + word).strip()
            if line and text_width(trial, px) > max_w:
                out.append(line)
                line = word
            else:
                line = trial
        out.append(line)
    return out


def side_point(n, side):
    x, y, w, h = n['x'], n['y'], n['width'], n['height']
    return {'left': (x, y + h / 2), 'right': (x + w, y + h / 2),
            'top': (x + w / 2, y), 'bottom': (x + w / 2, y + h)}[side]


def push(p, side, d):
    dx, dy = {'left': (-d, 0), 'right': (d, 0), 'top': (0, -d), 'bottom': (0, d)}[side]
    return p[0] + dx, p[1] + dy


def bezier(e, nodes):
    a = side_point(nodes[e['fromNode']], e['fromSide'])
    b = side_point(nodes[e['toNode']], e['toSide'])
    d = min(max(math.dist(a, b) / 2, 70), 150)
    return a, push(a, e['fromSide'], d), push(b, e['toSide'], d), b


def point(curve, t):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = curve
    u = 1 - t
    c = (u ** 3, 3 * t * u * u, 3 * t * t * u, t ** 3)
    return (c[0] * x0 + c[1] * x1 + c[2] * x2 + c[3] * x3,
            c[0] * y0 + c[1] * y1 + c[2] * y2 + c[3] * y3)


def rect(n):
    return (n['x'], n['y'], n['x'] + n['width'], n['y'] + n['height'])


def hit(a, b, gap=0):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def inside(a, b, pad=0):
    return b[0] + pad <= a[0] and b[1] + pad <= a[1] and a[2] <= b[2] - pad and a[3] <= b[3] - pad


def fit_scale(nodes, view):
    xs = [r for n in nodes for r in (rect(n)[0], rect(n)[2])]
    ys = [r for n in nodes for r in (rect(n)[1], rect(n)[3])]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    return min(1, view[0] / (w * 1.1), view[1] / (h * 1.1)), (w, h)


def title_width(label, zm):
    return (text_width(label, 24) + 16) * zm


def check(canvas, view, group_pad=40):
    nodes = {n['id']: n for n in canvas['nodes']}
    groups = [n for n in canvas['nodes'] if n['type'] == 'group']
    cards = [n for n in canvas['nodes'] if n['type'] != 'group']
    s, bbox = fit_scale(canvas['nodes'], view)
    zm = 1 / math.sqrt(s)
    problems, warnings = [], []

    # Group titles: above the group, scaled by zm, clipped to the group width.
    titles = {}
    for g in groups:
        label = g.get('label', '')
        w = title_width(label, zm)
        h = (24 + 8) * zm
        top_gap = 4 * zm
        titles[g['id']] = (g['x'], g['y'] - top_gap - h, g['x'] + w, g['y'] - top_gap)
        if label and w > g['width']:
            problems.append(f'group title clipped: {label!r} needs {w:.0f}px, group is {g["width"]}px wide')
    # Cards vs cards, cards vs titles, group membership.
    for a, b in combinations(cards, 2):
        if hit(rect(a), rect(b), 40):
            problems.append(f'cards closer than 40px or overlapping: {a["id"]} / {b["id"]}')
    for gid, t in titles.items():
        for c in cards:
            if hit(t, rect(c), GAP):
                problems.append(f'group title of {gid} hits card {c["id"]}')
        for g2 in groups:
            if g2['id'] != gid and hit(t, rect(g2), GAP):
                problems.append(f'group title of {gid} overlaps group {g2["id"]}')
    for c in cards:
        for g in groups:
            if hit(rect(c), rect(g)) and not inside(rect(c), rect(g), group_pad):
                problems.append(f'card {c["id"]} straddles group {g["id"]} or is within {group_pad}px of its edge')

    # Edge labels at the bezier midpoint.
    boxes = []
    for e in canvas['edges']:
        curve = bezier(e, nodes)
        label = e.get('label')
        if label:
            lines = wrap_lines(label, 20, 17 * 20)
            w = (max(text_width(l, 20) for l in lines) + 12) * zm
            h = (len(lines) * 20 * 1.3 + 12) * zm
            cx, cy = point(curve, 0.5)
            box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
            boxes.append((e['id'], label, box))
            for c in cards:
                if hit(box, rect(c), GAP):
                    problems.append(f'label {label!r} ({e["id"]}) sits on card {c["id"]}')
            for gid, t in titles.items():
                if hit(box, t, GAP):
                    problems.append(f'label {label!r} ({e["id"]}) hits group title of {gid}')
        # Path must not run underneath unrelated cards.
        for c in cards:
            if c['id'] in (e['fromNode'], e['toNode']):
                continue
            r = rect(c)
            if any(r[0] < p[0] < r[2] and r[1] < p[1] < r[3] for p in (point(curve, i / 60) for i in range(61))):
                problems.append(f'path {e["id"]} {e["fromNode"]}->{e["toNode"]} runs under card {c["id"]}')
    # A path drawn through another route's label is hidden behind the label.
    for e in canvas['edges']:
        curve = bezier(e, nodes)
        pts = [point(curve, i / 80) for i in range(81)]
        for ib, lb, b in boxes:
            if ib != e['id'] and any(b[0] < p[0] < b[2] and b[1] < p[1] < b[3] for p in pts):
                warnings.append(f'path {e["id"]} {e["fromNode"]}->{e["toNode"]} runs under label {lb!r} ({ib})')
    for (ia, la, a), (ib, lb, b) in combinations(boxes, 2):
        if hit(a, b, GAP):
            problems.append(f'labels collide: {la!r} ({ia}) / {lb!r} ({ib})')
    return s, zm, bbox, boxes, titles, problems, warnings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('canvas')
    ap.add_argument('--view', action='append', help='canvas viewport WxH in CSS px')
    args = ap.parse_args()
    canvas = json.loads(Path(args.canvas).read_text())
    failed = False
    for v in args.view or ['894x583']:
        view = tuple(map(int, v.split('x')))
        s, zm, bbox, _, _, problems, warnings = check(canvas, view)
        print(f'view {v}: bbox {bbox[0]:.0f}x{bbox[1]:.0f}, fit scale {s:.3f}, zoom multiplier {zm:.2f}'
              + ('  (card text hidden at this zoom)' if math.log2(s) <= -1.7 else ''))
        for p in problems:
            print('  ' + p)
        for w in warnings:
            print('  warning: ' + w)
        failed |= bool(problems)
    print('FAIL' if failed else 'OK')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
