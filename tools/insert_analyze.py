#!/usr/bin/env python3
"""Write the analyze-screen tables: demon races (translations/races.json) and resistance lines
(translations/resist.json) into every program copy. Files are patched in place in out_dir.
Races: 3-word slots = 6 packed ASCII characters. NORMCOM/DA_3D/EVENT-analyze draw a slot by count
(stride 6); COMBAT ([8012] in demon talk) and EVENT (dialogue) read to 8000 (stride 8, 4th word 8000).
Resistances: 0x22-byte records (16 words + 8000), drawn as two lines of 8 words by count, so each
line holds 16 characters. Code reaches them as base + index*34 with index >= 32 (EVENT 0x06055DE4).
usage: insert_analyze.py out_dir"""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from dstext import encode_text, decode_words
RACES = [('NORMCOM.BIN', 0x0603F974, 6), ('DA_3D.BIN', 0x06064386, 6), ('EVENT.BIN', 0x06074828, 6),
         ('COMBAT.BIN', 0x060743C0, 8), ('EVENT.BIN', 0x06062640, 8)]
RESIST = [('NORMCOM.BIN', 0x0603FA76), ('DA_3D.BIN', 0x06064488), ('EVENT.BIN', 0x0607492A)]
N_RACES, N_RESIST = 43, 66   # records 66-95 are リザーブ placeholders, left as they are

def fit(en, words):
    w = encode_text(en)
    if len(w) > words: raise ValueError(f'{en!r}: more than {words * 2} characters')
    return w + [0x8000] * (words - len(w))

def races(d, base, stride, tr):
    o = base - 0x06020000
    for k in range(N_RACES):
        # NORMCOM/DA_3D run 大天使|霊鳥 together, so the slot is the unit, not the 8000
        jp = decode_words([x for x in struct.unpack_from('>3H', d, o + k * stride) if x != 0x8000]).strip()
        struct.pack_into('>3H', d, o + k * stride, *fit(tr[jp], 3))
        if stride == 8: struct.pack_into('>H', d, o + k * stride + 6, 0x8000)

def resist(d, base, tr):
    o = base - 0x06020000
    for k in range(N_RESIST):
        p = o + 34 * k
        jp = ' '.join(decode_words(struct.unpack_from('>16H', d, p)).replace('[END]', ' ').split())
        l1, l2 = tr[jp].split('|')
        struct.pack_into('>17H', d, p, *fit(l1, 8), *fit(l2, 8), 0x8000)

def main():
    out = sys.argv[1]
    load = lambda n: json.load(open(os.path.join(HERE, '..', 'translations', n), encoding='utf-8'))
    rt, st = load('races.json'), load('resist.json')
    files = {}
    get = lambda f: files.setdefault(f, bytearray(open(os.path.join(out, f), 'rb').read()))
    for f, base, stride in RACES: races(get(f), base, stride, rt)
    for f, base in RESIST: resist(get(f), base, st)
    for f, d in files.items(): open(os.path.join(out, f), 'wb').write(d)
    print(f'analyze: {N_RACES} races x {len(RACES)} tables, {N_RESIST} resistances x {len(RESIST)} tables')

if __name__ == '__main__':
    assert fit('Herald', 3) == [0x4865, 0x7261, 0x6C64] and fit('Holy', 3)[2] == 0x8000 and fit('', 8) == [0x8000] * 8
    main()
