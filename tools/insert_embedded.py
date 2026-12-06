#!/usr/bin/env python3
"""Write translated program strings (csv/embedded.csv rows) in place, 8000-terminated.
Room = the words from the string start up to the next non-zero word (strings sit in zero-padded slots),
minus one for the terminator. Text is packed ASCII and wrapped for the demon-talk grid (20 words a line)
when the file is COMBAT.BIN, since its strings go through that renderer.
Translations: translations/battle_quips.json, hosi.json, embedded_misc.json (Japanese -> English).
EXTRA: strings csv/embedded.csv misses or merges: the EVENT fusion prompts are 4 slots of 20 words
(sprite string, 0x060517C4 with width 0x14) and a full slot has no 8000, so room is capped at 19.
usage: insert_embedded.py extracted_dir out_dir"""
import csv, json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); sys.path.insert(0, HERE)
from dstext import encode_text
from vwf_wrap import wrap
SOURCES = ['battle_quips.json', 'hosi.json', 'embedded_misc.json']
EXTRA = [dict(id=f'event-fusion-{i}', file='EVENT.BIN', offset=str(0x5458e + 0x28 * i), japanese=j, cap=19)
         for i, j in enumerate(['合体させてよいか？', '残念だが、おまえのレベルでは合体できない', '同じ仲魔がいるようだな'])]   # slot 3 is in the csv
TILES = {'HOSI.BIN'}   # renderer draws full-width font tiles, not packed ASCII

def room(d, off):
    k = off
    while d[k:k + 2] != b'\x80\0': k += 2                    # the Japanese string (0000 = space)
    k += 2
    while k < len(d) and d[k:k + 2] == b'\0\0': k += 2       # zero padding
    return (k - off) // 2 - 1

def main():
    exdir, out = sys.argv[1:3]
    tr = {}
    for s in SOURCES: tr.update(json.load(open(os.path.join(ROOT, 'translations', s), encoding='utf-8')))
    files, n, ok = {}, 0, True
    for r in [*csv.DictReader(open(os.path.join(ROOT, 'csv/embedded.csv'), encoding='utf-8-sig')), *EXTRA]:
        en = tr.get(r['japanese'].strip())
        if en is None: continue
        f = r['file']
        if f not in files:
            p = os.path.join(out, f)
            files[f] = bytearray(open(p if os.path.exists(p) else os.path.join(exdir, f), 'rb').read())
        d, off = files[f], int(r['offset'])
        if f == 'COMBAT.BIN':
            en, warns = wrap(en, max_words=20)
            if warns: print(f'{r["id"]}: {warns}'); ok = False
        w = encode_text(en, vwf=f not in TILES) + [0x8000]
        assert d[off:off + 2] == struct.pack('>H', encode_text(r['japanese'], vwf=False)[0]), r['id']   # still the original
        if len(w) - 1 > min(room(d, off), r.get('cap', 1 << 30)): print(f'{r["id"]}: {len(w) - 1} words > room {room(d, off)}: {en!r}'); ok = False; continue
        d[off:off + 2 * len(w)] = struct.pack(f'>{len(w)}H', *w)
        n += 1
    for f, d in files.items(): open(os.path.join(out, f), 'wb').write(d)
    print(f'embedded: {n} strings written into {", ".join(sorted(files))}')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    t = bytearray(b'\x01\x00\0\0\x80\x00\0\0\0\0\x02\x00')
    assert room(t, 0) == 4
    main()
