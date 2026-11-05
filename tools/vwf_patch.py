"""Variable-width font patch for the dialogue renderer in EVENT.BIN (loaded at 0x06020000).

Regions rewritten (original code fully replaced, entry points kept):
  A 0602BC4C-0602BCBF  text-char entry (called by the interpreter): stub -> VWF, P variable, width table
  B 0602BCC0-0602BE03  glyph blitter, same ABI as before: r4=tile r5=X r6=Y (now pixel-precise)
  C 0602BE04-0602BEA7  VWF cursor logic (old 0602BE04 advance routine, only called by 0602BC4C)

Text words handled by 0602BC4C:
  0x0001-0x07FF  FONT16 tile, advance = game's advance variable (16, or 12 in FONT12 mode) -> Japanese unchanged
  0x2020-0x7E7E  two ASCII characters (high byte first; low byte 0 = none). Char c uses tile
                 ASCII_TILE + (c - 0x20) and the width from the table below.
Cursor: X is a real pixel position. A negative X (the game resets X to -advance on new line/clear)
means "start of line". P = pending advance (width of the last glyph drawn).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh2asm import Asm

BASE = 0x06020000
ASCII_TILE = 0x600
A, B, C = (0x0602BC4C, 0x0602BCC0), (0x0602BCC0, 0x0602BE04), (0x0602BE04, 0x0602BEA8)
X, W, Y, BOXH = 0x06076E20, 0x06076E24, 0x06076E28, 0x06076E2C
ADV, LINEH = 0x06076754, 0x0607675C
FONTP, BMPP, COLOR, PEND, STATE = 0x06062598, 0x06067C90, 0x060BFC98, 0x060BFD00, 0x06076938
CURWORD, STACKERR, PUSHSTATE = 0x06076BC4, 0x060BE914, 0x0602BEA8
P_VAR = 0x0602BCBC        # u16 pending advance (last 4 bytes of region A)
WTAB_OFS = 0x660 * 32     # width table stored in FONT16.FON (unused tiles 0x660-0x662)
TABLE_OFS = 0xD800        # per-tile width table (2048 bytes, 0 = default advance) in FONT16.FON
PART2 = None

def region_a():
    """Entry at 0602BC4C (r4 = text word): decode single tile / ASCII pair, then continue in part 2."""
    a = Asm(A[0])
    for rr in (8, 9, 10, 11, 12, 13): a.op(f'mov.l r{rr},@-r15')
    a.op('sts.l pr,@-r15')
    a.ops('''
        extu.w r4,r8
        mov #0,r11
        mov #0,r13
    ''')
    a.ldl('r9', PEND); a.op('mov.w r11,@r9')
    a.ldl('r2', FONTP); a.op('mov.l @r2,r2')
    a.ldw('r1', 0x0800); a.ops('cmp/hs r1,r8\nbt pair\nmov r8,r10')
    a.ldl('r0', ADV); a.ops('mov.w @r0,r12\nbra go\nextu.w r12,r12')
    a.label('pair')
    a.ldl('r1', WTAB_OFS - 0x20); a.op('add r1,r2')
    a.ldw('r10', ASCII_TILE - 0x20)
    a.ops('''
        mov r8,r0
        shlr8 r0
        mov.b @(r0,r2),r12
        add r0,r10
        mov r8,r0
        extu.b r0,r0
        tst r0,r0
        bt go
        mov.b @(r0,r2),r13
    ''')
    a.ldw('r11', ASCII_TILE - 0x20)
    a.op('add r0,r11')
    a.label('go')
    a.ldl('r0', PART2); a.ops('jmp @r0\nnop')
    a.pool()
    return a

def region_b():
    """Pixel-precise blitter. r4=tile r5=X(signed) r6=Y. Glyph pixels get COLOR, shadow (+1,+1) gets 1
    only on empty pixels; no shadow on the last line row (LINEH-1) or for glyph column 15 (as original).
    Pixels with x >= W are clipped."""
    a = Asm(B[0])
    for rr in (8, 9, 10, 11, 12, 13, 14): a.op(f'mov.l r{rr},@-r15')
    a.ops('''
        extu.w r4,r4
        shll2 r4
        shll2 r4
        shll r4
    ''')
    a.ldl('r0', FONTP); a.ops('mov.l @r0,r0\nadd r0,r4')
    a.ldl('r0', W); a.ops('mov.w @r0,r7\nextu.w r7,r7')
    a.ldl('r0', BMPP); a.op('mov.l @r0,r8')
    a.ldl('r0', COLOR); a.ops('mov.b @r0,r9\nextu.b r9,r9')
    a.ldw('r0', 0x1111); a.ops('mulu.w r0,r9\nsts macl,r9')
    a.ldl('r0', LINEH); a.ops('mov.w @r0,r11\nextu.w r11,r11\nadd #-1,r11')
    a.ops('''
        exts.w r5,r5
        extu.w r6,r6
        mulu.w r7,r6
        sts macl,r13
        mova masks,r0
        mov r0,r6
        mov #0,r10
    row:
        mov.w @r4+,r12
        shll16 r12
        mov #0,r14
    pix:
        tst r12,r12
        bt rowend
        shll r12
        bf next
        mov r5,r1
        add r14,r1
        cmp/hs r7,r1
        bt next
        mov r13,r2
        add r1,r2
        mov r2,r0
        and #3,r0
        add r0,r0
        mov.w @(r0,r6),r3
        mov r2,r1
        shlr2 r1
        add r1,r1
        add r8,r1
        mov.w @r1,r0
        xor r9,r0
        and r3,r0
        mov.w @r1,r3
        xor r3,r0
        mov.w r0,@r1
        cmp/eq r11,r10
        bt next
        mov r14,r0
        cmp/eq #15,r0
        bt next
        mov r5,r1
        add r14,r1
        add #1,r1
        cmp/hs r7,r1
        bt next
        mov r2,r0
        add r7,r0
        add #1,r0
        mov r0,r2
        and #3,r0
        add r0,r0
        mov.w @(r0,r6),r3
        mov r2,r1
        shlr2 r1
        add r1,r1
        add r8,r1
        mov.w @r1,r0
        tst r3,r0
        bf next
    ''')
    a.ldw('r2', 0x1111)
    a.ops('''
        and r3,r2
        or r2,r0
        mov.w r0,@r1
    next:
        add #1,r14
        mov r14,r0
        cmp/eq #16,r0
        bf pix
    rowend:
        add r7,r13
        add #1,r10
        mov r10,r0
        cmp/eq #16,r0
        bf row
    ''')
    for rr in (14, 13, 12, 11, 10, 9, 8): a.op(f'mov.l @r15+,r{rr}')
    a.ops('rts\nnop')
    a.pool()
    a.align(4); a.label('masks')
    for v in (0xF000, 0x0F00, 0x00F0, 0x000F): a.word(v)
    return a

def region_c(org):
    """Part 2 (placed right after the blitter): cursor, wrap, box-full, draw. r8 word, r9 &PEND,
    r10/r11 tiles (r11=0: single), r12/r13 widths."""
    a = Asm(org)
    a.ldw('r1', 0x0800)
    a.ops('cmp/hs r1,r8\nbt p2\nmov r12,r0\ncmp/eq #16,r0\nbf p2')
    a.ldl('r1', TABLE_OFS)
    a.ops('add r1,r2\nadd r8,r2\nmov.b @r2,r1\ntst r1,r1\nbt p2\nmov r1,r12\np2:')
    # X/W/Y/BOXH are u16 fields addressed off r3 = lowest of them (EVENT: X,W,Y,BOXH = +0,+4,+8,+12)
    XB = min(X, W, Y, BOXH); dX, dW, dY, dB = X - XB, W - XB, Y - XB, BOXH - XB
    rx = '@r3' if dX == 0 else f'@({dX},r3)'
    a.ldl('r3', XB)
    a.ops(f'''
        mov.w {rx},r0
        cmp/pz r0
        bt havex
        bra xok
        mov #0,r0
    havex:
    ''')
    a.ldl('r1', P_VAR); a.ops('mov.w @r1,r1\nadd r1,r0')
    a.ops(f'''
    xok:
        mov r0,r4
        add r12,r0
        add r13,r0
        mov r0,r1
        mov.w @({dW},r3),r0
        cmp/hi r0,r1
        bf/s fits
        mov r4,r0
    ''')
    a.ldl('r7', LINEH)
    a.ops(f'''
        mov.w @r7,r2
        mov.w @({dY},r3),r0
        add r2,r0
        mov.w r0,@({dY},r3)
        mov r0,r4
        mov.w @({dB},r3),r0
        cmp/ge r0,r4
        bf/s fits
        mov #0,r0
        mov.w r0,{rx}
        mov r4,r0
        sub r2,r0
        mov.w r0,@({dY},r3)
    ''')
    a.ldl('r1', STATE); a.ldw('r2', 0x7FFF)
    a.ops('mov.w @r1,r0\nand r2,r0\ncmp/eq #1,r0\nmovt r1')
    a.ldw('r0', 0x8004)
    a.ops('add r1,r0\nmov.w r0,@r9')
    a.ldl('r0', PUSHSTATE)
    a.ops('jsr @r0\nnop\ntst r0,r0\nbf perr\nmov.w @r9,r1')
    a.ldl('r0', CURWORD)
    a.ops('bra done\nmov.w r1,@r0\nperr:\nmov #-1,r1')
    a.ldl('r0', STACKERR)
    a.ops('bra done\nmov.w r1,@r0')
    a.ops(f'''
    fits:
        mov.w r0,{rx}
        mov r0,r5
        bsr draw
        mov r10,r4
        tst r11,r11
        bt/s last
        mov r12,r0
    ''')
    a.ldl('r3', X)
    a.ops('''
        mov.w @r3,r5
        add r12,r5
        mov.w r5,@r3
        bsr draw
        mov r11,r4
        mov r13,r0
    last:
    ''')
    a.ldl('r1', P_VAR); a.op('mov.w r0,@r1')
    a.label('done')
    a.op('lds.l @r15+,pr')
    for rr in (13, 12, 11, 10, 9, 8): a.op(f'mov.l @r15+,r{rr}')
    a.ops('rts\nnop')
    a.label('draw')   # r4 tile, r5 X: tail-call the blitter with Y
    a.ldl('r1', Y); a.ops('mov.w @r1,r6\nextu.w r6,r6')
    a.ldl('r1', B[0]); a.ops('jmp @r1\nnop')
    a.pool()
    return a

def layout():
    blit = region_b().assemble()
    part2_org = (B[0] + len(blit) + 3) & ~3
    return blit, part2_org

def build(event_bin, font_bin, widths):
    """Return (patched EVENT.BIN, patched FONT16.FON with the width table). widths: 96 ints (ASCII 0x20-0x7F)."""
    global PART2
    blit, PART2 = layout()
    d = bytearray(event_bin)
    def put(org, code, limit):
        assert org + len(code) <= limit, (hex(org), len(code), hex(limit - org))
        d[org - BASE:org - BASE + len(code)] = code
    d[A[0] - BASE:C[1] - BASE] = bytes(C[1] - A[0])          # wipe old code A..C
    put(A[0], region_a().assemble(), P_VAR)
    put(B[0], blit, PART2)
    put(PART2, region_c(PART2).assemble(), C[1])
    f = bytearray(font_bin)
    assert len(widths) == 96
    f[WTAB_OFS:WTAB_OFS + 96] = bytes(widths)
    return bytes(d), bytes(f)

if __name__ == '__main__':
    blit, PART2 = layout()
    print(f'part1 {len(region_a().assemble())} / {P_VAR - A[0]}  blitter {len(blit)}  '
          f'part2 {len(region_c(PART2).assemble())} / {C[1] - PART2}')


# ---- direct-blitter text loops in EVENT.BIN (menus / choices / messages drawn outside the interpreter) ----
# Helper at 0x06026000 (inside the unreferenced zero block at the start of EVENT.BIN):
#   r4 = text word, r5 = X, r6 = Y  ->  draws a tile or a packed ASCII pair via the blitter,
#   returns r0 = advance (single tile: game advance, or table width in the 16-px FONT16 mode; pair: both widths).
MENU_HELPER = 0x06026000
MENU_PATCHES = [  # (literal address holding 0x0602BCC0, instruction address, old opcode, new opcode)
    (0x0602F03C, 0x0602F022, 0x7910, 0x390C),   # message loop: add #16,r9  -> add r0,r9
    (0x06030C08, 0x06030BE2, 0x6111, 0x6103),   # name loop:    mov.w @r1,r1 -> mov r0,r1
    (0x06030D20, 0x06030CD2, 0x61B1, 0x6103),   # menu loop:    mov.w @r11,r1 -> mov r0,r1
]
def menu_helper():
    a = Asm(MENU_HELPER)
    a.op('sts.l pr,@-r15')
    for r in (8, 9, 10, 11): a.op(f'mov.l r{r},@-r15')
    a.ops('extu.w r4,r8\nmov r5,r9\nmov r6,r10\nmov #0,r11')
    a.ldw('r1', 0x2000); a.ops('cmp/hs r1,r8\nbt pair\nmov r8,r4\nmov r9,r5')
    a.ldl('r0', B[0]); a.ops('jsr @r0\nmov r10,r6')
    a.ldl('r1', ADV); a.ops('mov.w @r1,r11\nextu.w r11,r11\nmov r11,r0\ncmp/eq #16,r0\nbf ret')
    a.ldl('r1', FONTP); a.op('mov.l @r1,r1'); a.ldl('r2', TABLE_OFS)
    a.ops('add r2,r1\nadd r8,r1\nmov.b @r1,r1\nextu.b r1,r1\ntst r1,r1\nbt ret\nbra ret\nmov r1,r11')
    a.ops('pair:\nmov r8,r4\nshlr8 r4')
    a.ldw('r1', ASCII_TILE - 0x20); a.ops('bsr one\nadd r1,r4\nmov r8,r4\nextu.b r4,r4\ntst r4,r4\nbt ret')
    a.ldw('r1', ASCII_TILE - 0x20); a.ops('bsr one\nadd r1,r4\nret:\nmov r11,r0')
    for r in (11, 10, 9, 8): a.op(f'mov.l @r15+,r{r}')
    a.ops('lds.l @r15+,pr\nrts\nnop')
    a.label('one')   # r4 tile drawn at X + r11, r11 += width
    a.ops('sts.l pr,@-r15\nmov.l r4,@-r15\nmov r9,r5\nadd r11,r5')
    a.ldl('r0', B[0]); a.ops('jsr @r0\nmov r10,r6\nmov.l @r15+,r1')
    a.ldl('r2', FONTP); a.op('mov.l @r2,r2'); a.ldl('r3', TABLE_OFS)
    a.ops('add r3,r2\nadd r1,r2\nmov.b @r2,r2\nextu.b r2,r2\nadd r2,r11\nlds.l @r15+,pr\nrts\nnop')
    a.pool()
    return a

_build_core = build
def build(event_bin, font_bin, widths):
    d, f = _build_core(event_bin, font_bin, widths)
    d = bytearray(d)
    code = menu_helper().assemble()
    o = MENU_HELPER - BASE
    assert len(code) <= 0x500 and not any(d[o:o + len(code)]), 'helper area not free'
    d[o:o + len(code)] = code
    import struct as _s
    for lit, ins, old, new in MENU_PATCHES:
        assert _s.unpack_from('>I', d, lit - BASE)[0] == B[0], hex(lit)
        assert _s.unpack_from('>H', d, ins - BASE)[0] == old, hex(ins)
        _s.pack_into('>I', d, lit - BASE, MENU_HELPER)
        _s.pack_into('>H', d, ins - BASE, new)
    return bytes(d), f
