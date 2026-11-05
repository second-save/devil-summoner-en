#!/usr/bin/env python3
"""Translation workflow helper. Translations are stored as JSON maps japanese -> english in
translations/<name>.json (source of truth) and applied to every CSV row with that exact Japanese.

  tr.py dump <csv> <filter> [n]   print the next n untranslated unique strings (filter: kind=..., file=..., or 'all')
                                  and remember them in work/batch.json with ids 0..n-1
  tr.py apply <name>              read work/batch_en.json {id: english} -> merge into translations/<name>.json
  tr.py sync                      write all translations/*.json into csv/script.csv + csv/database.csv
  tr.py stats                     progress per kind
Checks on apply: control codes ([WAIT], [CLR], [8019]...) must match the Japanese (except [NL], which is
re-wrapped automatically), and names must fit 8 bytes."""
import csv, glob, json, os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
TR_DIR = os.path.join(ROOT, 'translations'); os.makedirs(TR_DIR, exist_ok=True)
CSVS = ['csv/script.csv', 'csv/database.csv']
NAME_KINDS = {'demon-name', 'default-name', 'item-name', 'spell-name'}
def load_tr():
    m = {}
    for p in sorted(glob.glob(os.path.join(TR_DIR, '*.json'))): m.update(json.load(open(p, encoding='utf-8')))
    return m
def rows(path):
    return list(csv.DictReader(open(os.path.join(ROOT, path), encoding='utf-8-sig')))
def match(r, flt):
    if flt == 'all': return True
    k, v = flt.split('=', 1)
    return any(r[k] == x or r[k].startswith(x) for x in v.split(','))
codes = lambda s: sorted(re.findall(r'\[(?!NL\]|8004\])[0-9A-Z]+\]', s))  # [8004] = pause, count may differ
def check(jp, en, kind=None):
    errs = []
    if codes(jp) != codes(en): errs.append(f'codes differ: {codes(jp)} vs {codes(en)}')
    if kind in NAME_KINDS:
        from font_build import encode_name
        try: encode_name(en)
        except Exception as e: errs.append(str(e))
    else:
        from dstext import encode_text
        try: encode_text(en[5:] if en.startswith('{F12}') else en)
        except KeyError as e: errs.append(f'unsupported character {e}')
    return errs
def main():
    cmd = sys.argv[1]
    if cmd == 'dump':
        path, flt = sys.argv[2], sys.argv[3]; n = int(sys.argv[4]) if len(sys.argv) > 4 else 40
        tr = load_tr(); seen = []; kinds = {}
        for r in rows(path):
            jp = r['japanese']
            if not jp.strip() or jp in tr or jp in kinds or not match(r, flt): continue
            kinds[jp] = r['kind']; seen.append(jp)
            if len(seen) >= n: break
        json.dump([{'id': i, 'jp': s, 'kind': kinds[s]} for i, s in enumerate(seen)],
                  open(os.path.join(ROOT, 'work/batch.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        for i, s in enumerate(seen): print(f'{i}\t{s}')
    elif cmd == 'apply':
        name = sys.argv[2]
        batch = {b['id']: b for b in json.load(open(os.path.join(ROOT, 'work/batch.json'), encoding='utf-8'))}
        txt = os.path.join(ROOT, 'work/batch_en.txt')
        if os.path.exists(txt):
            en = {}
            for line in open(txt, encoding='utf-8'):
                line = line.rstrip('\n')
                if not line.strip(): continue
                k, v = line.split('\t', 1); en[k.strip()] = v
            os.replace(txt, txt + '.applied')
        else:
            en = json.load(open(os.path.join(ROOT, 'work/batch_en.json'), encoding='utf-8'))
        missing = [k for k in (str(i) for i in batch) if k not in en]
        if missing: print('untranslated ids in batch:', ','.join(missing))
        p = os.path.join(TR_DIR, name + '.json')
        cur = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
        bad = 0
        for k, v in en.items():
            b = batch[int(k)]
            errs = check(b['jp'], v, b['kind'])
            if errs: print(f'#{k}: {"; ".join(errs)}\n   {b["jp"]}\n   {v}'); bad += 1; continue
            cur[b['jp']] = v
            if b['kind'] in ('demon-talk', 'boss-talk'):
                from vwf_wrap import wrap
                for w in wrap(v, max_words=20)[1]: print(f'#{k}: {w}')
        json.dump(cur, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        print(f'{name}: +{len(en) - bad} ({len(cur)} total), {bad} rejected')
    elif cmd == 'sync':
        tr = load_tr(); total = 0
        for path in CSVS:
            rs = rows(path); n = 0
            for r in rs:
                if r['japanese'] in tr and r['japanese'].strip():
                    r['english'] = tr[r['japanese']]; n += 1
            w = csv.DictWriter(open(os.path.join(ROOT, path), 'w', newline='', encoding='utf-8-sig'), rs[0].keys())
            w.writeheader(); w.writerows(rs); total += n
            print(f'{path}: {n} rows translated')
    elif cmd == 'stats':
        tr = load_tr()
        for path in CSVS:
            c = collections.Counter(); d = collections.Counter()
            for r in rows(path):
                if not r['japanese'].strip(): continue
                c[r['kind']] += 1; d[r['kind']] += r['japanese'] in tr
            print(path, {k: f'{d[k]}/{c[k]}' for k in c})
if __name__ == '__main__': main()
