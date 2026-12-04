#!/usr/bin/env python3
"""LEVEL_UP.BIN: the "魔法を習得" (learned a spell) banner over the new spell's name.

The banner code (0x06028F4A) copies exactly 6 words from 0x06028F2C (5 FONT16 tiles + 8000) and draws them as
fixed 16-px cells, without VWF, so 5 cells are all there is. The English text is set proportionally (the narrow
A-Z / a-z name glyphs, 1 px apart) into an 80x16 strip, cut into 5 tiles stored in free FONT16 slots
0x663-0x667 (placeholder glyphs), and the string points at them.
usage: python3 tools/levelup_spell_patch.py [preview.png]"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import font_build
from dstext import DEC

TEXT = 'Spell learned'
STR, BASE, TILE, CELLS = 0x06028F2C, 0x06020000, 0x663, 5
JP = '魔法を習得'

def _glyph_cols(font, ch):
    """Column bit lists of a narrow name glyph, trimmed to its used width (space: 3 empty columns)."""
    if ch == ' ': return [[0] * 16] * 3
    t = font[font_build.name_tile(ch) * 32:][:32]
    rows = [int.from_bytes(t[r * 2:r * 2 + 2], 'big') for r in range(16)]
    cols = [[(rows[r] >> (15 - c)) & 1 for r in range(16)] for c in range(16)]
    while cols and not any(cols[-1]): cols.pop()
    return cols

def tiles(font):
    strip = []
    for ch in TEXT: strip += _glyph_cols(font, ch) + [[0] * 16]
    strip = strip[:-1]
    assert len(strip) <= CELLS * 16, f'{TEXT!r} is {len(strip)} px, room {CELLS * 16}'
    pad = (CELLS * 16 - len(strip)) // 2
    strip = [[0] * 16] * pad + strip + [[0] * 16] * (CELLS * 16 - len(strip) - pad)
    out = b''
    for k in range(CELLS):
        cols = strip[k * 16:k * 16 + 16]
        out += b''.join(sum(cols[c][r] << (15 - c) for c in range(16)).to_bytes(2, 'big') for r in range(16))
    return out

def font_blobs():
    return [(TILE * 32, tiles(font_build.build_font()))]

def build(levelup):
    d = bytearray(levelup); o = STR - BASE
    assert ''.join(DEC[w] for w in struct.unpack_from('>5H', d, o)) == JP and d[o + 10:o + 12] == b'\x80\x00'
    struct.pack_into('>5H', d, o, *range(TILE, TILE + CELLS))
    return bytes(d)

if __name__ == '__main__':
    t = tiles(font_build.build_font())
    for r in range(16):
        print(''.join('#' if (int.from_bytes(t[k * 32 + r * 2:k * 32 + r * 2 + 2], 'big') >> (15 - c)) & 1 else '.'
                      for k in range(CELLS) for c in range(16)))
