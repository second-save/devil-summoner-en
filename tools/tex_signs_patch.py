#!/usr/bin/env python3
"""Japanese signs in the 3D-mode textures, redrawn in English (extracted/TEX3D/*_CHR.BIN).

A *_CHR.BIN starts with 8-byte entries (u16 id, u16 1, u32 load address from 0x00250000) pointing at raw RGB555
textures; widths are not stored (found by eye, see the table). A sign may span two textures side by side (door
leaves, the two halves of 閉館中): they are joined, edited, and split back. Every copy of an original texture in
TEX3D is patched (北山大学 is in HOUT and DOUT, 研究室 in HDAI and IDAI).

Edit: `region` is cleared (mode: flat plate colour sampled at a pixel, row or column interpolation between its
flanks, or by default diffusion over the strokes only), then the English is drawn centred in it with pixel_fonts,
ink colour and optional shadow at (+1, +1).
Names follow the script: Kinno-ya (金王屋), Maruse (丸瀬不動産), Haguruma-do (歯車堂本舗), House of Fortunes."""
import glob, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from pixel_fonts import F35, F55, F57, layout
TEX = os.path.join(HERE, '..', 'extracted', 'TEX3D')

def c(r, g, b): return 0x8000 | b << 10 | g << 5 | r

SIGNS = [   # bank, entries, texture width, region (x0, y0, x1, y1 incl.), English lines, clear mode, options
    dict(bank='ARCA', ents=[37], w=80, region=(0, 0, 79, 15), lines=['KUZUNOHA', 'DETECTIVES'], font=F35,
         ink=c(31, 31, 31), shadow=c(1, 1, 1), lgap=2),
    dict(bank='ARCA', ents=[39], w=80, region=(3, 2, 76, 13), mode='rows', lines=['HOUSE OF FORTUNES'], font=F35,
         ink=c(31, 31, 31)),
    dict(bank='ARCA', ents=[51], w=80, region=(10, 1, 66, 13), lines=['KINNO-YA'], font=F57,
         ink=c(28, 26, 17), shadow=c(2, 1, 0)),
    dict(bank='ARCA', ents=[48], w=40, region=(0, 6, 39, 17), mode='cols', lines=['REALTY'], font=F57,
         ink=c(31, 0, 0)),
    dict(bank='ARCA', ents=[49], w=24, region=(10, 6, 20, 66), mode=(12, 5), lines=['MARUSE'], font=F57,
         ink=c(1, 1, 1), vertical=True),
    dict(bank='ARCA', ents=[52], w=24, region=(2, 1, 21, 38), lines=['CURIO'], font=F55, ink=c(31, 31, 31),
         shadow=c(1, 0, 0), vertical=True),
    dict(bank='ARCA', ents=[54], w=24, region=(10, 6, 19, 66), mode='rows', lines=['HAGURUMA'], font=F55,
         ink=c(1, 1, 1), vertical=True),
    dict(bank='ARCA', ents=[55], w=32, region=(1, 3, 30, 28), lines=['DRUGS'], font=F57, ink=c(31, 31, 0),
         shadow=c(16, 0, 0)),
    dict(bank='ARCA', ents=[40], w=32, region=(2, 2, 29, 29), lines=['FORTUNE', 'TELLER'], font=F35,
         ink=c(31, 0, 0), lgap=3),
    dict(bank='ARCA', ents=[42], w=80, region=(37, 3, 77, 13), mode='cols', lines=['GOUMA-DEN'], font=F35,
         ink=c(31, 31, 23)),          # keeps the original HOTEL
    dict(bank='ARCA', ents=[60], w=80, region=(1, 2, 78, 13), mode='cols', lines=['BIO-ENERGY', 'ASSOCIATION'], font=F35,
         ink=c(31, 31, 31), shadow=c(0, 0, 0)),
    dict(bank='HOUT', ents=[22], w=48, region=(6, 21, 16, 68), mode=(6, 21), lines=['KITAYAMA'], font=F55,
         ink=0x9E7D, vertical=True),
    dict(bank='HHAK', ents=[32, 33], w=48, region=(0, 17, 95, 47), mode='cols', lines=['CLOSED'], font=F57,
         ink=c(1, 1, 1), scale=2),
    dict(bank='HAKU', ents=[76], w=32, region=(15, 2, 28, 63), mode=(16, 2), lines=['NO', 'ENTRY'], font=F57,
         ink=c(31, 31, 31), vertical=True),
    dict(bank='HDAI', ents=[37, 38], w=40, region=(16, 8, 64, 21), mode='cols', lines=['LAB'], font=F57,
         ink=c(26, 26, 26), shadow=c(3, 3, 3), scale=2),
    dict(bank='ITV', ents=[45, 46], w=48, region=(29, 9, 67, 20), mode=(30, 9), lines=['POWER'], font=F57,
         ink=c(20, 21, 21), shadow=c(1, 1, 1)),
    dict(bank='IDEN', ents=[43, 44], w=48, region=(11, 24, 85, 37), mode='cols', lines=['KEEP OUT'], font=F57,
         ink=c(31, 30, 6), shadow=c(6, 5, 0)),
    dict(bank='IMAN', ents=[22], w=16, region=(3, 12, 12, 46), lines=['FIRE'], font=F57, ink=c(31, 26, 26),
         vertical=True),
    dict(bank='SHI', ents=[61], w=56, region=(12, 10, 46, 20), mode='cols', flank=(9, 9), lines=['MAYOR'],
         font=F57, ink=c(29, 21, 8), shadow=c(4, 2, 1)),
    dict(bank='SHI', ents=[63], w=48, region=(9, 15, 47, 26), mode='cols', flank=(14, 27), lines=['COUNCIL'],
         font=F57, ink=c(5, 2, 1)),
]
# near-identical copies (a few pixels differ, so they do not match by bytes): same edit
SIGNS += [dict(s, bank=b, ents=e) for s in SIGNS for b, e, src in (('DOUT', [68], 'HOUT'), ('IDAI', [39, 40], 'HDAI'))
          if s['bank'] == src]

