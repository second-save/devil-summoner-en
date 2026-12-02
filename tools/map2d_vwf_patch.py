#!/usr/bin/env python3
"""City map (MAP2D.BIN, base 0x06020000): VWF for its 16-bpp label drawer + English place names.

0x06039534(dest r4, stride r5 (pixels), words r6, colour r7, shadow colour @r15) draws FONT16 glyphs
(*0x0603DAF0 = 0x0021A000) 16 px apart until 0x8000, with a shadow at (+1,+1). It is replaced by a stub
to code in FONT16 tile 0x5FA that draws packed ASCII pairs as two Latin glyphs and advances every glyph
by the per-tile width table (Japanese tiles keep 16 px, so they are unchanged).
Names: 5-word slots (text + 8000) at 0x0603E684 + i*10, so 8 Latin characters. The caller centres a
name with its word count ((4 - n) * 16), which is close enough for packed English."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); sys.path.insert(0, HERE)
from sh2asm import Asm
from dstext import encode_text, DEC
from font_build import ASCII_TILE, TABLE_OFS

BASE, FONT_LOW = 0x06020000, 0x0021A000
DRAW, TILE = 0x06039534, 0x5FA
NAMES, NNAMES = 0x0603E684, 8
PROMPT, PROMPT_ROOM = 0x0603E756, 14

def draw(org):
    a = Asm(org)
    for r in (8, 9, 10, 11, 12, 13, 14): a.op(f'mov.l r{r},@-r15')
    a.ops('''
        sts.l pr,@-r15
        mov.l @(32,r15),r12
        mov r4,r8
        mov r5,r9
        add r9,r9
        mov r6,r10
        mov r7,r11
        mov #0,r13
    loop:
        mov.w @r10+,r4
        extu.w r4,r4
    ''')
    a.ldw('r0', 0x8000); a.ops('extu.w r0,r0\ncmp/eq r0,r4\nbt end')   # mov.w sign-extends
    a.ldw('r0', 0x2020)
    a.ops('''
        cmp/hs r0,r4
        bt pair
        bsr glyph
        nop
        bra loop
        nop
    pair:
        mov r4,r14
        shlr8 r4
    ''')
    a.ldw('r0', ASCII_TILE - 0x20)
    a.ops('bsr glyph\nadd r0,r4\nmov r14,r4\nextu.b r4,r4\ntst r4,r4\nbt loop')
    a.ldw('r0', ASCII_TILE - 0x20)
    a.ops('bsr glyph\nadd r0,r4\nbra loop\nnop\nend:\nlds.l @r15+,pr')
    for r in (14, 13, 12, 11, 10, 9): a.op(f'mov.l @r15+,r{r}')
    a.ops('rts\nmov.l @r15+,r8')
    # glyph: r4 tile at pixel X r13; uses r0-r7; X += width
    a.label('glyph')
    a.ldl('r1', FONT_LOW); a.ops('''
        mov r4,r2
        shll2 r2
        shll2 r2
        shll r2
        add r1,r2
        mov r13,r3
        add r3,r3
        add r8,r3
        mov #16,r6
    row:
        mov.w @r2+,r5
        shll16 r5
        mov r3,r7
    pix:
        tst r5,r5
        bt rowend
        shll r5
        bf next
        mov.w r11,@r7
        mov r7,r0
        add r9,r0
        add #2,r0
        mov.w r12,@r0
    next:
        bra pix
        add #2,r7
    rowend:
        dt r6
        bf/s row
        add r9,r3
    ''')
    a.ldl('r1', FONT_LOW + TABLE_OFS)
    a.ops('''
        add r4,r1
        mov.b @r1,r1
        extu.b r1,r1
        tst r1,r1
        bf w
        mov #16,r1
    w:
        rts
        add r1,r13
    ''')
    a.pool()
    return a

def font_blobs():
    code = draw(FONT_LOW + TILE * 32).assemble()
    assert len(code) <= (0x600 - TILE) * 32, len(code)
    return [(TILE * 32, code)]

def build(binary):
    tr = json.load(open(os.path.join(ROOT, 'translations/map2d.json'), encoding='utf-8'))
    import combat_vwf_patch as C
    d = bytearray(binary)
    st = C.stub(DRAW, FONT_LOW + TILE * 32); d[DRAW - BASE:DRAW - BASE + len(st)] = st
    for i in range(NNAMES):
        o = NAMES - BASE + i * 10
        ws = struct.unpack_from('>5H', d, o); jp = ''.join(DEC[x] for x in ws[:ws.index(0x8000)])
        en = encode_text(tr[jp]) + [0x8000]; assert len(en) <= 5, (jp, tr[jp])
        struct.pack_into('>5H', d, o, *(en + [0] * (5 - len(en))))
    # city banner = typed ward / city (name slots, 0x06030D4A) + 区 / 市 suffix: no suffix in English
    # (a 4-slot name + 8000 fills a 10-byte slot exactly)
    for a in (0x0603E6DE, 0x0603E6E2):
        assert struct.unpack_from('>2H', d, a - BASE) in ((0x298, 0x8000), (0x296, 0x8000))
        struct.pack_into('>H', d, a - BASE, 0x8000)
    o = PROMPT - BASE
    en = encode_text(tr['＞誰かいる。話しかけますか？']); assert len(en) <= PROMPT_ROOM
    struct.pack_into(f'>{PROMPT_ROOM}H', d, o, *(en + [0] * (PROMPT_ROOM - len(en))))
    return bytes(d)

if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    open(dst, 'wb').write(build(open(src, 'rb').read()))
