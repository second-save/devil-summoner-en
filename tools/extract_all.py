#!/usr/bin/env python3
"""Extract every known text source of Devil Summoner (Saturn, JP Rev B) into translation CSVs.

Output (in ./csv):
  script.csv    - dialogue / event / NPC / demon-talk / shop text from the .EVE files
  database.csv  - names & descriptions (demons, items, spells, help, battle messages)
  embedded.csv  - candidate strings embedded in program overlays (need pointer work before reinsertion)

Columns: id, file, kind, index, offset, size_limit, speaker, japanese, english, notes
  offset      : byte offset of the string inside the extracted file
  size_limit  : max encoded words (fixed-size fields) or blank when the string is pointer-relocatable
"""
import csv, os, re, struct, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dstext import decode_words, DEC
from extract_eve import read_eve, DATA

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
EX = os.path.join(ROOT, 'extracted')
OUT = os.path.join(ROOT, 'csv')
FIELDS = ['id', 'file', 'kind', 'index', 'offset', 'size_limit', 'speaker', 'japanese', 'english', 'notes']

def words(d, off, n): return struct.unpack_from('>%dH' % n, d, off)
def until_end(d, off, limit=None):
    out = []
    end = len(d) if limit is None else min(len(d), off + limit)
    while off + 1 < end:
        x = struct.unpack_from('>H', d, off)[0]
        if x == 0x8000: return out, True
        out.append(x); off += 2
    return out, False
def dec8(b):
    return ''.join(DEC.get(x, '{%04X}' % x) for x in b).rstrip(' ')
SPEAKER = re.compile(r'^([^\[：]{1,16})：')
def speaker_of(s):
    m = SPEAKER.match(s.replace('[CLR]', '', 1) if s.startswith('[CLR]') else s)
    return m.group(1) if m else ''

def eve_rows():
    kinds = {'EVFILE_0.EVE': 'story', 'EVFILE_1.EVE': 'story', 'EVFILE_2.EVE': 'story',
             'MESFILE.EVE': 'npc', 'SHOPSMP.EVE': 'shop/system'}
    for p in sorted(glob.glob(os.path.join(EX, '**', '*.EVE'), recursive=True)):
        rel = os.path.relpath(p, EX)
        kind = kinds.get(os.path.basename(p), 'demon-talk' if rel.startswith('COMBDATA') else 'event')
        if os.path.basename(p) == 'BOSSTALK.EVE': kind = 'boss-talk'
        seen = {}
        for i, ptr, ws in read_eve(p):
            jp = decode_words(ws)
            note = ''
            if ptr in seen: note = f'same pointer as #{seen[ptr]}'
            else: seen[ptr] = i
            yield dict(file=rel, kind=kind, index=i, offset=DATA + ptr*2, size_limit='',
                       speaker=speaker_of(jp), japanese=jp, notes=note)

