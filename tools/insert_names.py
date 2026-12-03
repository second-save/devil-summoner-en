#!/usr/bin/env python3
"""Insert English names (8 bytes each, one byte per character) from database.csv.
  demon-name   DVLNAME.DAT  (8-byte records)        default-name  CHARNAME.DAT (8-byte records)
  item-name    ITEMNAME.DAT (+4 in 0x60 records)    spell-name    MAGNAME.DAT  (+4 in 0x60 records)
Allowed characters: A-Z a-z 0-9 space - . '   (see font_build.encode_name). Max 8 characters.
If out_dir already holds a file (e.g. descriptions written by insert_db.py) it is updated in place.
usage: insert_names.py database.csv extracted_dir out_dir [--placeholder]"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from font_build import encode_name
KINDS = {'demon-name': 'DVLNAME.DAT', 'default-name': 'CHARNAME.DAT', 'item-name': 'ITEMNAME.DAT', 'spell-name': 'MAGNAME.DAT'}
TAG = {'demon-name': 'Dev', 'default-name': 'Name', 'item-name': 'Item', 'spell-name': 'Spel'}
def main():
    src, exdir, outdir = sys.argv[1:4]; ph = '--placeholder' in sys.argv
    data = {}
    def get(f):
        if f not in data:
            p = os.path.join(outdir, f)
            data[f] = bytearray(open(p if os.path.exists(p) else os.path.join(exdir, f), 'rb').read())
        return data[f]
    n = 0; ok = True
    for r in csv.DictReader(open(src, encoding='utf-8-sig')):
        k = r['kind']
        if k not in KINDS: continue
        en = r['english'] or (f"{TAG[k]}{r['index']}" if ph and r['japanese'].strip() else '')
        if not en: continue
        try: b = encode_name(en)
        except (ValueError, KeyError) as e: print(f'{r["id"]}: {e}'); ok = False; continue
        off = int(r['offset']); get(KINDS[k])[off:off + 8] = b; n += 1
    n += combat_items(src, get)
    for f, d in data.items(): open(os.path.join(outdir, f), 'wb').write(d)
    print(f'names inserted: {n}')
    sys.exit(0 if ok else 1)
# COMBAT.BIN keeps its own kana copy of the item names (battle results screen): 268 slots of 20 bytes at
# 0x06072AC0, same byte codes as ITEMNAME but an older item order, so translated by kana, not by index.
COMBAT_ITEMS, COMBAT_N, COMBAT_SLOT = 0x52AC0, 268, 20
COMBAT_ONLY = {   # names that are spelled differently in ITEMNAME or only exist in this old list
    'くびかりマンダラ': 'Mandau', 'アストラ902': 'M902', 'GXバスター': 'GXBuster', 'びゃくえんよろい': 'Byakuen',
    'バッドウィングス': 'BatWings', 'エンゼルウィング': 'AngelWng', 'ズンドコドラム': 'Zundoko', 'パッパラッパ': 'Papparap',
    'じゅんびちゅう': 'Reserve', 'まなみみこにかん': 'Manami', 'しらはどりかつら': 'Wig', 'しょうききょう': 'Shokikyo',
    'しかいふ': 'Shikaifu', 'ミテイデヤンス': 'TBD', 'ミテイナノダー': 'TBD', '005ポポ': '005Popo'}

def combat_items(src, get):
    f12 = {}
    for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../table/font12.tbl'), encoding='utf-8'):
        k, _, v = l.rstrip('\n').partition('=')
        if v: f12[int(k, 16)] = v
    tr = dict(COMBAT_ONLY)
    for r in csv.DictReader(open(src, encoding='utf-8-sig')):
        if r['kind'] == 'item-name' and r['english']: tr.setdefault(r['japanese'], r['english'])
    d = get('COMBAT.BIN'); n = 0
    for i in range(COMBAT_N):
        o = COMBAT_ITEMS + i * COMBAT_SLOT
        jp = ''.join(f12[b] for b in d[o:o + COMBAT_SLOT] if b)
        if jp not in tr: raise SystemExit(f'COMBAT item {i}: no translation for {jp}')
        d[o:o + COMBAT_SLOT] = encode_name(tr[jp], COMBAT_SLOT); n += 1
    return n

if __name__ == '__main__': main()