def entries(d):
    e, i = [], 0
    while True:
        _, one, a = struct.unpack_from('>HHI', d, i)
        if one != 1 or a >> 20 != 2: return e
        e.append(a - 0x250000); i += 8

def originals(s):
    """Original bytes of each texture of a sign, from its bank."""
    d = open(os.path.join(TEX, s['bank'] + '_CHR.BIN'), 'rb').read(); e = entries(d) + [len(d)]
    return [d[e[k]:e[k + 1]] for k in s['ents']]

def edit(s, texs):
    w = s['w']; h = len(texs[0]) // 2 // w; W = w * len(texs)
    a = [[0] * W for _ in range(h)]
    for t, b in enumerate(texs):
        for i in range(w * h): a[i // w][t * w + i % w] = struct.unpack_from('>H', b, 2 * i)[0]
    lum = lambda v: (v & 31) + (v >> 5 & 31) + (v >> 10 & 31)
    x0, y0, x1, y1 = s['region']; thr = s.get('thr', 12)
    mode = s.get('mode', 'diffuse')
    mix = lambda p, q, t: 0x8000 | sum(round((p >> k & 31) * (1 - t) + (q >> k & 31) * t) << k for k in (0, 5, 10))
    if isinstance(mode, tuple):   # flat fill with the plate colour at that pixel
        v = a[mode[1]][mode[0]]
        for y in range(y0, y1 + 1): a[y][x0:x1 + 1] = [v] * (x1 + 1 - x0)
    elif mode == 'rows':          # each row: linear from the pixel left of the region to the one right of it
        for y in range(y0, y1 + 1):
            l, r = a[y][x0 - 1], a[y][x1 + 1]
            for x in range(x0, x1 + 1): a[y][x] = mix(l, r, (x - x0 + 1) / (x1 - x0 + 2))
    elif mode == 'cols':          # each column: linear between two flank rows (default: just above / below)
        fa, fb = s.get('flank', (y0 - 1, y1 + 1))
        for x in range(x0, x1 + 1):
            t_, b_ = a[fa][x], a[fb][x]
            for y in range(y0, y1 + 1): a[y][x] = mix(t_, b_, (y - y0 + 1) / (y1 - y0 + 2))
    else:                         # strokes (far from the 7x7 median, grown 1 px) filled by diffusion
        mask = set()
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                win = sorted(lum(a[j][i]) for j in range(max(0, y - 3), min(h, y + 4)) for i in range(max(0, x - 3), min(W, x + 4)))
                if abs(lum(a[y][x]) - win[len(win) // 2]) > thr: mask.add((x, y))
        todo = {(x + i, y + j) for x, y in mask for i in (-1, 0, 1) for j in (-1, 0, 1)
                if x0 <= x + i <= x1 and y0 <= y + j <= y1}
        assert todo, s['lines']
        while todo:   # each pass fills the masked pixels next to known ones with their average
            done = {}
            for x, y in todo:
                nb = [a[y + j][x + i] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))
                      if 0 <= x + i < W and 0 <= y + j < h and (x + i, y + j) not in todo]
                if nb: done[x, y] = 0x8000 | sum(round(sum(v >> k & 31 for v in nb) / len(nb)) << k for k in (0, 5, 10))
            assert done, 'stuck'
            for (x, y), v in done.items(): a[y][x] = v
            todo -= set(done)
    blocks = [layout(t, s['font'], s.get('vertical', False), scale=s.get('scale', 1)) for t in s['lines']]
    lgap = s.get('lgap', 3 if s.get('vertical') else 1)
    if s.get('vertical'):   # lines side by side, each stacked
        tw = sum(b[1] for b in blocks) + lgap * (len(blocks) - 1); th = max(b[2] for b in blocks)
    else:
        tw = max(b[1] for b in blocks); th = sum(b[2] for b in blocks) + lgap * (len(blocks) - 1)
    assert tw <= x1 - x0 + 1 and th <= y1 - y0 + 1, (s['lines'], tw, th)
    ox, oy = x0 + (x1 - x0 + 1 - tw) // 2, y0 + (y1 - y0 + 1 - th) // 2
    ink = set()
    for px, bw, bh in blocks:
        if s.get('vertical'): ink |= {(ox + x, oy + (th - bh) // 2 + y) for x, y in px}; ox += bw + lgap
        else: ink |= {(x0 + (x1 - x0 + 1 - bw) // 2 + x, oy + y) for x, y in px}; oy += bh + lgap
    if 'shadow' in s:
        for x, y in ink:
            if (x + 1, y + 1) not in ink and x + 1 < W and y + 1 < h: a[y + 1][x + 1] = s['shadow']
    for x, y in ink: a[y][x] = s['ink']
    return [b''.join(struct.pack('>H', a[i // w][t * w + i % w]) for i in range(w * h)) for t in range(len(texs))]

def _patches():
    out = []
    for s in SIGNS:
        old = originals(s); out += list(zip(old, edit(s, old)))
    return out

PATCHES = _patches()
FILES = sorted(os.path.basename(f) for f in glob.glob(os.path.join(TEX, '*_CHR.BIN'))
               if any(o in open(f, 'rb').read() for o, _ in PATCHES))

def build(data):
    d = bytes(data)
    for old, new in PATCHES: d = d.replace(old, new)
    return d

if __name__ == '__main__':   # preview: tex_signs_patch.py out.png (before | after, per sign)
    from PIL import Image
    def img(texs, w):
        h = len(texs[0]) // 2 // w; im = Image.new('RGB', (w * len(texs), h))
        for t, b in enumerate(texs):
            for i in range(w * h):
                v = struct.unpack_from('>H', b, 2 * i)[0]
                im.putpixel((t * w + i % w, i // w), ((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3))
        return im
    pairs = []
    for s in SIGNS:
        old = originals(s); pairs.append((img(old, s['w']), img(edit(s, old), s['w'])))
    W = 1400; x = y = rh = 0; pos = []
    for a, b in pairs:
        a, b = (im.resize((im.width * 4, im.height * 4), Image.NEAREST) for im in (a, b))
        if x + a.width * 2 + 30 > W: x = 0; y += rh + 10; rh = 0
        pos.append((a, b, x, y)); x += a.width * 2 + 30; rh = max(rh, a.height)
    out = Image.new('RGB', (W, y + rh + 10), (60, 0, 60))
    for a, b, x, y in pos: out.paste(a, (x, y)); out.paste(b, (x + a.width + 4, y))
    out.save(sys.argv[1]); print('files:', FILES)
