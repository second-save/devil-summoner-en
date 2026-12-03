#!/usr/bin/env python3
"""EQUIP screen (field menu) in English: the stat-label column and the おすすめ / はずす commands.

The stat labels are built at runtime (white text + black shadow, 4bpp sprites) from an 18-glyph 1bpp table,
16x16 cells of which 12x12 are used, drawn 12 px apart: 力 知 魔 耐 速 運 (the 6 stat icons, glyphs 0-5) and
剣 攻 撃 命 中 銃 防 御 回 避 法 威 (6-17). 8 labels of 4 glyph words + a length word each + an X offset word each
(剣攻撃 / 命中 / 銃攻撃 / 命中 / 防御 / 回避 / 魔法威力 / 防御). Same data in NORMCOM and EVENT.
English: glyphs redrawn as 2-letter cells of a 5x7 capital font (HIT: narrow H and I), labels re-spelled from them:
  ST IN MA VI AG LU | SWD ATK / SWD HIT / GUN ATK / GUN HIT / DEF / EVA / MAG ATK / MAG DEF (status-screen names).
おすすめ / はずす (FONT8 byte strings, 4 characters each) -> Auto / Off."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from font_build import name_tile
COPIES = {'NORMCOM.BIN': (0x54F78, 0x1A004, 0x1AE20), 'EVENT.BIN': (0x55628, 0x388DC, 0x3970C)}
NLAB = 8
FONT5 = {   # 5x7 capitals, '#' = ink
    'A': ['.###.', '#...#', '#...#', '#####', '#...#', '#...#', '#...#'],
    'D': ['####.', '#...#', '#...#', '#...#', '#...#', '#...#', '####.'],
    'E': ['#####', '#....', '#....', '####.', '#....', '#....', '#####'],
    'F': ['#####', '#....', '#....', '####.', '#....', '#....', '#....'],
    'G': ['.###.', '#...#', '#....', '#.###', '#...#', '#...#', '.###.'],
    'H': ['#...#', '#...#', '#...#', '#####', '#...#', '#...#', '#...#'],
    'I': ['###', '.#.', '.#.', '.#.', '.#.', '.#.', '###'],
    'K': ['#...#', '#..#.', '#.#..', '##...', '#.#..', '#..#.', '#...#'],
    'L': ['#....', '#....', '#....', '#....', '#....', '#....', '#####'],
    'M': ['#...#', '##.##', '#.#.#', '#.#.#', '#...#', '#...#', '#...#'],
    'N': ['#...#', '##..#', '#.#.#', '#..##', '#...#', '#...#', '#...#'],
    'S': ['.###.', '#...#', '#....', '.###.', '....#', '#...#', '.###.'],
    'T': ['#####', '..#..', '..#..', '..#..', '..#..', '..#..', '..#..'],
    'U': ['#...#', '#...#', '#...#', '#...#', '#...#', '#...#', '.###.'],
    'V': ['#...#', '#...#', '#...#', '#...#', '#...#', '.#.#.', '..#..'],
    'W': ['#...#', '#...#', '#...#', '#.#.#', '#.#.#', '##.##', '#...#'],
    'h': ['#..#', '#..#', '#..#', '####', '#..#', '#..#', '#..#'],   # narrow H and I: "HIT" in one cell
    'i': ['#', '#', '#', '#', '#', '#', '#'],
}
TOP = 3   # first ink row: centres the 7-row letters in the 12-row kanji box
CELLS = ['ST', 'IN', 'MA', 'VI', 'AG', 'LU',                      # icons (glyphs 0-5, keep their order)
         'SW', 'D', 'GU', 'N', 'AT', 'K', 'G', 'hiT', 'DE', 'F', 'EV', 'A']  # 6-17; 'MA' (2) + 'G' = MAG
G = {s: i for i, s in enumerate(CELLS)}
LABELS = [('SW', 'D', 'AT', 'K'), ('SW', 'D', 'hiT'), ('GU', 'N', 'AT', 'K'), ('GU', 'N', 'hiT'),
          ('DE', 'F'), ('EV', 'A'), ('MA', 'G', 'AT', 'K'), ('MA', 'G', 'DE', 'F')]
WORDS = {0x1AE20 - 0x1AE20: ('おすすめ', 'Auto', 5), 5: ('はずす', 'Off', 4)}   # offset from the string block

def cell(text):
    """16 rows of 16-bit 1bpp words; letters 5 px + 1 px gap from x = 0 (12 px used)."""
    rows = [0] * 16; x = 0
    for ch in text:
        g = FONT5[ch]
        for y, r in enumerate(g):
            for i, c in enumerate(r):
                if c == '#': rows[TOP + y] |= 1 << (15 - x - i)
        x += len(g[0]) + 1
    assert x - 1 <= 12, text
    return struct.pack('>16H', *rows)

def build(name, data):
    d = bytearray(data); glyphs, table, strings = COPIES[name]
    assert d[glyphs + 6 * 32:glyphs + 6 * 32 + 2] != b'\0\0'           # 剣 is there
    for i, s in enumerate(CELLS): d[glyphs + 32 * i:glyphs + 32 * i + 32] = cell(s)
    old = struct.unpack_from(f'>{NLAB * 6}H', d, table)
    assert old[:4] == (6, 7, 8, 0) and old[NLAB * 4:NLAB * 5] == (3, 2, 3, 2, 2, 2, 4, 2), old
    words = [G[c] for lab in LABELS for c in (lab + ('D',) * (4 - len(lab)))]   # unused words: any glyph
    struct.pack_into(f'>{NLAB * 6}H', d, table, *words, *[len(l) for l in LABELS], *[0] * NLAB)
    for off, (jp, en, size) in WORDS.items():
        a = strings + off
        assert d[a + size - 1] == 0 and d[a:a + size - 1].find(0) == -1, (name, jp, d[a:a + size].hex())
        d[a:a + size] = bytes(name_tile(c) for c in en) + bytes(size - len(en))
    return bytes(d)

if __name__ == '__main__':   # preview: equip_labels_patch.py out.png
    from PIL import Image
    root = os.path.join(HERE, '..'); n = build('NORMCOM.BIN', open(os.path.join(root, 'extracted/NORMCOM.BIN'), 'rb').read())
    im = Image.new('L', (60, 8 * 14)); p = im.load(); g0 = COPIES['NORMCOM.BIN'][0]
    for k, lab in enumerate(LABELS):
        for j, c in enumerate(lab):
            rows = struct.unpack_from('>16H', n, g0 + 32 * G[c])
            for y in range(12):
                for x in range(12):
                    if rows[y] >> (15 - x) & 1: p[12 * j + x, 14 * k + y] = 255
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(sys.argv[1])
