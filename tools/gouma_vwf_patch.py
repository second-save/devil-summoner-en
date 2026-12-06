#!/usr/bin/env python3
"""Gouma-den fusion screens (EVENT.BIN): proportional English in the 12-px menus and help panels.

On these screens FONT12.FON is loaded over the start of FONT16 in RAM (0x0021A000, tiles < 0x1B0), so the
Latin pair tiles (0x600+) and the per-tile width table survive. Five loops draw SHOPSMP strings one word at a
fixed advance with 0x0603B760 (r4 buffer, r5 stride, r6 X, r7 Y, stack [tile, colour]); their glyph-call pool
entries now point at WRAP entries. WRAP draws a tile like before, or a packed ASCII pair (words 0x2020-0x7E7E)
proportionally (widths from the per-tile table, clipped at the stride) and 3 rows up: its glyphs sit at rows
4-15, FONT12's at 1-10, in buffers ~13 rows tall, so the font base pointer is raised by 6 bytes around the call
(the glyph then ends with the next tile's rows 0-2, blank for every ASCII tile). Then it adds (real advance - fixed
advance) to the loop's X register, which is callee-saved and so still live in the glyph call.
WRAP lives in the per-tile width table's entries for tiles 0x6F3+ (code and table tiles, never drawn as text).
FONT12.FON: its m and n glyphs are swapped (tiles 0x31/0x32) and its g is an s-like shape; fixed here."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from sh2asm import Asm
from combat_vwf_patch import BASE, FONT_LOW
from font_build import ASCII_TILE, TABLE_OFS
GLYPH, FONTPTR = 0x0603B760, 0x06062598   # glyph routine; its font base pointer (FONT16 in RAM)
# glyph-call pool entry, the loop's X register, its fixed advance
LOOPS = [(0x0603BE54, 9, 12),    # 0x0603BDC4 menu labels (96-px buffer)
         (0x0603C4C4, 8, 12),    # 0x0603C410 help / chart text
         (0x0603B9B0, 11, 15),   # 0x0603B852 fusion symbols legend
         (0x0603BBD8, 11, 12),   # 0x0603BA36 chart reading help
         (0x06049384, 8, 15)]    # 0x06049328 fusion search / status strings
WRAP_OFS = 0xDE60                # FONT16 file offset (tile 0x6F3), up to 0xE000
# The dialogue VWF (vwf_patch) draws Victor's header line in the same 12-px mode: its blitter calls go through
# PRE, which raises ASCII tiles 3 rows the same way when the advance variable is 12 (FONT12 mode only).
BLIT, ADV, PRE = 0x0602BCC0, 0x06076754, 0x06026100      # PRE: free part of EVENT's unused zero block
BLIT_LITS = [0x0602BEA4, 0x06026098]                      # vwf_patch region C `draw`, its menu helper

def pre_code():
    a = Asm(PRE)
    a.ldl('r0', ADV); a.ops('mov.w @r0,r0\ncmp/eq #12,r0\nbf plain')
    a.ldw('r0', ASCII_TILE); a.ops('extu.w r4,r1\ncmp/hs r0,r1\nbf plain\nsts.l pr,@-r15')
    a.ldl('r1', FONTPTR); a.ops('mov.l @r1,r0\nadd #6,r0\nmov.l r0,@r1')
    a.ldl('r0', BLIT); a.ops('jsr @r0\nnop')
    a.ldl('r1', FONTPTR); a.ops('mov.l @r1,r0\nadd #-6,r0\nmov.l r0,@r1\nlds.l @r15+,pr\nrts\nnop\nplain:')
    a.ldl('r0', BLIT); a.ops('jmp @r0\nnop')
    a.pool()
    return a

def wrap_code():
    a = Asm(FONT_LOW + WRAP_OFS)
    for k, (_, reg, adv) in enumerate(LOOPS):   # entry k at +16k
        a.ops(f'sts.l pr,@-r15\nbsr common\nmov #{adv},r0\nadd r0,r{reg}\nlds.l @r15+,pr\nrts\nnop\nnop')
    a.label('common')                # r0 fixed advance; stack: entry's pr, then the caller's [tile, colour]
    for r in (8, 9, 10, 11, 12, 13, 14): a.op(f'mov.l r{r},@-r15')
    a.ops('''
        sts.l pr,@-r15
        mov.l r6,@-r15
        mov r0,r14
        mov r4,r8
        mov r5,r9
        mov r6,r10
        mov r7,r11
        mov.l @(40,r15),r12
        mov.l @(44,r15),r13
        extu.w r12,r12
    ''')
    a.ldw('r1', 0x2000); a.ops('cmp/hs r1,r12\nbf tile')
    a.ldw('r1', 0x8000); a.ops('cmp/hs r1,r12\nbt tile')
    a.ops('mov r12,r4\nshlr8 r4\nbsr pair\nnop\nmov r12,r4\nextu.b r4,r4\ntst r4,r4\nbt done\nbsr pair\nnop\nbra done\nnop')
    a.ops('tile:\nmov r12,r4\nmov r11,r7\nbsr draw\nmov r14,r2')   # a tile: never clipped, fixed advance (as the original)
    a.ops('done:\nmov.l @r15+,r1\nmov r10,r0\nsub r1,r0\nsub r14,r0\nlds.l @r15+,pr')
    for r in (14, 13, 12, 11, 10, 9): a.op(f'mov.l @r15+,r{r}')
    a.ops('rts\nmov.l @r15+,r8')
    a.label('pair')                  # r4 = ASCII code -> its tile, width from the table (0 -> fixed)
    a.ldw('r1', ASCII_TILE - 0x20); a.ops('add r1,r4\nmov r14,r2')
    a.ldl('r3', FONT_LOW + TABLE_OFS); a.ops('add r4,r3\nmov.b @r3,r3\nextu.b r3,r3\ntst r3,r3\nbt clip\nmov r3,r2')
    a.ops('clip:\nmov r10,r1\nadd r2,r1\ncmp/hi r9,r1\nbt skip\nsts.l pr,@-r15')
    a.ldl('r3', FONTPTR); a.ops('mov.l @r3,r1\nadd #6,r1\nmov.l r1,@r3\nmov r11,r7\nbsr draw\nnop')   # 3 rows up
    a.ldl('r3', FONTPTR); a.ops('mov.l @r3,r1\nadd #-6,r1\nmov.l r1,@r3\nlds.l @r15+,pr\nrts\nnop')
    a.ops('''
    draw:
        sts.l pr,@-r15
        mov.l r2,@-r15
        mov.l r13,@-r15
        mov.l r4,@-r15
        mov r8,r4
        mov r9,r5
        extu.w r10,r6
    ''')
    a.ldl('r3', GLYPH); a.ops('jsr @r3\nextu.w r7,r7\nadd #8,r15\nmov.l @r15+,r2\nlds.l @r15+,pr\nskip:\nrts\nadd r2,r10')
    a.pool()
    return a

def patch_font(font):
    """The built FONT16 with WRAP in place (the width table there is all zero: entries of non-text tiles)."""
    code = wrap_code().assemble(); end = WRAP_OFS + len(code)
    assert end <= 0xE000 and font[WRAP_OFS:end] == bytes(len(code)), 'width-table tail in use'
    return font[:WRAP_OFS] + code + font[end:]

def build(event):
    d = bytearray(event)
    code = pre_code().assemble(); p = PRE - BASE
    assert d[p:p + len(code)] == bytes(len(code)) and PRE + len(code) <= 0x06026500
    d[p:p + len(code)] = code
    for lit in BLIT_LITS:
        assert d[lit - BASE:lit - BASE + 4] == BLIT.to_bytes(4, 'big'), hex(lit)
        d[lit - BASE:lit - BASE + 4] = PRE.to_bytes(4, 'big')
    for k, (pool, _, _) in enumerate(LOOPS):
        p = pool - BASE; assert d[p:p + 4] == GLYPH.to_bytes(4, 'big'), hex(pool)
        d[p:p + 4] = (FONT_LOW + WRAP_OFS + 16 * k).to_bytes(4, 'big')
    return bytes(d)

G = ['.' * 16] * 4 + [r.ljust(16, '.') for r in ('..####', '.#...#', '.#...#', '..####', '.....#', '.#...#', '..###')] \
    + ['.' * 16] * 5   # FONT12 'g', drawn like its 'q' (rows 4-10) with a closed hook

def build_font12(data):
    d = bytearray(data); m, n = 0x31 * 32, 0x32 * 32
    d[m:m + 32], d[n:n + 32] = data[n:n + 32], data[m:m + 32]
    d[0x2B * 32:0x2C * 32] = b''.join(int(r.replace('.', '0').replace('#', '1'), 2).to_bytes(2, 'big') for r in G)
    return bytes(d)

if __name__ == '__main__':   # preview: gouma_vwf_patch.py out.png (FONT12 a-z before / after)
    from PIL import Image
    src = open(os.path.join(HERE, '..', 'extracted', 'FONT12.FON'), 'rb').read()
    im = Image.new('L', (18 * 26, 40))
    for k, f in enumerate((src, build_font12(src))):
        for i, t in enumerate(range(0x25, 0x3F)):
            for y in range(16):
                row = f[t * 32 + 2 * y] << 8 | f[t * 32 + 2 * y + 1]
                for x in range(16):
                    if row >> (15 - x) & 1: im.putpixel((i * 18 + x, k * 20 + y + 2), 255)
    im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(sys.argv[1]); print(len(wrap_code().assemble()), 'bytes')
