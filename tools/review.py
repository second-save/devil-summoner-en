#!/usr/bin/env python3
"""Quality-review pass over existing translations, in chunks a reviewer (human or agent) can handle.

  review.py export [N]   write work/review/NN.tsv (story + NPC, game file/index order, unique Japanese,
                         N lines per chunk, default 105): n, where, jp, current en; plus NN.budget
  review.py export-demon write work/review/10.tsv.. : one chunk per demon-talk personality file (COMBDATA)
  review.py check NN     check work/review/NN_rev.tsv (`n<TAB>english`, changed lines only):
                         control codes, characters, >3 lines per box, and bytes vs the chunk's budget
  review.py apply NN     check, then write the revisions into every translations/*.json holding that Japanese

Budget: each chunk may grow by 80% of its file's free EVE space, in proportion to its current size."""
import csv, glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from tr import check, load_tr
from dstext import encode_text
from vwf_wrap import wrap
DIR = os.path.join(ROOT, 'work', 'review')
FILES = ['EVFILE_0.EVE', 'EVFILE_1.EVE', 'EVFILE_2.EVE', 'MESFILE.EVE']
LIMIT = 0x10000 - 0x5000  # EVE text region (insert_eve.py)

def wrapped(en, f):  # as insert_eve wraps it: the demon-talk grid holds 20 words per line
    return wrap(en, max_words=20 if f.startswith('COMBDATA') else None)

def size(en, f=''):  # bytes the line takes in the EVE text region (+ terminator)
    return 2 * (len(encode_text(wrapped(en, f)[0])) + 1)

def export(n, files=FILES, k=0):
    os.makedirs(DIR, exist_ok=True)
    tr = load_tr(); rows = {}
    for r in csv.DictReader(open(os.path.join(ROOT, 'csv/script.csv'), encoding='utf-8-sig')):
        if r['file'] in files: rows.setdefault(r['file'], []).append(r)
    chunk, done = [], set()
    def flush(f, free, total):
        nonlocal chunk, k
        if not chunk: return
        cur = sum(size(e, f) for _, _, _, e in chunk)
        with open(os.path.join(DIR, f'{k:02d}.tsv'), 'w', encoding='utf-8') as o:
            o.write('n\twhere\tjapanese\tenglish\n')
            for row in chunk: o.write('\t'.join(row) + '\n')
        json.dump({'file': f, 'bytes': cur, 'budget': int(0.8 * free * cur / total)},
                  open(os.path.join(DIR, f'{k:02d}.budget'), 'w'))
        k += 1; chunk = []
    for f in files:
        rs = sorted(rows[f], key=lambda r: int(r['index'])); seen = set(); lines = []
        for r in rs:
            jp = r['japanese']
            if not jp.strip() or jp in seen or jp not in tr: continue
            seen.add(jp)
            if jp not in done: done.add(jp); lines.append((r['index'], jp, tr[jp]))  # shared lines: first file only
        # free space as insert_eve computes it (duplicate messages shared)
        free = LIMIT - sum(size(tr[jp], f) for jp in seen)
        total = sum(size(e, f) for _, _, e in lines) or 1
        for i, (idx, jp, en) in enumerate(lines):
            chunk.append((str(len(chunk)), f'{f}#{idx}', jp, en))
            if len(chunk) >= n and len(lines) - i > n // 3: flush(f, free, total)
        flush(f, free, total)
    print(f'{k} chunks in {DIR}')

def keep_wait_nl(old, new):
    """new with [NL] put back after its k-th [WAIT] wherever old's k-th [WAIT] had one."""
    o, n = old.split('[WAIT]'), new.split('[WAIT]')
    if len(o) != len(n): return new  # code mismatch, reported by check()
    return n[0] + ''.join('[WAIT]' + ('[NL]' + b.lstrip() if a.startswith('[NL]') and not b.startswith('[NL]') else b)
                          for a, b in zip(o[1:], n[1:]))

def load(nn):
    src = [l.rstrip('\n').split('\t') for l in open(os.path.join(DIR, f'{nn}.tsv'), encoding='utf-8')][1:]
    rev = {}
    for l in open(os.path.join(DIR, f'{nn}_rev.tsv'), encoding='utf-8'):
        l = l.rstrip('\n')
        if not l.strip() or l.startswith('n\t'): continue
        a, b = l.split('\t', 1); rev[int(a)] = b
    return src, rev, json.load(open(os.path.join(DIR, f'{nn}.budget')))

def do_check(nn):
    src, rev, bud = load(nn); bad = 0; grow = 0
    for i, en in rev.items():
        _, where, jp, old = src[i]
        errs = check(jp, en) + wrapped(en, bud['file'])[1]
        if en == old: errs.append('unchanged (leave it out)')
        # wrap() restarts the line after [WAIT], but the game doesn't, so the old line break must stay
        if keep_wait_nl(old, en) != en: errs.append('keep [NL] after [WAIT] as in the old line')
        if errs: bad += 1; print(f'#{i} {where}: ' + '; '.join(errs) + f'\n   {en}')
        else: grow += size(en, bud['file']) - size(old, bud['file'])
    print(f'{len(rev)} revised, {bad} with errors; size {grow:+d} bytes of {bud["budget"]} allowed')
    if grow > bud['budget']: print('OVER BUDGET: shorten some lines'); bad += 1
    return bad == 0, src, rev

def apply(nn):
    ok, src, rev = do_check(nn)
    if not ok: sys.exit('not applied')
    by_jp = {src[i][2]: en for i, en in rev.items()}; hits = set()
    for p in sorted(glob.glob(os.path.join(ROOT, 'translations', '*.json'))):
        d = json.load(open(p, encoding='utf-8')); n = 0
        for jp in by_jp.keys() & d.keys(): d[jp] = by_jp[jp]; hits.add(jp); n += 1
        if n:
            json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
            print(f'{os.path.basename(p)}: {n} lines')
    assert hits == set(by_jp), 'some lines not found in translations/'

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'export': export(int(sys.argv[2]) if len(sys.argv) > 2 else 105)
    elif cmd == 'export-demon':
        talk = sorted({r['file'] for r in csv.DictReader(open(os.path.join(ROOT, 'csv/script.csv'), encoding='utf-8-sig'))
                       if r['kind'] == 'demon-talk'}, key=lambda f: (not f.endswith('/GRL.EVE'), f))  # GRL holds the shared lines
        export(10**6, talk, 10)
    elif cmd == 'check': sys.exit(0 if do_check(sys.argv[2])[0] else 1)
    elif cmd == 'apply': apply(sys.argv[2])
