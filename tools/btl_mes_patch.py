#!/usr/bin/env python3
"""BTL_MES.MD8 (battle log, FNT8X12): English for the entries that use FNT12X12 kanji.

Layout: 16-bit offsets (from 0x800) up to 0xFFFF, strings at 0x800 + offset, 0x80 = end. Codes: FONT16 tile + 1
for 0-9 A-Z a-z, 0x40 '-', 0x41 '_', 0x42/0x43 arrows, 0x44 '&', 0x45/0x46 brackets, 0x48+ = FNT12X12 kanji
(index c - 0x48), 0xA0 = end of line, 0xA1-0xA5 = inserted names/numbers. The font has no space glyph, so
words are joined with '_' as in the original developer English ("OFFENSE_MAGIC"). The rest of the file
(item, spell and skill names) is the original's own English and is kept.
The rebuilt file must not grow past the original's size (it is loaded into a fixed buffer)."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from font_build import name_tile
MAX_CHARS = 16                      # 8-px fixed glyphs in the ~132-px log window
A3, A4 = '\x01', '\x02'             # placeholders (bytes 0xA3 / 0xA4)
EN = {   # index: English ('-' and '_' as in the font; A3/A4 placeholders as in the Japanese)
    296: 'Attack', 297: 'Defense', 298: 'Accuracy', 299: 'Magic',
    319: '-Critical-', 320: '-Deadly-', 321: '-Repel-', 322: '-Phys_repel-', 323: '-Mag_repel-',
    325: '-Death_guard-', 326: 'Drain', 328: 'No_effect', 329: 'Already_active', 330: 'Dodged',
    331: 'Failed', 332: 'Out_of_range', 333: A4 + '_none', 334: A4 + '_short', 335: A4 + '_healed',
    336: A3 + '_healed', 337: 'Came_to', 338: 'Revived', 341: 'Barrier_up', 342: 'Reflector_up',
    343: 'Kaja_off', 344: 'Kunda_off', 346: '[A-Sikai]_gone', 347: '-No_ammo-', 355: 'COMP_UNIT_fixed',
    356: 'COMP_UNIT_up', 357: '-Not_held-'}
SPECIAL = {'-': 0x40, '_': 0x41, '&': 0x44, '[': 0x45, ']': 0x46, A3: 0xA3, A4: 0xA4}

def encode(s):
    assert len(s) <= MAX_CHARS, s
    return bytes(SPECIAL[c] if c in SPECIAL else name_tile(c) + 1 for c in s)

def entries(d):
    w = struct.unpack(f'>{len(d) // 2}H', d); n = w.index(0xFFFF)
    out = []
    for i in range(n):
        j = 0x800 + w[i]; k = d.index(0x80, j); out.append(d[j:k])
    return n, out

def build(data):
    n, es = entries(data)
    for i, en in EN.items():
        old = es[i]
        assert any(0x48 <= c < 0xA0 for c in old), (i, old.hex())       # a kanji entry
        es[i] = encode(en) + (b'\xa0' if old.endswith(b'\xa0') else b'')
    body = bytearray(); at = {}     # identical strings and suffixes of longer ones share their bytes
    for e in sorted(set(es), key=len, reverse=True):
        k = body.find(e + b'\x80')
        if k < 0: k = len(body); body += e + b'\x80'
        at[e] = k
    offs = [at[e] for e in es]
    hdr = struct.pack(f'>{n}H', *offs) + b'\xff\xff'
    assert len(hdr) <= 0x800
    out = hdr + bytes(0x800 - len(hdr)) + body
    assert len(out) <= len(data), (len(out), len(data))
    return out + bytes(len(data) - len(out))

if __name__ == '__main__':
    src, dst = sys.argv[1:3]; open(dst, 'wb').write(build(open(src, 'rb').read()))
