#!/usr/bin/env python3
"""Rebuild .EVE message tables from a translation CSV.
usage: insert_eve.py script.csv extracted_dir out_dir [--column english|japanese] [--placeholder PREFIX[,PREFIX]]
--placeholder fills untranslated rows of matching files with tagged English test text.
For each EVE file: messages are re-encoded (english column, falling back to japanese when empty),
packed from 0x5000 with duplicate-pointer sharing, and the pointer table at 0x4800 rewritten
(terminated by 0xFFFF). Bytecode (0x0000-0x47FF) is left untouched."""
import csv, os, struct, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dstext import encode_text
from vwf_wrap import wrap
from extract_eve import PTR, DATA
LIMIT = 0x10000
def build(orig, msgs):
    out = bytearray(orig[:DATA]) + bytearray(LIMIT - DATA)
    ptrs = []; pos = 0; cache = {}
    for words in msgs:
        key = tuple(words)
        if key in cache: ptrs.append(cache[key]); continue
        blob = struct.pack('>%dH' % (len(words)+1), *words, 0x8000)
        if DATA + pos*2 + len(blob) > LIMIT:
            raise OverflowError(f'text region overflow: need {DATA + pos*2 + len(blob) - LIMIT} more bytes')
        out[DATA + pos*2: DATA + pos*2 + len(blob)] = blob
        cache[key] = pos; ptrs.append(pos); pos += len(words) + 1
    tbl = struct.pack('>%dH' % (len(ptrs)+1), *ptrs, 0xFFFF)
    if len(tbl) > DATA - PTR: raise OverflowError('pointer table overflow')
    out[PTR:DATA] = tbl + bytes(DATA - PTR - len(tbl))
    return bytes(out), pos*2
def main():
    src, exdir, outdir = sys.argv[1:4]
    col = sys.argv[sys.argv.index('--column')+1] if '--column' in sys.argv else 'english'
    placeholder = sys.argv[sys.argv.index('--placeholder')+1].split(',') if '--placeholder' in sys.argv else []
    per = collections.defaultdict(list)
    for r in csv.DictReader(open(src, encoding='utf-8-sig')):
        per[r['file']].append(r)
    ok = True
    for f, rows in sorted(per.items()):
        rows.sort(key=lambda r: int(r['index']))
        msgs = []
        for r in rows:
            text = r[col] if r.get(col) else r['japanese']
            if not r.get(col) and placeholder and any(f.startswith(x) for x in placeholder):
                tag = os.path.basename(f).split('.')[0]
                r = dict(r); r[col] = f'{tag}#{r["index"]}: The quick brown fox jumps over the lazy dog.'
                text = r[col]
            if r.get(col) and not text.startswith('{F12}'):
                text, warns = wrap(text, max_words=20 if f.startswith('COMBDATA') else None)
                for w_ in warns: print(f'{r["id"]}: warning: {w_}')
            if text.startswith('{F12}'): text = text[5:]   # FONT12-mode screen (Gouma-den): no auto-wrap; packed ASCII
            try: msgs.append(encode_text(text, vwf=bool(r.get(col))))    # draws from the FONT16 Latin tiles there too
            except KeyError as e:
                print(f'{r["id"]}: character {e} not in font table'); ok = False; msgs.append([])
        orig = open(os.path.join(exdir, f), 'rb').read()
        try: data, used = build(orig, msgs)
        except OverflowError as e: print(f'{f}: {e}'); ok = False; continue
        dst = os.path.join(outdir, f); os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(data)
        print(f'{f}: {len(msgs)} msgs, {used} bytes text, {LIMIT - DATA - used} bytes free')
    sys.exit(0 if ok else 1)
if __name__ == '__main__': main()
