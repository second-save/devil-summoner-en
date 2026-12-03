#!/usr/bin/env python3
"""Save / load screens and the automap title (SAVE.BIN, LOAD.BIN, AUTOMAPC.BIN; base 0x06020000).

All three draw labels with the same sprite-texture string routine as NORMCOM's 0x060391E4 (r4 words,
r5 count, r6 colour, r7 X, stack [Y, layer, records]; glyph routine per file). Each gets a stub to
combat_vwf_patch.tex_string (packed ASCII pairs, per-tile widths) in FONT16 tiles 0x677 / 0x67F / 0x687.
Strings are drawn by count from pool pointers (found with `tools/gh.py FILE callargs ROUTINE`), so the
English goes in place: never more words than the Japanese, padded with blank words.

Location names: each file has its own copy of the 144-entry table (see maze_vwf_patch). AUTOMAPC passes
the record to the routine (count 4 at 0x06029B24 -> 5), so it takes the 10-character names. SAVE and LOAD
copy 4 words into an 8-byte buffer first, so they get translations/locations_short.json (8 characters).
shortcut: SAVE/LOAD names are capped at 8 characters; re-frame their copy loops (LOAD 0x0602A8C8 stack
buffer, SAVE 0x0602AD28 -> 0x06073B90) to show the 10-character names."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); sys.path.insert(0, HERE)
from dstext import encode_text, DEC
from font_build import name_tile
import combat_vwf_patch as C, maze_vwf_patch as M

BASE, FONT_LOW = 0x06020000, 0x0021A000
B, F = name_tile('B'), name_tile('F')
WARDS = ('朝日区', '臨海公園', '笠置山', '矢来区', '中央区', '雲雀ヶ丘')
FILES = {
    'SAVE.BIN': dict(tex=0x060281E8, glyph=0x06028128, tile=0x677, table=0x50928, names='locations_short.json',
        text=[(0x50760, 5), (0x5076A, 15), (0x50788, 17), (0x508A4, 11), (0x508C6, 11),
              (0x51B2C, 2), (0x51B30, 5)] + [(0x51B3A + 8 * k, 4) for k in range(6)],
        rows=[(0x50658, 3, 11), (0x508DC, 3, 11)],
        words={0x51B8A: [0, B], 0x51B8E: [F]}),
    'LOAD.BIN': dict(tex=0x06029520, glyph=0x06029460, tile=0x67F, table=0x51810, names='locations_short.json',
        text=[(0xB1B4, 5), (0xB1BE, 15), (0xB1DC, 17), (0x52A14, 2), (0x52A18, 5)] + [(0x52A22 + 8 * k, 4) for k in range(6)],
        rows=[(0xB1FE, 3, 11), (0xB01E, 2, 20), (0xB01E + 2 * 40, 2, 20), (0xB01E + 4 * 40, 2, 20), (0xB01E + 6 * 40, 4, 20)],
        words={0x52A62: [0, B], 0x52A66: [F]}),
    'AUTOMAPC.BIN': dict(tex=0x06026CD0, glyph=0x06026B6C, tile=0x687, table=0x3A418, names='locations.json',
        text=[(0xA69C, 6)], rows=[], words={}, count5=0x06029B24),   # 0xA69C: marker menu, 6 words by count
}

def jp_at(d, off, n):
    """Japanese text of a slot (blank words as one space, trailing blanks dropped)."""
    return ''.join(DEC.get(x, '?') if x else ' ' for x in struct.unpack_from(f'>{n}H', d, off)).rstrip(' ').lstrip(' ')

def font_blobs():
    out = []
    for f, c in FILES.items():
        code = C.tex_string(FONT_LOW + c['tile'] * 32, c['glyph']).assemble()
        assert len(code) <= 0x100, (f, len(code))
        out.append((c['tile'] * 32, code))
    return out

def put(d, off, ws, room):
    assert len(ws) <= room, (hex(off), len(ws), room, ws)
    struct.pack_into(f'>{room}H', d, off, *(ws + [0] * (room - len(ws))))

def build(name, binary):
    c = FILES[name]; tr = json.load(open(os.path.join(ROOT, 'translations/save_screen.json'), encoding='utf-8'))
    d = bytearray(binary)
    st = C.stub(c['tex'], FONT_LOW + c['tile'] * 32); d[c['tex'] - BASE:c['tex'] - BASE + len(st)] = st
    for off, n in c['text']:
        jp = jp_at(d, off, n)
        put(d, off, encode_text(tr[jp]), n)
    for off, rows, width in c['rows']:
        jp = ''.join(jp_at(d, off + r * width * 2, width) for r in range(rows)).replace(' ', '')
        lines = {k.replace(' ', ''): v for k, v in tr.items()}[jp].split('|'); assert len(lines) <= rows, (jp, lines)
        for r in range(rows):
            put(d, off + r * width * 2, encode_text(lines[r]) if r < len(lines) else [], width)
    for off, ws in c['words'].items():
        assert all(struct.unpack_from('>H', d, off + 2 * i)[0] in (0x138, 0x22B, 0x22C) for i in range(len(ws)))
        struct.pack_into(f'>{len(ws)}H', d, off, *ws)
    if 'count5' in c:
        o = c['count5'] - BASE; assert d[o:o + 2] == b'\xE5\x04'; d[o + 1] = 5
    names = json.load(open(os.path.join(ROOT, 'translations', c['names']), encoding='utf-8'))
    M.put_names(d, c['table'], names)
    return bytes(d)

if __name__ == '__main__':
    name, src, dst = sys.argv[1:4]
    open(dst, 'wb').write(build(name, open(src, 'rb').read()))
