"""Build the patched FONT16.FON: proportional Latin glyphs, per-tile width table, VWF code blobs.

Tile map (FONT16, 32 bytes/tile):
  0x0B-0x24 / 0x25-0x3E  A-Z / a-z redrawn narrow (used by 8-bit names; Japanese text with Latin letters too)
  0xAE / 0xAD / 0xB0 / 0xB2   name space / '-' / '.' / apostrophe: the menu lists (item, equip, demons) draw
                names with the 8x8 FONT8, same codes below 0xC0: ・ (blanked in FONT8 by build_disc) / ー / ． / ’.
                FONT16 tiles redrawn Latin. The old 0xC1-0xC3 / 0xB1 drew 円 / 10 / 11 / _ there ("D11Eagle")
  0x600-0x65F   ASCII 0x20-0x7F for packed text pairs (words 0x2020-0x7E7E)
  0x660-0x662   legacy 96-byte ASCII width table (offset 0xCC00)
  0x670 / 0x690 / 0x6B0   menu VWF code (NORMCOM wrapper, COMBAT wrapper, NORMCOM sprite strings)
  0x6C0-0x6FF   per-tile width table, 2048 bytes at 0xD800 (0 = renderer default)
  0x700-0x718   MSGR helpers (msgr_vwf_patch, added by build_disc); 0x720 / 0x728  DA_3D / EVENT sprite strings"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
ASCII_TILE, WTAB_OFS, TABLE_OFS = 0x600, 0xCC00, 0xD800
NAME_PUNCT = {' ': 0xAE, '-': 0xAD, '.': 0xB0, "'": 0xB2}
def name_tile(ch):
    if 'A' <= ch <= 'Z': return 0x0B + ord(ch) - 65
    if 'a' <= ch <= 'z': return 0x25 + ord(ch) - 97
    if '0' <= ch <= '9': return 0x01 + ord(ch) - 48
    return NAME_PUNCT[ch]
def encode_name(s, size=8):
    """English name -> fixed-size byte field (1 byte per character, 0x00 padding)."""
    b = bytes(name_tile(c) for c in s)
    if len(b) > size: raise ValueError(f'name too long ({len(b)} > {size}): {s}')
    return b + bytes(size - len(b))
def build_font(orig=None, latin=None, widths=None, names=True):
    """names=False skips the narrow A-Z/a-z + punctuation tiles (for equivalence tests)."""
    import combat_vwf_patch
    f = bytearray(orig or open(os.path.join(ROOT, 'extracted/FONT16.FON'), 'rb').read())
    tiles = latin or open(os.path.join(ROOT, 'table/latin_font.bin'), 'rb').read()
    w = list(widths or open(os.path.join(ROOT, 'table/latin_font.widths'), 'rb').read())
    glyph = lambda c: tiles[(ord(c) - 0x20) * 32:(ord(c) - 0x1F) * 32]
    f[ASCII_TILE * 32:ASCII_TILE * 32 + len(tiles)] = tiles
    f[WTAB_OFS:WTAB_OFS + 96] = bytes(w)
    table = bytearray(2048)
    for i in range(96): table[ASCII_TILE + i] = w[i]
    if names:
        for ch in [chr(c) for c in range(65, 91)] + [chr(c) for c in range(97, 123)] + list(NAME_PUNCT):
            t = name_tile(ch); f[t * 32:t * 32 + 32] = glyph(ch); table[t] = w[ord(ch) - 0x20]
        table[NAME_PUNCT[' ']] = 4
    f[TABLE_OFS:TABLE_OFS + 2048] = table
    for off, code in combat_vwf_patch.font_blobs():
        assert off + len(code) <= TABLE_OFS or off >= TABLE_OFS + 2048
        f[off:off + len(code)] = code
    return bytes(f)
