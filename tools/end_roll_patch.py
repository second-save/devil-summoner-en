#!/usr/bin/env python3
"""Staff roll names in English, Western order (END_ROLL.BIN).

Each name is a row of FONT16 tile words drawn as adjacent 16x16 cells: 28 staff names x 6 words at 0x19fa8
(0x0602CDCC) and 10 test players + 2 special thanks x 7 words at 0x20304 / 0x203ac (0x0602D020). Both routines read
glyphs at literal 0x0021A000 (+0x10 for rows 8-15) + id*32. English: each name is rendered once, centred, with the
dialogue's proportional Latin font into a 96 / 112 px strip, cut into 16x16 tiles that go into a bank in END_ROLL's
zero run (file 0x4840-0xab50, unused during the credits), and the four literals point at that bank.
Readings: MobyGames' credits (macrons dropped), except the test players and special thanks, which no English
source lists: their readings are the common ones and unconfirmed (see docs/status.md)."""
import os, struct
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BASE, BANK = 0x06020000, 0x4840
LITERALS = (0xcee4, 0xceec, 0xd138, 0xd140)
TABLES = [(0x19fa8, 6, [   # (kanji family+given as in the file, English)
    ('岡田耕始', 'Kouji Okada'), ('金子一馬', 'Kazuma Kaneko'), ('佐藤雅実', 'Masami Sato'),
    ('國枝剛', 'Tsuyoshi Kunieda'), ('迎一彌', 'Kazuya Mukae'), ('矢部直也', 'Naoya Yabe'),
    ('堀越正弘', 'Masahiro Horikoshi'), ('細谷友博', 'Tomohiro Hosoya'), ('山口太', 'Tai Yamaguchi'),
    ('伊藤龍太郎', 'Ryutaro Ito'), ('礒貝正吾', 'Shogo Isogai'), ('細野雄士', 'Yuji Hosono'),
    ('橋野桂', 'Katsura Hashino'), ('谷川一', 'Hajime Tanigawa'), ('秋山豊', 'Yutaka Akiyama'),
    ('境一憲', 'Kazunori Sakai'), ('佐藤佐和子', 'Sawako Sato'), ('村上哲也', 'Tetsuya Murakami'),
    ('野口暁', 'Akira Noguchi'), ('高島志郎', 'Shiro Takashima'), ('岩崎智美', 'Tomomi Iwasaki'),
    ('片岡いずみ', 'Izumi Kataoka'), ('塩哲', 'Satoshi Shio'), ('五十嵐達也', 'Tatsuya Igarashi'),
    ('副島成記', 'Shigenori Soejima'), ('河崎淳', 'Atsushi Kawasaki'), ('増子司', 'Tsukasa Masuko'),
    ('田崎寿子', 'Toshiko Tasaki')]),
    (0x20304, 7, [
    ('北原育大', 'Yasuhiro Kitahara'), ('住谷義博', 'Yoshihiro Sumitani'), ('戸田貴弘', 'Takahiro Toda'),
    ('大竹麗', 'Rei Otake'), ('香西邦彦', 'Kunihiko Kozai'), ('秋山隆利', 'Takatoshi Akiyama'),
    ('吉村圭司', 'Keiji Yoshimura'), ('瓜生夏樹', 'Natsuki Uryu'), ('関根和人', 'Kazuto Sekine'),
    ('藤田崇洋', 'Takahiro Fujita')]),
    (0x203ac, 7, [('吉田悦子', 'Etsuko Yoshida'), ('村井博昭', 'Hiroaki Murai')])]

def _font():
    t = open(os.path.join(ROOT, 'table/latin_font.bin'), 'rb').read()
    w = open(os.path.join(ROOT, 'table/latin_font.widths'), 'rb').read()
    return (lambda c: struct.unpack('>16H', t[(ord(c) - 32) * 32:(ord(c) - 31) * 32])), (lambda c: 3 if c == ' ' else w[ord(c) - 32])   # space 4 -> 3: 'Tetsuya Murakami' fits 96 px

def strip(text, cells):
    """16 rows of a cells*16 px wide bitmap (python ints, MSB = leftmost), text centred."""
    glyph, width = _font(); W = cells * 16
    ink = sum(width(c) for c in text) - 1   # the last letter's spacing column is blank
    assert ink <= W, (text, ink, W)
    rows = [0] * 16; x = (W - ink) // 2
    for c in text:
        for y, r in enumerate(glyph(c)): rows[y] |= r << (W - 16) >> x
        x += width(c)
    return rows

def tiles(rows, cells):
    W = cells * 16
    return [struct.pack('>16H', *[(r >> (W - 16 - 16 * k)) & 0xFFFF for r in rows]) for k in range(cells)]

def _font16():
    t = {}
    for l in open(os.path.join(ROOT, 'table/font16.tbl'), encoding='utf-8'):
        k, _, v = l.rstrip('\n').partition('=')
        if v: t[int(k, 16)] = v
    return t

def build(data):
    d = bytearray(data); t = _font16(); bank = b''; n = 0
    for off, cells, names in TABLES:
        for i, (jp, en) in enumerate(names):
            o = off + i * cells * 2
            got = ''.join(t[w] for w in struct.unpack_from(f'>{cells}H', d, o) if w)
            assert got == jp, (hex(o), got, jp)
            struct.pack_into(f'>{cells}H', d, o, *range(n, n + cells)); n += cells
            bank += b''.join(tiles(strip(en, cells), cells))
    assert d[BANK:BANK + len(bank)] == bytes(len(bank)) and BANK + len(bank) <= 0xab50
    d[BANK:BANK + len(bank)] = bank
    for k, o in enumerate(LITERALS):
        assert struct.unpack_from('>I', d, o)[0] == 0x0021A000 + 0x10 * (k % 2)
        struct.pack_into('>I', d, o, BASE + BANK + 0x10 * (k % 2))
    return bytes(d)

if __name__ == '__main__':   # preview: end_roll_patch.py out.png
    import sys
    from PIL import Image
    allnames = [(en, c) for _, c, ns in TABLES for _, en in ns]
    im = Image.new('L', (112, 18 * len(allnames)))
    for k, (en, c) in enumerate(allnames):
        for y, r in enumerate(strip(en, c)):
            for x in range(c * 16):
                if r >> (c * 16 - 1 - x) & 1: im.putpixel((x, 18 * k + y), 255)
    build(open(os.path.join(ROOT, 'extracted/END_ROLL.BIN'), 'rb').read())
    im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(sys.argv[1])
