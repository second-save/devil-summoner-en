#!/usr/bin/env python3
"""Write English demon races (translations/races.json) into the four program copies of the race table.
Each slot holds 3 words = 6 packed ASCII characters. NORMCOM/DA_3D draw a slot by count (stride 6),
COMBAT ([8012] in demon talk) and EVENT (dialogue) read to 8000 (stride 8, 4th word always 8000).
Files are patched in place in out_dir (they must already be there).
usage: insert_races.py out_dir"""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from dstext import encode_text, decode_words
TABLES = {'NORMCOM.BIN': (0x0603F974, 6), 'DA_3D.BIN': (0x06064386, 6),
          'COMBAT.BIN': (0x060743C0, 8), 'EVENT.BIN': (0x06062640, 8)}
EXTRA = [('EVENT.BIN', 0x06074828, 6)]   # EVENT's field-analyze copy (drawn by count, like NORMCOM)
N = 43

def slot_words(en):
    w = encode_text(en)
    if len(w) > 3: raise ValueError(f'{en!r}: more than 6 characters')
    return w + [0x8000] * (3 - len(w))

def patch(d, base, stride, races):
    o = base - 0x06020000
    for k in range(N):
        words = [x for x in struct.unpack_from('>3H', d, o + k * stride) if x != 0x8000]
        jp = decode_words(words).strip()
        # NORMCOM/DA_3D run 大天使|霊鳥 together, so the slot is the unit, not the 8000
        en = races[jp]
        struct.pack_into('>3H', d, o + k * stride, *slot_words(en))
        if stride == 8: struct.pack_into('>H', d, o + k * stride + 6, 0x8000)

def main():
    out = sys.argv[1]
    races = json.load(open(os.path.join(HERE, '..', 'translations', 'races.json'), encoding='utf-8'))
    for f, base, stride in [(f, b, s) for f, (b, s) in TABLES.items()] + EXTRA:
        p = os.path.join(out, f); d = bytearray(open(p, 'rb').read())
        patch(d, base, stride, races)
        open(p, 'wb').write(d)
    print(f'races: {N} written into {len(TABLES) + len(EXTRA)} tables')

if __name__ == '__main__':
    assert slot_words('Herald') == [0x4865, 0x7261, 0x6C64] and slot_words('Holy')[2] == 0x8000
    main()
