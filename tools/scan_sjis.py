#!/usr/bin/env python3
"""Count Shift-JIS text runs (>=minchars double-byte chars) per file."""
import sys, os, re
pat = re.compile(rb'(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){%d,}' % int(sys.argv[2]))
res = []
for root, _, files in os.walk(sys.argv[1]):
    for fn in files:
        p = os.path.join(root, fn)
        d = open(p, 'rb').read()
        runs = []
        for m in pat.finditer(d):
            try:
                s = m.group().decode('shift_jis')
                # require hiragana presence to cut noise
                if sum('ぁ' <= c <= 'ゟ' for c in s) >= 2: runs.append((m.start(), s))
            except UnicodeDecodeError: pass
        if runs: res.append((len(runs), p, runs[:3]))
for n, p, ex in sorted(res, reverse=True):
    print(n, p, [s[:30] for _, s in ex])
