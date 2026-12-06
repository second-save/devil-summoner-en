#!/usr/bin/env python3
"""TV news photo of Kyoji (café scene): caption 葛葉 キョウジ -> KYOJI KUZUNOHA (Western order).

N30.EVC in EVN0600.ECD, a raw RGB555 128x100 image (file 0x29100). The caption sits on the flat blue panel
(0xACA1), rows 74-79, x 36-97; it is cleared and redrawn in a 5x7 caps font in the caption's pale blue-white."""
import struct
FILE, OFF, W = 'EVN0600.ECD', 0x29100, 128
BG, INK = 0xACA1, 0xDEF5
CLEAR = (24, 73, 106, 81)   # x0, y0, x1, y1 inclusive
TEXT, TOP = 'KYOJI KUZUNOHA', 74
FONT = {
    'K': ['#...#', '#..#.', '#.#..', '##...', '#.#..', '#..#.', '#...#'],
    'Y': ['#...#', '#...#', '.#.#.', '..#..', '..#..', '..#..', '..#..'],
    'O': ['.###.', '#...#', '#...#', '#...#', '#...#', '#...#', '.###.'],
    'J': ['..###', '...#.', '...#.', '...#.', '...#.', '#..#.', '.##..'],
    'I': ['###', '.#.', '.#.', '.#.', '.#.', '.#.', '###'],
    'U': ['#...#', '#...#', '#...#', '#...#', '#...#', '#...#', '.###.'],
    'Z': ['#####', '....#', '...#.', '..#..', '.#...', '#....', '#####'],
    'N': ['#...#', '##..#', '#.#.#', '#..##', '#...#', '#...#', '#...#'],
    'H': ['#...#', '#...#', '#...#', '#####', '#...#', '#...#', '#...#'],
    'A': ['.###.', '#...#', '#...#', '#####', '#...#', '#...#', '#...#'],
    ' ': ['..'] * 7,
}

def build(data):
    d = bytearray(data); px = lambda x, y: OFF + 2 * (y * W + x)
    x0, y0, x1, y1 = CLEAR
    for y in (y0, y1): assert d[px(x0, y):px(x1 + 1, y)] == struct.pack('>H', BG) * (x1 + 1 - x0), y   # panel rows
    assert d[px(36, 75):px(98, 75)].count(struct.pack('>H', BG)) < 50                                 # caption there
    for y in range(y0, y1 + 1): d[px(x0, y):px(x1 + 1, y)] = struct.pack('>H', BG) * (x1 + 1 - x0)
    w = sum(len(FONT[c][0]) + 1 for c in TEXT) - 1; x = (W - w) // 2
    assert x > x0 and x + w <= x1, w
    for c in TEXT:
        for y, row in enumerate(FONT[c]):
            for i, v in enumerate(row):
                if v == '#': d[px(x + i, TOP + y):px(x + i, TOP + y) + 2] = struct.pack('>H', INK)
        x += len(FONT[c][0]) + 1
    return bytes(d)

if __name__ == '__main__':   # preview: kyoji_caption_patch.py out.png
    import os, sys
    from PIL import Image
    n = build(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'extracted', FILE), 'rb').read())
    im = Image.new('RGB', (W, 100))
    for i in range(W * 100):
        v = struct.unpack_from('>H', n, OFF + 2 * i)[0]
        im.putpixel((i % W, i // W), ((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3))
    im.resize((W * 5, 500), Image.NEAREST).save(sys.argv[1])
