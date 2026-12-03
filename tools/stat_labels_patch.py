#!/usr/bin/env python3
"""Status / level-up screen stat graphics in English (raw RGB555 VDP1 sprites, copied in 4 files).

Block at the offsets below: 6 icons 16x16 (力 知 魔 耐 速 運) then 10 labels 48x12 (剣攻撃力 剣命中力 銃攻撃力
銃命中力 防御力 回避力 魔法威力 魔法防御 攻撃力 命中力). Redrawn with the game's 8x8 HUD font (FONT8.FON, the
one of "LV HP MP EXP NEXT" on the same screen), white with the black 0x8000 shadow, proportional.
Icons keep their diagonal blue gradient and the white-to-cream text gradient of the original glyphs."""
import os, struct, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OFFSETS = {'NORMCOM.BIN': 0x2076C, 'EVENT.BIN': 0x48FCC, 'LEVEL_UP.BIN': 0xC750, 'DA_3D.BIN': 0x12000}
ICONS = ['ST', 'IN', 'MA', 'VI', 'AG', 'LU']
LABELS = ['SWD ATK', 'SWD HIT', 'GUN ATK', 'GUN HIT', 'DEFENSE', 'EVASION', 'MAG ATK', 'MAG DEF', 'ATTACK', 'HIT RATE']
ICON, LABEL, W, H = 0x200, 0x480, 48, 12
SHADOW, WHITE = 0x8000, 0xFFFF

def glyphs():
    f = open(os.path.join(ROOT, 'extracted/FONT8.FON'), 'rb').read()
    def g(c):
        t = 0x0B + ord(c) - 65 if c.isalpha() else 0x01 + ord(c) - 48
        rows = f[t * 8:t * 8 + 8]
        return [[x for x in range(8) if r >> (7 - x) & 1] for r in rows]
    return g

def text_px(s):
    """(x, y) ink pixels of s, proportional: advance = ink width + 1 (shadow column), space 3."""
    g = glyphs(); px = []; x0 = 0
    for c in s:
        if c == ' ': x0 += 3; continue
        rows = g(c); l = min(min(r) for r in rows if r); w = max(max(r) for r in rows if r) + 1 - l
        px += [(x0 + x - l, y) for y, r in enumerate(rows) for x in r]; x0 += w + 1
    return px, x0 - 1

def draw(px, w, h, dx, dy, bg, fg):
    """bg(x, y) -> background word; fg(y) -> text word; shadow one pixel right and down."""
    img = [[bg(x, y) for x in range(w)] for y in range(h)]
    ink = {(x + dx, y + dy) for x, y in px}
    for x, y in ink:
        if (x + 1, y + 1) not in ink and x + 1 < w and y + 1 < h: img[y + 1][x + 1] = SHADOW
    for x, y in ink: img[y][x] = fg(y)
    return struct.pack(f'>{w * h}H', *[v for r in img for v in r])

def icon(orig, s):
    o = list(struct.unpack('>256H', orig))
    glyph = lambda v: v == SHADOW or (v & 0xFFC0) == 0xFFC0          # original text and its shadow
    grad = {}                                                          # inner pixels: colour by x - y
    for y in range(1, 15):
        for x in range(1, 15):
            if not glyph(o[y * 16 + x]): grad.setdefault(x - y, o[y * 16 + x])
    ks = sorted(grad)
    def bg(x, y):
        if x in (0, 15) or y in (0, 15): return o[y * 16 + x]
        k = min(max(x - y, ks[0]), ks[-1])
        while k not in grad: k += 1
        return grad[k]
    px, w = text_px(s)
    return draw(px, 16, 16, (16 - w) // 2, 4, bg, lambda y: 0xFFFF - 2 * max(0, y - 2))   # ffff..ffeb like the original rows

def label(s):
    px, w = text_px(s); assert w <= W, (s, w)   # w = last ink column + 1: only a final shadow column may clip
    return draw(px, W, H, 0, 2, lambda x, y: 0, lambda y: WHITE)

def build(name, data):
    d = bytearray(data); o = OFFSETS[name]
    for k, s in enumerate(ICONS):
        a = o + k * ICON; d[a:a + ICON] = icon(bytes(d[a:a + ICON]), s)
    for k, s in enumerate(LABELS):
        a = o + 6 * ICON + k * LABEL; d[a:a + LABEL] = label(s)
    return bytes(d)

def check(files):
    """All copies hold the same original block (else the offsets are wrong)."""
    n = 6 * ICON + 10 * LABEL
    blocks = {files[f][o:o + n] for f, o in OFFSETS.items()}
    assert len(blocks) == 1, 'stat graphics differ between files'

if __name__ == '__main__':   # preview: stat_labels_patch.py out.png
    from PIL import Image
    ex = {f: open(os.path.join(ROOT, 'extracted', f), 'rb').read() for f in OFFSETS}; check(ex)
    d = build('NORMCOM.BIN', ex['NORMCOM.BIN']); o = OFFSETS['NORMCOM.BIN']
    im = Image.new('RGB', (W + 4 + 16, 16 * 10), (60, 60, 60)); p = im.load()
    def put(a, w, h, X, Y):
        for i in range(w * h):
            c = struct.unpack_from('>H', d, a + 2 * i)[0]
            if c: p[X + i % w, Y + i // w] = ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8)
    for k in range(6): put(o + k * ICON, 16, 16, W + 4, k * 16)
    for k in range(10): put(o + 6 * ICON + k * LABEL, W, H, 0, k * 16)
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(sys.argv[1])
