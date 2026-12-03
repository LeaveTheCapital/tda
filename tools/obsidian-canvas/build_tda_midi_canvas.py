#!/usr/bin/env python3
"""Build TDA Midi.canvas from the MIDI mermaid block in docs/live-rig/audio-midi.md.

    python3 tools/obsidian-canvas/build_tda_midi_canvas.py OUTPUT.canvas

Nodes, groups, labels and solid/dotted routes come from the mermaid source and
are checked against it after writing; only positions, sides and label line
breaks are set here. The obsidian_canvas_check.py overlap check then runs at
"zoom to fit" for VIEWS; still look at the result in Obsidian (README.md).
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True  # keep __pycache__ out of the repository
import obsidian_canvas_check as occ  # noqa: E402

SOURCE = HERE.parent.parent / 'docs/live-rig/audio-midi.md'
W = 340  # default card width

# Card positions (x, y[, width, height]). Group boxes are computed from members.
CARDS = {
    # Performance controllers
    'KEYBOARD': (100, 100), 'GAMEPAD': (100, 400), 'MONOLIT': (100, 700), 'E16': (100, 1000),
    # Master clock
    'TONVERK': (1960, 160),
    # Raspberry Pi: Chataigne row, browser row, MIDI bridge row; TR-6S below the group
    'PI_USB': (1960, 1060),
    'CHATAIGNE': (2780, 700), 'LIGHTING': (3600, 700, 380, 64),
    'VISUALS': (2780, 1200), 'HDMI': (3600, 1200),
    'PYTHON_BRIDGE': (2780, 1600, 380, 100), 'ALSA_ROUTER': (3640, 1600),
    'TR6S': (3220, 2060),
    # Eurorack control
    'KENTON': (100, 1540), 'EZE_CONTROL': (1000, 1620),
    'UMIDI': (100, 1940), 'EURO1_VOICE': (1000, 1980), 'SEALEGS_CLOCK': (1000, 2440),
    'legend': (1920, 1880, 520, 380),
}
GROUP_PAD = 60
GROUP_COLORS = {'CONTROLLERS': '5', 'PI': '4', 'EURO_CONTROL': '3'}

# (from, to, occurrence) -> (fromSide, toSide). Occurrence counts repeated pairs.
SIDES = {
    ('UMIDI', 'EURO1_VOICE', 0): ('right', 'left'),
    ('UMIDI', 'EURO1_VOICE', 1): ('bottom', 'bottom'),
    ('UMIDI', 'SEALEGS_CLOCK', 0): ('bottom', 'left'),
    ('UMIDI', 'EZE_CONTROL', 0): ('right', 'left'),
    ('KENTON', 'EZE_CONTROL', 0): ('right', 'left'),
    ('PI_USB', 'ALSA_ROUTER', 0): ('bottom', 'top'),
    ('PI_USB', 'PYTHON_BRIDGE', 0): ('bottom', 'left'),
    ('PI_USB', 'VISUALS', 0): ('right', 'left'),
    ('PI_USB', 'CHATAIGNE', 0): ('right', 'left'),
    ('CHATAIGNE', 'LIGHTING', 0): ('right', 'left'),
    ('CHATAIGNE', 'VISUALS', 0): ('bottom', 'top'),
    ('VISUALS', 'HDMI', 0): ('right', 'left'),
    ('KEYBOARD', 'TONVERK', 0): ('right', 'left'),
    ('MONOLIT', 'E16', 0): ('bottom', 'top'),
    ('MONOLIT', 'PI_USB', 0): ('right', 'top'),
    ('MONOLIT', 'TONVERK', 0): ('top', 'left'),
    ('TONVERK', 'MONOLIT', 0): ('right', 'top'),
    ('TONVERK', 'PI_USB', 0): ('bottom', 'left'),
    ('E16', 'PI_USB', 0): ('right', 'left'),
    ('TR6S', 'PI_USB', 0): ('left', 'bottom'),
    ('E16', 'KENTON', 0): ('bottom', 'top'),
    ('KENTON', 'UMIDI', 0): ('bottom', 'top'),
    ('ALSA_ROUTER', 'TR6S', 0): ('bottom', 'right'),
    ('ALSA_ROUTER', 'PYTHON_BRIDGE', 0): ('left', 'right'),
    ('PYTHON_BRIDGE', 'TR6S', 0): ('bottom', 'top'),
    ('GAMEPAD', 'CHATAIGNE', 0): ('right', 'left'),
}
MAX_LINE = 18  # characters per edge-label line; Obsidian enlarges labels when zoomed out
VIEWS = ((894, 583), (1400, 830))  # canvas area of a ~940x660 and a ~1440x900 Obsidian window


def card_height(text):
    return 64 if '\n' not in text else 100


def break_label(label):
    """Wrap a label into balanced lines of at most about MAX_LINE characters.

    Obsidian draws edge labels larger when zoomed out, so short lines keep the
    label boxes narrow enough to fit between cards. Breaks never start a line
    with '·' or '/', and prefer to follow ' ·' or ','.
    """
    lines = max(-(-len(label) // MAX_LINE), 2 if len(label) > 12 else 1)
    if lines < 2:
        return label
    spaces = [i for i, ch in enumerate(label)
              if ch == ' ' and label[i - 1] != '◇' and label[i + 1] not in '·/']
    cuts = []
    for k in range(1, lines):
        target = len(label) * k / lines
        options = [i for i in spaces if i not in cuts and (not cuts or i > cuts[-1])]
        if options:
            cuts.append(min(options, key=lambda i: abs(i - target) - (3 if label[i - 1] in '·,' else 0)))
    for i in reversed(cuts):
        label = label[:i] + '\n' + label[i + 1:]
    return label


def parse(diagram):
    nodes, members, edges, group = {}, {}, [], None
    for line in map(str.strip, diagram.splitlines()):
        if not line or line == 'flowchart LR':
            continue
        if line == 'end':
            group = None
            continue
        m = re.fullmatch(r'(subgraph )?(\w+)\["(.+)"\]', line)
        if m:
            is_group, node_id, label = m.groups()
            assert node_id not in nodes, node_id
            nodes[node_id] = ('group' if is_group else 'text', label)
            if is_group:
                group = node_id
                members[group] = []
            elif group:
                members[group].append(node_id)
            continue
        m = re.fullmatch(r'(\w+) (-->|-\.->|<-->)(?:\|([^|]+)\|)? (\w+)', line)
        if not m:
            raise ValueError(f'Unhandled Mermaid: {line}')
        start, kind, label, end = m.groups()
        edges.append((start, end, (label or '').strip('"'), kind == '-.->', kind == '<-->'))
    return nodes, members, edges


def build(source):
    diagram = source.read_text().split('~~~mermaid\n', 1)[1].split('\n~~~', 1)[0]
    nodes, members, edges = parse(diagram)
    out = {}
    for node_id, (kind, label) in nodes.items():
        if kind == 'text':
            parts = label.split('<br/>')
            text = '  \n'.join([f'**{parts[0]}**', *parts[1:]])  # hard breaks survive 'strict line breaks'
            if node_id not in CARDS:
                sys.exit(f'No position for {node_id}; add it to CARDS in {Path(__file__).name}')
            x, y, *wh = CARDS[node_id]
            w, h = wh or (W, card_height(text))
            out[node_id] = dict(id=node_id, type='text', text=text, x=x, y=y, width=w, height=h)
    groups = []
    for gid, ids in members.items():
        rs = [occ.rect(out[i]) for i in ids]
        x0, y0 = min(r[0] for r in rs) - GROUP_PAD, min(r[1] for r in rs) - GROUP_PAD
        x1, y1 = max(r[2] for r in rs) + GROUP_PAD, max(r[3] for r in rs) + GROUP_PAD
        groups.append(dict(id=gid, type='group', label=nodes[gid][1], color=GROUP_COLORS[gid],
                           x=x0, y=y0, width=x1 - x0, height=y1 - y0))
    # Obsidian clips group titles to the group width, and the title grows when
    # zoomed out, so widen groups (evenly) until the title fits at fit zoom.
    for _ in range(3):
        zm = 1 / occ.fit_scale(groups + list(out.values()), VIEWS[0])[0] ** 0.5
        for g in groups:
            need = round(occ.title_width(g['label'], zm) + 24)
            if g['width'] < need:
                g['x'] -= (need - g['width']) // 2
                g['width'] = need
    x, y, w, h = CARDS['legend']
    out['legend'] = dict(id='legend', type='text', x=x, y=y, width=w, height=h, text=(
        '### TDA Midi\n'
        'Grey arrows: current wiring or a stated requirement. Two-headed arrows are two-way USB MIDI.\n\n'
        '**◇ Purple arrows:** proposed, optional or unverified (dotted in the source).\n\n'
        'Pi router and TR-6S bridge subscriptions follow pimidi main.\n\n'
        '[Source: MIDI, clock, control, and visuals]'
        '(https://github.com/LeaveTheCapital/tda/blob/main/docs/live-rig/audio-midi.md#midi-clock-control-and-visuals)'))
    seen, canvas_edges = {}, []
    for i, (start, end, label, dotted, both) in enumerate(edges, 1):
        n = seen[(start, end)] = seen.get((start, end), -1) + 1
        if (start, end, n) not in SIDES:
            sys.exit(f'No sides for route {start} -> {end} (#{n + 1}); add it to SIDES in {Path(__file__).name}')
        from_side, to_side = SIDES[(start, end, n)]
        e = dict(id=f'route-{i:02}', fromNode=start, fromSide=from_side, toNode=end, toSide=to_side, toEnd='arrow')
        if both:
            e['fromEnd'] = 'arrow'
        if dotted:
            e['color'] = '6'
            label = '◇ ' + label
        if label:
            e['label'] = break_label(label)
        canvas_edges.append(e)
    if set(CARDS) != set(out):
        sys.exit(f'CARDS lists nodes that are not in the diagram: {sorted(set(CARDS) - set(out))}')
    unused = set(SIDES) - {(a, b, n) for (a, b), count in seen.items() for n in range(count + 1)}
    if unused:
        sys.exit(f'SIDES lists routes that are not in the diagram: {sorted(unused)}')
    return {'nodes': groups + list(out.values()), 'edges': canvas_edges}, nodes, members, edges


def verify(canvas, nodes, members, edges):
    """Read the canvas back and compare it with the mermaid source."""
    by_id = {n['id']: n for n in canvas['nodes']}
    assert len(by_id) == len(canvas['nodes'])
    assert set(by_id) - {'legend'} == set(nodes)
    for nid, (kind, label) in nodes.items():
        n = by_id[nid]
        assert n['type'] == kind
        if kind == 'group':
            assert n['label'] == label
            for m in members[nid]:
                assert occ.inside(occ.rect(by_id[m]), occ.rect(n))
        else:
            assert n['text'].replace('**', '').split('  \n') == label.split('<br/>'), nid
    actual = []
    for e in canvas['edges']:
        label = e.get('label', '').replace('\n', ' ')
        dotted = e.get('color') == '6'
        assert label.startswith('◇ ') == dotted
        actual.append((e['fromNode'], e['toNode'], label.removeprefix('◇ '), dotted, e.get('fromEnd') == 'arrow'))
    assert actual == edges, 'routes differ from mermaid'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('output')
    ap.add_argument('--source', default=str(SOURCE))
    args = ap.parse_args()
    canvas, nodes, members, edges = build(Path(args.source))
    path = Path(args.output)
    # Same layout as Obsidian writes, so opening the file does not rewrite it.
    path.write_text('{\n' + ',\n'.join(
        f'\t"{key}":[\n' + ',\n'.join('\t\t' + json.dumps(item, ensure_ascii=False, separators=(',', ':'))
                                       for item in canvas[key]) + '\n\t]'
        for key in ('nodes', 'edges')) + '\n}')
    canvas = json.loads(path.read_text())
    verify(canvas, nodes, members, edges)
    print(f'{path}: {len(nodes) - len(members)} cards, {len(members)} groups, {len(edges)} routes '
          f'({sum(e[3] for e in edges)} dotted, {sum(e[4] for e in edges)} two-way) match the mermaid source.')
    ok = True
    for view in VIEWS:
        s, zm, bbox, _, _, problems, warnings = occ.check(canvas, view)
        print(f'view {view[0]}x{view[1]}: bbox {bbox[0]:.0f}x{bbox[1]:.0f}, fit scale {s:.3f}, zm {zm:.2f}')
        for p in problems:
            print('  ' + p)
        for w in warnings:
            print('  warning: ' + w)
        ok &= not problems
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