def mdt_rows(name, base=0x400, kind='battle-msg'):
    d = open(os.path.join(EX, name), 'rb').read()
    n = d.index(b'\xff\xff', 0) // 2
    # table ends at the first 0xFFFF word (word aligned)
    w = struct.unpack('>%dH' % (len(d)//2), d)
    n = w.index(0xFFFF)
    for i in range(n):
        off = base + w[i]*2
        ws, _ = until_end(d, off)
        yield dict(file=name, kind=kind, index=i, offset=off, size_limit='', speaker='',
                   japanese=decode_words(ws), notes='')

def fixed_rec_rows(name, recsize, kind):
    d = open(os.path.join(EX, name), 'rb').read()
    for i in range(len(d)//recsize):
        ws, ok = until_end(d, i*recsize, recsize)
        yield dict(file=name, kind=kind, index=i, offset=i*recsize, size_limit=recsize//2 - 1,
                   speaker='', japanese=decode_words(ws), notes='' if ok else 'no terminator')

def namedesc_rows(name, kind):
    """ITEMNAME/MAGNAME: 0x60-byte records: u32 flags, 8-byte name (8-bit tiles), 16-bit description."""
    d = open(os.path.join(EX, name), 'rb').read()
    for i in range(len(d)//0x60):
        r = i*0x60
        nm = d[r+4:r+12].split(b'\0\0')[0] if False else d[r+4:r+12]
        yield dict(file=name, kind=kind + '-name', index=i, offset=r+4, size_limit=8, speaker='',
                   japanese=dec8(nm), notes='8-bit tile codes (<0x100), fixed 8 bytes')
        ws, ok = until_end(d, r+12, 0x60-12)
        yield dict(file=name, kind=kind + '-desc', index=i, offset=r+12, size_limit=(0x60-12)//2 - 1,
                   speaker='', japanese=decode_words(ws), notes='')

def fixed8_rows(name, size, kind):
    d = open(os.path.join(EX, name), 'rb').read()
    for i in range(len(d)//size):
        yield dict(file=name, kind=kind, index=i, offset=i*size, size_limit=size, speaker='',
                   japanese=dec8(d[i*size:(i+1)*size]), notes='8-bit tile codes (<0x100)')

def md8_rows():
    """BTL_MES.MD8: leftover developer English. byte-1 = FONT16 tile, 0x40 = space, 0x80 = end."""
    d = open(os.path.join(EX, 'BTL_MES.MD8'), 'rb').read()
    w = struct.unpack('>%dH' % (len(d)//2), d)
    n = w.index(0xFFFF)
    for i in range(n):
        off = 0x800 + w[i]; j = off; s = ''
        while d[j] != 0x80:
            b = d[j]; s += ' ' if b == 0x40 else DEC.get(b - 1, '{%02X}' % b); j += 1
        yield dict(file='BTL_MES.MD8', kind='debug-english', index=i, offset=off, size_limit='',
                   speaker='', japanese=s, notes='developer placeholder text; probably unused')

def embedded_rows():
    """Heuristic scan of program overlays for 0x8000-terminated 16-bit strings."""
    jp = re.compile(r'[ぁ-ヿ一-鿿]')
    for p in sorted(glob.glob(os.path.join(EX, '*.BIN'))):
        rel = os.path.relpath(p, EX)
        d = open(p, 'rb').read()
        n = len(d)//2
        w = struct.unpack('>%dH' % n, d[:n*2])
        i = 0; idx = 0
        while i < n:
            j = i
            while j < n and (0 < w[j] < 0x750 or 0x8001 <= w[j] <= 0x80FF or (w[j] == 0 and j > i)): j += 1
            if j < n and w[j] == 0x8000 and j - i >= 2:
                s = decode_words(w[i:j])
                real = len(jp.findall(s))
                # reject glyph/graphics noise: need >=2 kana/kanji and mostly text
                if real >= 2 and real * 2 >= len(re.sub(r'\[[^\]]*\]', '', s).strip()):
                    yield dict(file=rel, kind='embedded', index=idx, offset=i*2, size_limit=j - i,
                               speaker='', japanese=s, notes='in-place only until pointers are mapped')
                    idx += 1
                i = j + 1
            else: i = max(j, i + 1)

def write(name, rows):
    os.makedirs(OUT, exist_ok=True)
    rows = list(rows)
    with open(os.path.join(OUT, name), 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.DictWriter(f, FIELDS)
        wr.writeheader()
        for k, r in enumerate(rows):
            r = dict(r); r['id'] = f"{os.path.splitext(name)[0]}-{k:05d}"; r.setdefault('english', '')
            wr.writerow(r)
    print(f'{name}: {len(rows)} rows')
    return rows

if __name__ == '__main__':
    write('script.csv', eve_rows())
    db = []
    db += fixed8_rows('DVLNAME.DAT', 8, 'demon-name')
    db += fixed8_rows('CHARNAME.DAT', 8, 'default-name')
    db += namedesc_rows('ITEMNAME.DAT', 'item')
    db += namedesc_rows('MAGNAME.DAT', 'spell')
    db += fixed_rec_rows('NORMHELP.DAT', 84, 'menu-help')
    db += fixed_rec_rows('BTL_HELP.DAT', 44, 'battle-help')
    db += mdt_rows('BTL_SRF.MDT')
    db += mdt_rows('BUTU_SRF.MDT')
    db += md8_rows()
    write('database.csv', db)
    write('embedded.csv', embedded_rows())
