"""VWF for the CONFIG screen (CFG_SET.BIN, loaded at 0x06020000).

The screen draws each label into its own VDP1 sprite texture: 0x06027E74 (16-px font) and
0x06027ED8 (12-px font) loop over a string of FONT16/FONT12 tile words, calling a glyph routine
(0x06027B64 / 0x06027C20) and stepping X by 16 / 12. Both are replaced by one shared body that:
  - steps X by the glyph width: FONT16 tiles 0x600-0x65F (Latin) use the width table stored in
    FONT16.FON at 0xCC00 (FONT16 is loaded at 0x0021A000 here); every other tile keeps 16 / 12;
  - accepts packed ASCII pairs (0x2020-0x7E7E) like the dialogue VWF, so an 8-word label slot
    holds 16 characters;
  - no runtime clipping: the builder (patch_cfg.py) keeps each label within its original
    Japanese width (length x 16 px), which the texture is guaranteed to hold.
  - the 16-px glyph routine reads FONT16 one row lower (font-base literal 0x0021A000 -> 0x0021A002), so
    glyphs draw one row higher: Latin descenders (g j y) use row 15, which spilled out of the label texture
    into the next label's top row ("Party Panel" got a stray dash from "Auto Mapping"). Row 0 is blank in
    every tile this screen draws, and the last row then reads the next tile's blank row 0.
ABI (unchanged): r4 = string, r5 = word count, r6 = colour, r7 = start X,
  stack: [+0] Y, [+4] layer index, [+8] texture record table.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh2asm import Asm
BASE = 0x06020000
E16, E12, END = 0x06027E74, 0x06027ED8, 0x06027F3C
GLYPH16, GLYPH12 = 0x06027B64, 0x06027C20
FONT_LIT = 0x06027C18                   # GLYPH16's pool: FONT16 base
WTAB = 0x0021A000 + 0x660 * 32          # FONT16 (low RAM) + width table offset
TABLE = 0x0021A000 + 0xD800             # per-tile width table (0 = default)
ASCII_TILE = 0x600

def stub(org, defw, glyph, common):
    a = Asm(org)
    a.ldl('r1', glyph)
    a.op(f'bra {common or org + 4:08X}'); a.op(f'mov #{defw},r0'); a.pool()
    return a

def body1(org, part2, drawadv):
    """Prologue + word loop. Frame after prologue: [0] defw, [4] glyph fn, [8] width scratch,
    [12..43] saved r8-r14/pr, [44] Y, [48] layer, [52] records."""
    a = Asm(org)
    for r in (8, 9, 10, 11, 12, 13, 14): a.op(f'mov.l r{r},@-r15')
    a.ops('''
        sts.l pr,@-r15
        add #-12,r15
        mov.l r0,@r15
        mov.l r1,@(4,r15)
        mov r4,r14
        mov r5,r10
        mov r6,r13
        mov r7,r9
        mov #0,r8
    loop:
        cmp/hs r10,r8
    ''')
    a.op(f'bt {part2:08X}')
    a.ops('''
        mov r8,r0
        add r8,r0
        mov.w @(r0,r14),r4
        extu.w r4,r4
    ''')
    a.ldw('r1', 0x2000)
    a.ops('cmp/hs r1,r4\nbf single\nmov r4,r12\nextu.b r12,r12\nshlr8 r4')
    a.ldw('r1', ASCII_TILE - 0x20)
    a.op(f'bsr {drawadv:08X}'); a.op('add r1,r4')
    a.ops('tst r12,r12\nbt nxt')
    a.ldw('r4', ASCII_TILE - 0x20)
    a.ops('add r12,r4\nsingle:')
    a.op(f'bsr {drawadv:08X}'); a.op('nop')
    a.ops('''
    nxt:
        add #1,r8
        bra loop
        extu.w r8,r8
    ''')
    a.pool()
    return a

def body2(org):
    """Epilogue + drawadv (r4 = tile): draw if it fits the texture, then X += width."""
    a = Asm(org)
    a.op('add #12,r15'); a.op('lds.l @r15+,pr')
    for r in (14, 13, 12, 11, 10, 9): a.op(f'mov.l @r15+,r{r}')
    a.ops('rts\nmov.l @r15+,r8')
    # --- drawadv (r4 = tile): frame with pr pushed: [4] defw [8] fn, [48] Y [52] layer [56] records
    a.label('drawadv')
    a.ops('''
        sts.l pr,@-r15
        mov r4,r11
        mov.l @(56,r15),r2
        mov.l r2,@-r15
        mov.l @(56,r15),r2
        mov.l r2,@-r15
        mov.l @(56,r15),r7
        mov r9,r6
        mov r13,r5
        mov.l @(16,r15),r2
        jsr @r2
        mov r11,r4
        add #8,r15
        mov.l @(4,r15),r2
    ''')
    a.ops('mov r2,r0\ncmp/eq #16,r0\nbf gotw')
    a.ldl('r3', TABLE); a.ops('add r11,r3\nmov.b @r3,r3\ntst r3,r3\nbt gotw\nmov r3,r2')
    a.ops('''
    gotw:
        add r2,r9
        exts.w r9,r9
        lds.l @r15+,pr
        rts
        nop
    ''')
    a.pool()
    return a

def build(cfg_bin):
    d = bytearray(cfg_bin)
    d[E16 - BASE:END - BASE] = bytes(END - E16)
    # layout: stubA @E16, body1 after it (up to E12), stubB @E12, body2 after it (up to END)
    sA = stub(E16, 16, GLYPH16, 0).assemble()
    b1_org = (E16 + len(sA) + 3) & ~3
    sB = stub(E12, 12, GLYPH12, 0).assemble()
    b2_org = (E12 + len(sB) + 3) & ~3
    b2 = body2(b2_org); code2 = b2.assemble(); drawadv = b2.labels['drawadv']
    code1 = body1(b1_org, b2_org, drawadv).assemble()
    sA = stub(E16, 16, GLYPH16, b1_org).assemble(); sB = stub(E12, 12, GLYPH12, b1_org).assemble()
    for org, code, lim in ((E16, sA, b1_org), (b1_org, code1, E12), (E12, sB, b2_org), (b2_org, code2, END)):
        assert org + len(code) <= lim, (hex(org), len(code), lim - org)
        d[org - BASE:org - BASE + len(code)] = code
    lit = FONT_LIT - BASE
    assert d[lit:lit + 4] == bytes.fromhex('0021A000'); d[lit:lit + 4] = bytes.fromhex('0021A002')
    return bytes(d)

if __name__ == '__main__':
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    build(open(os.path.join(root, 'extracted/CFG_SET.BIN'), 'rb').read()); print('fits')
