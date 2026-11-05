#!/usr/bin/env python3
"""Insert item / spell descriptions (ITEMNAME/MAGNAME, record +12, 41 words), menu help (NORMHELP,
84-byte records, 41 words) and battle help (BTL_HELP, 44-byte records, 21 words) from database.csv.
English is packed 2 chars/word; each string ends with 0x8000.
usage: insert_db.py database.csv extracted_dir out_dir [--placeholder]"""
import csv, os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dstext import encode_text
from vwf_wrap import WIDTHS
LINE_PX = 330  # battle window: 352 px cleared, text starts at x=16
def px(line):
    return sum(WIDTHS[ord(c) - 0x20] if 0x20 <= ord(c) < 0x7F else 16 for c in line)
def main():
    src, exdir, outdir = sys.argv[1:4]; ph = '--placeholder' in sys.argv
    files = {'ITEMNAME.DAT': 'item-desc', 'MAGNAME.DAT': 'spell-desc', 'NORMHELP.DAT': 'menu-help', 'BTL_HELP.DAT': 'battle-help'}
    maxw = {'item-desc': 41, 'spell-desc': 41, 'menu-help': 41, 'battle-help': 21}
    data = {f: bytearray(open(os.path.join(exdir, f), 'rb').read()) for f in files}
    n = 0; ok = True
    for r in csv.DictReader(open(src, encoding='utf-8-sig')):
        if r['file'] not in files or r['kind'] != files[r['file']]: continue
        tag = f"{r['file'][:4]}#{r['index']}"
        en = r['english'] or ((f"{tag}: The quick brown fox[NL]jumps over the lazy dog." if maxw[r['kind']] > 21 else f"{tag}: Quick brown fox") if ph else '')
        if not en: continue
        for line in en.split('[NL]'):
            if px(line) > LINE_PX: print(f'{r["id"]}: line too wide ({px(line)} px): {line}'); ok = False
        w = encode_text(en)
        m = maxw[r['kind']]
        if len(w) > m: print(f'{r["id"]}: too long ({len(w)} words, max {m})'); ok = False; continue
        off = int(r['offset']); d = data[r['file']]
        struct.pack_into(f'>{m + 1}H', d, off, *(w + [0x8000] + [0] * (m - len(w))))
        n += 1
    for f, d in data.items():
        open(os.path.join(outdir, f), 'wb').write(d)
    print(f'descriptions inserted: {n}')
    sys.exit(0 if ok else 1)
if __name__ == '__main__': main()
