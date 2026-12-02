#!/usr/bin/env python3
"""Find Japanese text runs in program files, whatever the terminator (count-drawn labels have no 8000):
FONT16 16-bit words (kana 0x3F-0xAC, kanji 0x111-0x5F9, voiced 0xCD-0xFF, 0000 gaps), Shift-JIS and
raw JIS X 0208 (KANJI.FON order) byte pairs.
usage: python3 -X utf8 tools/scan_runs.py FILE.. [--min 2] [--enc f16,sjis,jis]"""
import sys, os, re, struct, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dstext import DEC

def jp16(x): return 0x3F <= x <= 0xAC or 0xCD <= x <= 0xFF or 0x111 <= x <= 0x5F9
def f16_runs(d, mn):
    w = struct.unpack('>%dH' % (len(d) // 2), d[:len(d) // 2 * 2])
    i = 0
    while i < len(w):
        if not jp16(w[i]): i += 1; continue
        j = i; n = 0
        while j < len(w) and (jp16(w[j]) or w[j] == 0 or 0xAD <= w[j] <= 0x110 or 0x01 <= w[j] <= 0x3E):
            n += jp16(w[j]); j += 1
        if n >= mn:
            yield i * 2, ''.join(DEC.get(x, '?') for x in w[i:j]).rstrip()
        i = j

def jis_char(a, b):
    try: return bytes([a | 0x80, b | 0x80]).decode('euc_jp')
    except UnicodeDecodeError: return None
def jis_runs(d, mn):
    i = 0
    while i + 1 < len(d):
        j = i; s = ''
        while j + 1 < len(d) and 0x21 <= d[j] <= 0x74 and 0x21 <= d[j + 1] <= 0x7E and (c := jis_char(d[j], d[j + 1])):
            s += c; j += 2
        if len(re.findall(r'[ぁ-ヿ一-鿿]', s)) >= mn and re.search(r'[ぁ-ヿ]', s):
            yield i, s; i = j
        else: i += 2 if j > i else 1

SJ = re.compile(rb'(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])+')
def sjis_runs(d, mn):
    for m in SJ.finditer(d):
        try: s = m.group().decode('shift_jis')
        except UnicodeDecodeError: continue
        if len(re.findall(r'[ぁ-ヿ一-鿿]', s)) >= mn and re.search(r'[ぁ-ヿ]', s): yield m.start(), s

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('files', nargs='+')
    ap.add_argument('--min', type=int, default=2); ap.add_argument('--enc', default='f16,sjis,jis')
    a = ap.parse_args()
    fn = {'f16': f16_runs, 'sjis': sjis_runs, 'jis': jis_runs}
    for p in a.files:
        d = open(p, 'rb').read()
        for e in a.enc.split(','):
            for off, s in fn[e](d, a.min):
                print(f'{os.path.basename(p)}\t{e}\t{off:#x}\t{s}')
