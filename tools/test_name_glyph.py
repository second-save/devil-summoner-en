"""Name slot glyphs (tools/name_glyph_patch.py) in the SH-2 emulator: Latin picks get the proportional glyph and
its width, kanji/kana keep the KANJI.FON glyph with width 0 (original bytes), pairs pack two letters, the LOAD
sentinel copies tile 0, fix_all rebuilds widths from the persistent indices. Preview: work/name_slots.png."""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh2emu import SH2
import name_glyph_patch as P, font_build
from font_build import ASCII_TILE, TABLE_OFS
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
KANJI = open(os.path.join(ROOT, 'extracted/KANJI.FON'), 'rb').read()
NAME = open(os.path.join(ROOT, 'extracted/NAME.BIN'), 'rb').read()
FONT = bytearray(font_build.build_font())
for off, code in P.font_blobs(): FONT[off:off + len(code)] = code
W = lambda c: FONT[TABLE_OFS + ASCII_TILE + ord(c) - 0x20]

def cpu():
    c = SH2(); c.load(0x06020000, P.patch('NAME.BIN', NAME)); c.load(0x0021A000, bytes(FONT))
    c.load(0x00240000, KANJI); c.wl(0x06035E94, 0x00240000); c.wl(0x06035E58, 0x0021A000)
    return c
slot = lambda c, s: bytes(c.lo[0x1A000 + s * 32 - 0:0x1A000 + s * 32 + 32])
width = lambda c, s: c.lo[0x1A000 + TABLE_OFS + s]
glyph = lambda ch: bytes(FONT[(ASCII_TILE + ord(ch) - 0x20) * 32:][:32])

def shifted(*chars):
    """Glyphs side by side, each at x = sum of the widths before it."""
    out = bytearray(32)
    for r in range(16):
        v, x = 0, 0
        for ch in chars: v |= struct.unpack_from('>H', glyph(ch), r * 2)[0] >> x; x += W(ch)
        struct.pack_into('>H', out, r * 2, v & 0xFFFF)
    return bytes(out)

if __name__ == '__main__':
    c = cpu()
    c.call(0x06030738, P.kidx('Ｋ'), 0x750); assert slot(c, 0x750) == glyph('K') and width(c, 0x750) == W('K')
    c.call(0x06030738, P.kidx('ｙ'), 0x751); assert slot(c, 0x751) == glyph('y') and width(c, 0x751) == W('y')
    c.call(0x06030738, P.kidx('７'), 0x752); assert slot(c, 0x752) == glyph('7')
    c.call(0x06030738, P.kidx('’'), 0x753); assert slot(c, 0x753) == glyph("'")
    k = P.kidx('朝'); c.call(0x06030738, k, 0x754)
    assert slot(c, 0x754) == KANJI[k * 32:k * 32 + 32] and width(c, 0x754) == 0
    c.call(0x06030738, 0x4869, 0x758)             # "Hi"
    assert slot(c, 0x758) == shifted('H', 'i') and width(c, 0x758) == W('H') + W('i'), width(c, 0x758)
    c.call(0x06030738, 0x6900, 0x759)             # "i" alone (second byte 0)
    assert slot(c, 0x759) == glyph('i') and width(c, 0x759) == W('i')
    s3 = P.slot_index('aki'); assert s3 >= P.STR0
    c.call(0x06030738, s3, 0x75A)                 # "aki" (string slot)
    assert slot(c, 0x75A) == shifted('a', 'k', 'i') and width(c, 0x75A) == W('a') + W('k') + W('i')
    # LOAD / SAVE copy: sentinel -> tile 0, returns 0; else 1
    for f, at in (('LOAD.BIN', 0x0602AA60), ('SAVE.BIN', 0x0602AFDC)):
        d = P.patch(f, open(os.path.join(ROOT, 'extracted', f), 'rb').read()); c.load(0x06020000, d); c.load(0x00250000, KANJI)
        assert c.call(at, 0x8000, 0x75C) == 0 and slot(c, 0x75C) == bytes(FONT[:32]) and width(c, 0x75C) == 0
        assert c.call(at, P.kidx('Ａ'), 0x75D) == 1 and slot(c, 0x75D) == glyph('A')
        assert c.call(at, k, 0x75E) == 1 and slot(c, 0x75E) == KANJI[k * 32:k * 32 + 32]
    # fix_all after a FONT16 reload (widths cleared): rebuilt from the persistent indices
    idx = [P.kidx('Ｋ'), P.kidx('ｙ'), 0x8000, 0x8000, k, 0x8000, 0x8000, 0x8000,
           0x4869, 0x7261, s3, 0x6B69, 0x4173, 0x6168, 0x6900, 0x8000]
    for i, v in enumerate(idx): c.ww(P.NAMES + 2 * i, v)
    for s in range(16): c.wb(0x0021A000 + TABLE_OFS + 0x750 + s, 0xEE)
    c.call(P.entry('fix_all'))
    want = [W('K'), W('y'), 0, 0, 0, 0, 0, 0, W('H') + W('i'), W('r') + W('a'), W('a') + W('k') + W('i'), W('k') + W('i'),
            W('A') + W('s'), W('a') + W('h'), W('i'), 0]
    got = [width(c, 0x750 + s) for s in range(16)]
    assert got == want, (got, want)
    assert P.default_address()[3] == 0 and P.default_address()[7] == 0   # 3 slots per address field
    print('name slots: Latin / pairs / strings / kanji / LOAD-SAVE sentinel / fix_all ok')
