#!/usr/bin/env python3
"""Name-entry screen (NAME.BIN, base 0x06020000): VWF for packed ASCII pairs + English strings and Latin grids.

The screen keeps a 19 x 14 cell grid of FONT16 words (0x0603E4F4, 0x28 bytes a row) and redraws rows with
three loops (0x0602F628 all rows, 0x0602F6AC one row, 0x0602F734 top row) plus 0x0602F7C8, each calling a
pixel-precise glyph blitter (r4 tile, r5 X, r6 Y, r7 colour, @r15 colour 2) at X = column * 16:
0x0602F3F4 (four pool entries; glyphs from KANJI.FON at *0x06035E94, the kanji grid) or 0x0602F510
(one; FONT16 at *0x06035E58, prompts and kana rows). Both write the same 4bpp buffer. Those pool entries are pointed at wrappers in FONT16
(resident at 0x0021A000) that pass every word below 0x2020 straight through (Japanese and the kana grid are
unchanged), and draw a packed pair as two Latin glyphs (tile 0x600 + c - 0x20) advancing by the per-tile
width table. A pair in the cell right after a pair continues at the previous pair's end, so a phrase is
proportional while every other cell keeps its 16-px column (the grid cursor stays aligned); a pair padded with
0 (odd tail) ends the phrase. Blitter B also joins name slots 0x750-0x75F holding a Latin glyph.

Not changed: the kana grids. What they show and what a pick enters come from KANJI.FON indices in the
table at 0x060402F8 (0x13 words a row; hiragana rows 1-6, katakana 9-13); the picked glyph is copied
from KANJI.FON into a FONT16 slot 0x750+ (0x06030738), which is what the name fields show. The FONT16
strings at 0x060407E0 / 0x06040920 look like grids but are not what the screen draws. Latin names need
Latin glyphs in that table (KANJI.FON has full-width A-Z) and widths for the dynamic 0x750+ slots."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); sys.path.insert(0, HERE)
from sh2asm import Asm
from dstext import encode_text, ENC
from font_build import name_tile, ASCII_TILE, TABLE_OFS

BASE, FONT_LOW = 0x06020000, 0x0021A000
BLIT_A, BLIT_B = 0x0602F3F4, 0x0602F510
POOLS = {0x0602F6A8: BLIT_A, 0x0602F7B8: BLIT_A, 0x0602F844: BLIT_A, 0x0602F730: BLIT_B}
TILE_A, TILE_B = 0x730, 0x738          # wrapper code, 8 tiles (256 bytes) each at most

def wrapper(org, blit):
    a = Asm(org)
    a.ldw('r0', 0x2020)
    a.ops('cmp/hs r0,r4\nbt pair')
    if blit == BLIT_B:   # name slots holding a Latin glyph (width set, name_glyph_patch) join the phrase too
        # (not the narrow code-name letters: the A-Z grid uses the same tiles and must keep its cells)
        a.ldw('r0', 0x760); a.ops('cmp/hs r0,r4\nbt plain')
        a.ldw('r0', 0x750); a.ops('cmp/hs r0,r4\nbf plain')
        a.ldl('r1', FONT_LOW + TABLE_OFS); a.ops('add r4,r1\nmov.b @r1,r0\ntst r0,r0\nbf pair')
    a.label('plain')
    a.ldl('r1', 'state'); a.ops('mov #0,r0\nmov.l r0,@r1')      # not a pair: forget the phrase
    a.ldl('r0', blit); a.ops('jmp @r0\nnop')                    # tail call, stack untouched
    a.label('pair')
    for r in (8, 9, 10, 11, 12, 13): a.op(f'mov.l r{r},@-r15')
    a.ops('''
        sts.l pr,@-r15
        mov.l @(28,r15),r12
        mov r4,r8
        mov r5,r9
        mov r6,r10
        mov r7,r11
    ''')
    if blit == BLIT_B:   # the first slot of a field (0x750/754/758/75C) starts its own phrase at its cell
        a.ldw('r0', 0x2020)
        a.ops('cmp/hs r0,r8\nbt cont\nmov r8,r0\ntst #3,r0\nbt nocont\ncont:')
    a.ldl('r1', 'state')
    a.ops('''
        mov.l @r1,r0
        tst r0,r0
        bt setx
        mov.l @(8,r1),r0
        cmp/eq r6,r0
        bf setx
        mov.l @(4,r1),r0
        add #16,r0
        cmp/eq r5,r0
        bf setx
        mov.l @(12,r1),r9
        bra setx
        nop
    nocont:
    ''')
    a.ldl('r1', 'state')
    a.ops('''
    setx:
        mov #1,r0
        mov.l r0,@r1
        mov.l r5,@(4,r1)
        mov.l r6,@(8,r1)
    ''')
    a.ldw('r0', 0x2020)
    a.ops('''
        cmp/hs r0,r8
        bt ascii
        bsr tile
        mov r8,r4
        bra done
        mov #1,r2
    ascii:
        mov r8,r4
        shlr8 r4
        bsr one
        extu.b r4,r4
        mov r8,r4
        extu.b r4,r4
        tst r4,r4
        bt/s done
        mov #0,r2
        bsr one
        nop
        mov #1,r2
    done:
    ''')
    # r2 = still in a phrase: a padded pair (odd tail) ends its text, so the next cell starts a new phrase
    a.ldl('r1', 'state'); a.ops('mov.l r2,@r1\nmov.l r9,@(12,r1)\nlds.l @r15+,pr')
    for r in (13, 12, 11, 10, 9): a.op(f'mov.l @r15+,r{r}')
    a.ops('rts\nmov.l @r15+,r8')
    a.label('one')   # r4 = ASCII code: draw at X r9, then X += width
    a.ldw('r0', ASCII_TILE - 0x20)
    a.ops('''
        add r0,r4
    tile:
        mov r4,r13
        sts.l pr,@-r15
        mov.l r12,@-r15
        mov r9,r5
        mov r10,r6
        mov r11,r7
    ''')
    a.ldl('r0', BLIT_B); a.ops('jsr @r0\nnop\nadd #4,r15')   # Latin glyphs live in FONT16 (blitter A reads KANJI.FON)
    a.ldl('r1', FONT_LOW + TABLE_OFS)
    a.ops('''
        add r13,r1
        mov.b @r1,r1
        extu.b r1,r1
        tst r1,r1
        bf w
        mov #16,r1
    w:
        add r1,r9
        lds.l @r15+,pr
        rts
        nop
    ''')
    a.pool()
    a.align(4); a.label('state')
    for _ in range(4): a.long(0)   # in-phrase flag, last cell X, last cell Y, phrase end X
    return a

def font_blobs():
    out = []
    for tile, blit in ((TILE_A, BLIT_A), (TILE_B, BLIT_B)):
        code = wrapper(FONT_LOW + tile * 32, blit).assemble()
        assert len(code) <= 0x100, len(code)
        out.append((tile * 32, code))
    return out

# ---- strings ----------------------------------------------------------------------------------------
def words(s):
    w = encode_text(s)
    return list(struct.unpack('>%dH' % (len(w) // 2), w)) if isinstance(w, (bytes, bytearray)) else list(w)

def cells(spec, n=19):
    """spec: list of (column, text or tile list). Returns n words (0 = blank cell)."""
    row = [0] * n
    for col, v in spec:
        ws = words(v) if isinstance(v, str) else list(v)
        row[col:col + len(ws)] = ws
    assert len(row) == n, spec
    return row

def put(d, off, ws, room):
    assert len(ws) <= room, (hex(off), len(ws), room)
    d[off:off + 2 * len(ws)] = struct.pack('>%dH' % len(ws), *ws)

def build(name_bin):
    tr = json.load(open(os.path.join(ROOT, 'translations/name_screen.json'), encoding='utf-8'))
    d = bytearray(name_bin)
    for pool, blit in POOLS.items():
        o = pool - BASE
        assert struct.unpack_from('>I', d, o)[0] == blit
        struct.pack_into('>I', d, o, FONT_LOW + (TILE_A if blit == BLIT_A else TILE_B) * 32)
    # prompt rows: text in columns 0-7, the original field tiles after it stay where they are
    for off, jp in ((0x20B78, 'あなたの氏名は？'), (0x20BA0, 'コードネームは？'), (0x20BC8, 'あなたの住所は？'),
                    (0x20CB8, 'あなたの職業は？')):
        put(d, off, cells([(0, tr[jp])], 8), 8)
    # "これで いいですか？  YES NO": question in columns 0-11, YES at column 12, NO at 16 (as pairs)
    put(d, 0x20C18, cells([(0, tr['これで いいですか？']), (12, 'YES'), (16, 'NO')]), 19)
    # tab row (columns 1-4, 7-10, 13-16) and the single-tab redraw strings (drawn at columns 1 / 7 / 13)
    put(d, 0x20BF0, cells([(2, tr['漢字']), (8, tr['ひらがな']), (14, tr['カタカナ'])]), 19)
    for off, jp in ((0x20C40, '漢字'), (0x20C68, 'ひらがな'), (0x20C90, 'カタカナ'), (0x20DD0, '英字数字')):
        put(d, off, cells([(1, tr[jp])], 6) + [0x8000], 20)   # 0x28-byte slots (zeros after the 8000)
    # job grid (KANJI.FON-index page rows 17/19/21, jobs at columns 4 and 11; the picker only uses the cursor
    # position): packed English, which the blitter-A wrapper draws as Latin pairs
    for row, (left, right) in zip((17, 19, 21), (('会社員', '学 生'), ('公務員', 'バイト'), ('自営業', '無 職'))):
        off = 0x202F8 + row * 0x26
        old = struct.unpack_from('>19H', d, off); assert old[4] and old[11], (row, old)
        l, r = words(tr[left]), words(tr[right]); assert len(l) <= 7 and len(r) <= 8, (left, right)
        put(d, off, cells([(4, l), (11, r)]), 19)
    # jobs: 0x28-byte slots, 8000-terminated
    for k, jp in enumerate(('会社員', '学 生', '公務員', 'バイト', '自営業', '無 職')):
        off = 0x20CE0 + 0x28 * k
        ws = words(tr[jp]) + [0x8000]
        put(d, off, ws + [0] * (19 - len(ws)), 19)
    return bytes(d)

if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    open(dst, 'wb').write(build(open(src, 'rb').read()))
