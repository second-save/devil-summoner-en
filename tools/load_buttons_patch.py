#!/usr/bin/env python3
"""Load / save screen memory buttons in English: 本体 -> SYSTEM, カートリッジ -> CARTRIDGE.

Raw RGB555 VDP1 sprites, 104x24, a lit and a dim copy of each, identical in LOAD.BIN and SAVE.BIN (the sprite
tables at LOAD 0x51680 / SAVE 0x50570 point at them). Text style of the LOAD / NEW GAME / SAVE buttons: 11-row
serif capitals at rows 6-16, lit = ink 0xFFFF with a 0x8000 shadow at (+1,+1), dim = ink 0x8000 with a 0xB166
highlight at (+1,+1). The kanji are erased the same way (ink + its (+1,+1) pixel), filled by interpolating each row
between the plate pixels either side. A D E G M S are copied from the original buttons; C R T I Y drawn to match."""
import os, sys
OFFSETS = {'LOAD.BIN': {'SYSTEM': (0x380ec, 0x36d6c), 'CARTRIDGE': (0x3fa2c, 0x3466c)},
           'SAVE.BIN': {'SYSTEM': (0x383f0, 0x37070), 'CARTRIDGE': (0x3fd30, 0x34970)}}
W, H, TOP = 104, 24, 6
LIT, DIM = (0xFFFF, 0x8000), (0x8000, 0xB166)   # (ink, shadow)
GLYPHS = {
    'A': ['......#.....', '......#.....', '.....###....', '.....###....', '....#..##...', '....#..##...',
          '...#....##..', '...#######..', '..#......##.', '..#......##.', '####....####'],
    'C': ['....###.#', '..##...##', '.##.....#', '##.......', '##.......', '##.......', '##.......', '##.......',
          '.##.....#', '..##...#.', '....###..'],
    'D': ['#######....', '..##...##..', '..##....##.', '..##.....##', '..##.....##', '..##.....##', '..##.....##',
          '..##.....##', '..##....##.', '..##...##..', '#######....'],
    'E': ['#########..', '..##....#..', '..##.....#.', '..##.......', '..##...#...', '..######...', '..##...#...',
          '..##.......', '..##......#', '..##.....#.', '##########.'],
    'G': ['....###.#..', '..##...##..', '.##.....#..', '##.........', '##.........', '##....#####', '##......##.',
          '##......##.', '.##.....##.', '..##...##..', '....###....'],
    'I': ['######', '..##..', '..##..', '..##..', '..##..', '..##..', '..##..', '..##..', '..##..', '..##..', '######'],
    'M': ['###.....###', '.##.....##.', '.###...###.', '.###...###.', '.#.##.#.##.', '.#.##.#.##.', '.#.###..##.',
          '.#..##..##.', '.#..#...##.', '.#......##.', '###....####'],
    'R': ['########...', '..##...##..', '..##....##.', '..##....##.', '..##...##..', '..#####....', '..##.##....',
          '..##..##...', '..##...##..', '..##...##..', '######..###'],
    'S': ['..####.#.', '.#....##.', '##.....#.', '###......', '.####....', '...####..', '.....###.', '#......##',
          '##.....##', '###....#.', '#..####..'],
    'T': ['##########', '#...##...#', '....##....', '....##....', '....##....', '....##....', '....##....',
          '....##....', '....##....', '....##....', '..######..'],
    'Y': ['####...###', '.##.....#.', '.##.....#.', '..##...#..', '..##..#...', '...####...', '....##....',
          '....##....', '....##....', '....##....', '..######..'],
}

def text_px(s, track):
    """Ink pixels of s. Each letter sits as far left as it can with at least `track` empty columns per row
    after the previous letter (row-wise kerning, as the original 'GA' of NEW GAME)."""
    px = set()
    for c in s:
        g = GLYPHS[c]
        right = {y: max((x for x, yy in px if yy == y), default=-99) for y in range(11)}
        x0 = max(right[y] + 1 + track - min((i for i, v in enumerate(r) if v == '#'), default=99)
                 for y, r in enumerate(g)) if px else 0
        px |= {(x0 + i, y) for y, r in enumerate(g) for i, v in enumerate(r) if v == '#'}
    return px

def redraw(sprite, text, colours, track):
    ink, shadow = colours
    a = [list(int.from_bytes(sprite[2 * (y * W + x):2 * (y * W + x) + 2], 'big') for x in range(W)) for y in range(H)]
    old = {(x, y) for y in range(H) for x in range(W) if a[y][x] == ink and 2 <= y < H - 4 and 2 <= x < W - 4}
    assert 80 < len(old) < 400, len(old)   # the kanji are there (and nothing else matches)
    for y in range(H):   # erase: interpolate the row across ink + shadow pixels
        hole = [(x, y) in old or (x - 1, y - 1) in old for x in range(W)]
        x = 0
        while x < W:
            if not hole[x]: x += 1; continue
            s = x
            while x < W and hole[x]: x += 1
            l, r = a[y][s - 1], a[y][x]
            for i in range(s, x):
                t = (i - s + 1) / (x - s + 1)
                a[y][i] = 0x8000 | sum(round(((l >> k & 31) * (1 - t) + (r >> k & 31) * t)) << k for k in (0, 5, 10))
    px = text_px(text, track)
    w = max(x for x, _ in px) + 1; x0 = (W - 2 - w) // 2
    assert x0 >= 2, (text, w)
    for x, y in px:
        if (x + 1, y + 1) not in px: a[TOP + y + 1][x0 + x + 1] = shadow
    for x, y in px: a[TOP + y][x0 + x] = ink
    return b''.join(v.to_bytes(2, 'big') for row in a for v in row)

TRACK = {'SYSTEM': 3, 'CARTRIDGE': 1}

def build(name, data):
    d = bytearray(data)
    for text, (lit, dim) in OFFSETS[name].items():
        for off, col in ((lit, LIT), (dim, DIM)):
            d[off:off + W * H * 2] = redraw(d[off:off + W * H * 2], text, col, TRACK[text])
    return bytes(d)

if __name__ == '__main__':   # preview: load_buttons_patch.py out.png
    from PIL import Image
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    n = build('LOAD.BIN', open(os.path.join(root, 'extracted/LOAD.BIN'), 'rb').read())
    offs = [o for p in OFFSETS['LOAD.BIN'].values() for o in p]
    im = Image.new('RGB', (W, 26 * len(offs)))
    for k, o in enumerate(offs):
        for i in range(W * H):
            v = int.from_bytes(n[o + 2 * i:o + 2 * i + 2], 'big')
            im.putpixel((i % W, 26 * k + i // W), ((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3))
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(sys.argv[1])
