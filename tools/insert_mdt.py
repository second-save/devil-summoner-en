#!/usr/bin/env python3
"""Rebuild battle message files (BTL_SRF.MDT, BUTU_SRF.MDT) from database.csv.
Layout: u16 table of word offsets (relative to 0x400) ending with 0xFFFF, text from 0x400, each string
ending with 0x8000. Files may grow up to their allocated disc sectors (BTL_SRF also ends RAM at 0x00300000).
usage: insert_mdt.py database.csv extracted_dir out_dir [--placeholder | --roundtrip]"""
import csv, os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dstext import encode_text
from vwf_wrap import wrap
LIMITS = {'BTL_SRF.MDT': dict(box_px=176, max_bytes=8192), 'BUTU_SRF.MDT': dict(box_px=320, max_bytes=6144)}
def main():
    src, exdir, outdir = sys.argv[1:4]; ph = '--placeholder' in sys.argv; rt = '--roundtrip' in sys.argv
    rows = {f: [] for f in LIMITS}
    for r in csv.DictReader(open(src, encoding='utf-8-sig')):
        if r['file'] in rows: rows[r['file']].append(r)
    ok = True
    for f, rs in rows.items():
        rs.sort(key=lambda r: int(r['index']))
        if not ph and not rt and not any(r['english'] for r in rs): continue
        lim = LIMITS[f]; ptrs = []; blob = []; cache = {}
        for r in rs:
            is_en = bool(r['english']) or (ph and bool(r['japanese']))
            text = r['english'] or (f"{f[:4]}#{r['index']}: Quick fox." if ph and r['japanese'] else r['japanese'])
            if is_en:
                text, warns = wrap(text, box_px=lim['box_px'], max_lines=2, zero_codes={'8010'})   # 8010 = pause here
                for w_ in warns: print(f'{r["id"]}: warning: {w_}')
            words = tuple(encode_text(text, vwf=is_en))
            if words not in cache: cache[words] = len(blob); blob += list(words) + [0x8000]
            ptrs.append(cache[words])
        assert len(ptrs) * 2 + 2 <= 0x400
        out = bytearray(0x400)
        struct.pack_into('>%dH' % (len(ptrs) + 1), out, 0, *ptrs, 0xFFFF)
        out += struct.pack('>%dH' % len(blob), *blob)
        if len(out) > lim['max_bytes']:
            print(f'{f}: {len(out)} bytes exceeds {lim["max_bytes"]}'); ok = False; continue
        open(os.path.join(outdir, f), 'wb').write(out)
        print(f'{f}: {len(ptrs)} messages, {len(out)} / {lim["max_bytes"]} bytes')
    sys.exit(0 if ok else 1)
if __name__ == '__main__': main()
