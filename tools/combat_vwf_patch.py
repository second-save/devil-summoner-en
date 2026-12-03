"""VWF for demon conversation text in battle (COMBAT.BIN, loaded at 0x06020000).

Layout engine (0x06051ECC...) stores text words in a 3 x 20 word grid at 0x06073FDC (42 bytes/line)
with a colour byte per cell at 0x0607405A. 0x06051A08 redraws the grid into a 4bpp 320x48 buffer
(*0x060721DC, 160 bytes/row), calling 0x060518EC(r4 tile, r5 X, r6 Y, r7 colour, stack: shadow colour)
for each cell with X = column * 16.

Patch (0x060518EC-0x06051A93 rewritten; the glyph routine is only called from the grid loop):
  * 0x060518EC glyph blitter, compact rewrite (same pixels), plus helper `one` (draw one tile at the
    running X, then X += width: Latin tiles 0x600-0x65F use the width table at font + 0xCC00,
    everything else 16, so Japanese is unchanged).
  * 0x06051A08 grid redraw (same entry): words < 0x2000 are tiles, 0x2020-0x7E7E are two ASCII
    characters (tile 0x600 + c - 0x20).
Lines hold 20 words = up to 40 Latin characters (the wrapper enforces this and 318 px)."""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh2asm import Asm
BASE = 0x06020000
GLYPH, GRID, GRID_END = 0x060518EC, 0x06051A08, 0x06051A94
CLEAR, GRIDBUF, ATTR = 0x060515B4, 0x06073FDC, 0x0607405A
BUF_P, FONT_P = 0x060721DC, 0x060721E0
ASCII_TILE, WTAB_OFS = 0x600, 0x660 * 32
TABLE_OFS = 0xD800   # per-tile width table in FONT16 (0 = default 16)

def code():
    a = Asm(GLYPH)
    # ---- drawglyph: r4 tile r5 X r6 Y r7 colour, [sp] shadow colour --------------------------
    for r in (8, 9, 10, 11, 12, 13, 14): a.op(f'mov.l r{r},@-r15')
    a.op('sts.l pr,@-r15')
    a.op('mov.l @(32,r15),r13')
    a.ldl('r0', FONT_P)
    a.ops('''
        mov.l @r0,r0
        extu.w r4,r4
        shll2 r4
        shll2 r4
        shll r4
        add r0,r4
    ''')
    a.ldl('r0', BUF_P)
    a.ops('''
        mov.l @r0,r8
        mov #-96,r9
        extu.b r9,r9
        extu.w r6,r6
        mulu.w r9,r6
        sts macl,r0
        add r0,r8
        exts.w r5,r5
        mov #0,r10
    row:
        mov.b @r4+,r12
        extu.b r12,r12
        shll8 r12
        mov.b @r4+,r0
        extu.b r0,r0
        or r0,r12
        shll16 r12
        mov #0,r14
    pix:
        tst r12,r12
        bt rowend
        shll r12
        bf next
        mov r5,r1
        add r14,r1
        mov r7,r2
        bsr plot
        mov r8,r3
        mov r10,r0
        cmp/eq #15,r0
        bt next
        mov r14,r0
        cmp/eq #15,r0
        bt next
        mov r5,r1
        add r14,r1
        add #1,r1
        mov r13,r2
        mov r8,r3
        bsr plot
        add r9,r3
    next:
        add #1,r14
        mov r14,r0
        cmp/eq #16,r0
        bf pix
    rowend:
        add r9,r8
        add #1,r10
        mov r10,r0
        cmp/eq #16,r0
        bf row
    ''')
    a.op('lds.l @r15+,pr')
    for r in (14, 13, 12, 11, 10, 9): a.op(f'mov.l @r15+,r{r}')
    a.ops('''
        rts
        mov.l @r15+,r8
    plot:
        mov r1,r0
        shar r0
        add r0,r3
        mov.b @r3,r11
        mov r1,r0
        tst #1,r0
        bf odd
        mov #15,r0
        and r0,r11
        shll2 r2
        shll2 r2
        or r2,r11
        rts
        mov.b r11,@r3
    odd:
        mov #-16,r0
        and r0,r11
        or r2,r11
        rts
        mov.b r11,@r3
    ''')
    # ---- one: r4 = tile; draws at (r9, r12) with colour attr[r8] (r11 = attr row), r9 += width ----
    a.label('one')
    a.ops('''
        sts.l pr,@-r15
        mov.l r4,@-r15
        mov r8,r0
        mov.b @(r0,r11),r7
        extu.b r7,r7
        mov r7,r1
        add #1,r1
        mov.l r1,@-r15
        mov r9,r5
        bsr 060518EC
        mov r12,r6
        add #4,r15
        mov.l @r15+,r1
        mov #16,r2
    ''')
    a.ldl('r3', FONT_P); a.ldl('r0', TABLE_OFS)
    a.ops('mov.l @r3,r3\nadd r0,r3\nadd r1,r3\nmov.b @r3,r3\ntst r3,r3\nbt w\nmov r3,r2\nw:\nadd r2,r9\nlds.l @r15+,pr\nrts\nnop')
    a.pool()
    return a

def grid(one_addr):
    """Replacement for 0x06051A08: clear buffer, draw the 3 x 20 word grid with VWF."""
    a = Asm(GRID)
    for r in (8, 9, 10, 11, 12, 13, 14): a.op(f'mov.l r{r},@-r15')
    a.op('sts.l pr,@-r15')
    a.ldl('r0', CLEAR); a.ops('jsr @r0\nmov #0,r13')
    a.ldl('r10', GRIDBUF); a.ldl('r11', ATTR)
    a.ops('mov #0,r12\nline:\nmov #0,r8\nmov #0,r9\ncell:\nmov r8,r0\nadd r8,r0\nmov.w @(r0,r10),r14')
    a.ldw('r1', 0x8000)
    a.ops('cmp/eq r1,r14\nbt lineend\nextu.w r14,r14')
    a.ldw('r1', 0x2000)
    a.ops('cmp/hs r1,r14\nbf/s single\nmov r14,r4\nshlr8 r4')
    a.ldw('r1', ASCII_TILE - 0x20)
    a.op(f'bsr {one_addr:08X}'); a.op('add r1,r4')
    a.ops('mov r14,r4\nextu.b r4,r4\ntst r4,r4\nbt nextcell')
    a.ldw('r1', ASCII_TILE - 0x20)
    a.ops('add r1,r4\nsingle:')
    a.op(f'bsr {one_addr:08X}'); a.op('nop')
    a.ops('''
    nextcell:
        add #1,r8
        mov r8,r0
        cmp/eq #20,r0
        bf cell
    lineend:
        add #16,r12
        add #21,r11
        add #42,r10
        add #1,r13
        mov r13,r0
        cmp/eq #3,r0
        bf line
        lds.l @r15+,pr
    ''')
    for r in (14, 13, 12, 11, 10, 9): a.op(f'mov.l @r15+,r{r}')
    a.ops('rts\nmov.l @r15+,r8')
    a.pool()
    return a

def build(combat_bin):
    d = bytearray(combat_bin)
    a = code(); c1 = a.assemble()
    c2 = grid(a.labels['one']).assemble()
    assert GLYPH + len(c1) <= GRID, ('glyph+one', len(c1), GRID - GLYPH)
    assert GRID + len(c2) <= GRID_END, ('grid', len(c2), GRID_END - GRID)
    d[GLYPH - BASE:GRID_END - BASE] = bytes(GRID_END - GLYPH)
    d[GLYPH - BASE:GLYPH - BASE + len(c1)] = c1
    d[GRID - BASE:GRID - BASE + len(c2)] = c2
    return bytes(d)

if __name__ == '__main__':
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    a = code(); c = a.assemble(); g = grid(a.labels['one']).assemble()
    print(f'glyph+one {len(c)} / {GRID - GLYPH}, grid {len(g)} / {GRID_END - GRID}')
    build(open(os.path.join(root, 'extracted/COMBAT.BIN'), 'rb').read())

# =====================================================================================================
# Battle description window (item / spell descriptions, battle help): 0x06047930, blitter 0x060470F8
# =====================================================================================================
BLIT, BLIT_END = 0x060470F8, 0x06047214
DESC, DESC_END = 0x06047930, 0x06047A84
FONT_LOW = 0x0021A000

def blitter(org=None):
    """Pixel-precise replacement for 0x060470F8. r4 bitmap (row 0), r5 W (px), r6 X (px), r7 tile,
    [sp] colour. 4bpp words, glyph pixels = colour, shadow (+1,+1) = 1 on empty pixels (no shadow on
    row 15 / column 15, as the original). Returns r0 = advance width of the tile."""
    a = Asm(org or BLIT)
    for r in (8, 9, 10, 11, 12, 13, 14): a.op(f'mov.l r{r},@-r15')
    a.ops('''
        mov.l @(28,r15),r9
        extu.w r9,r9
        mov r4,r8
        mov r5,r11
        extu.w r11,r11
        mov r6,r5
        exts.w r5,r5
        mov r7,r4
        extu.w r4,r4
        mov r4,r13
        shll2 r4
        shll2 r4
        shll r4
    ''')
    a.ldl('r0', FONT_LOW); a.op('add r0,r4')
    a.ldw('r0', 0x1111); a.ops('mulu.w r0,r9\nsts macl,r9')
    a.ops('''
        mova masks,r0
        mov r0,r6
        mov r11,r7
        mov #0,r10
        mov #0,r12
        mov.l r13,@-r15
        mov #0,r13
    row:
        mov.b @r4+,r12
        extu.b r12,r12
        shll8 r12
        mov.b @r4+,r0
        extu.b r0,r0
        or r0,r12
        shll16 r12
        mov #0,r14
    pix:
        tst r12,r12
        bt rowend
        shll r12
        bf next
        mov r5,r1
        add r14,r1
        mov r13,r2
        add r1,r2
        mov r2,r0
        and #3,r0
        add r0,r0
        mov.w @(r0,r6),r3
        mov r2,r1
        shar r1
        shar r1
        add r1,r1
        add r8,r1
        mov.w @r1,r0
        xor r9,r0
        and r3,r0
        mov.w @r1,r3
        xor r3,r0
        mov.w r0,@r1
        mov r10,r0
        cmp/eq #15,r0
        bt next
        mov r14,r0
        cmp/eq #15,r0
        bt next
        mov r2,r0
        add r7,r0
        add #1,r0
        mov r0,r2
        and #3,r0
        add r0,r0
        mov.w @(r0,r6),r3
        mov r2,r1
        shar r1
        shar r1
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
        mov.l @r15+,r1
        mov #16,r0
    ''')
    a.ldl('r3', FONT_LOW + TABLE_OFS); a.ops('add r1,r3\nmov.b @r3,r3\ntst r3,r3\nbt bw\nmov r3,r0')
    a.label('bw')
    for r in (14, 13, 12, 11, 10, 9): a.op(f'mov.l @r15+,r{r}')
    a.ops('rts\nmov.l @r15+,r8')
    a.pool()
    a.align(4); a.label('masks')
    for v in (0xF000, 0x0F00, 0x00F0, 0x000F): a.word(v)
    return a

COMBAT_DESC = dict(org=DESC, tsel=0x0606F1CC, ttab=0x0606F1D0, clear=0x06061870, blit=BLIT,
                   item_mode=7, spell_mode=8, other=('table', 0x0606F1AC, 0x00204400, 44))
def desc(c=COMBAT_DESC):
    """Replacement for the description window (r4 mode, r5 index): clear the window, pick the string
    (item / spell description, or help text), draw it with VWF (8001 = second line)."""
    a = Asm(c['org'])
    for r in (8, 9, 10, 11, 12, 13, 14): a.op(f'mov.l r{r},@-r15')
    a.ops('sts.l pr,@-r15\nmov r5,r12\nmov r4,r13' if c.get('index_first') else 'sts.l pr,@-r15\nmov r4,r12\nmov r5,r13')
    a.ldl('r1', c['tsel']); a.ops('mov.l @r1,r1\nmov.b @r1,r0\nextu.b r0,r0')
    a.ldl('r1', c['ttab']); a.ops('mov.b @(r0,r1),r0\nextu.b r0,r0\nshll8 r0\nshll2 r0\nshll r0')
    a.ldl('r14', 0x25E60000); a.op('add r0,r14')
    a.ldw('r9', 0x800); a.ops('add r14,r9\nmov #56,r8\nclr:')
    a.ldl('r1', c['clear']); a.op('mov #0,r5'); a.ldw('r6', 0xB0)
    a.ops('jsr @r1\nmov r9,r4')
    a.ldw('r1', 0x100); a.ops('add r1,r9\ndt r8\nbf clr')
    a.ops(f"mov r12,r0\ncmp/eq #{c['item_mode']},r0\nbf m8")
    a.ldl('r11', 0x00228BA0); a.ops(f"bra sel96\nnop\nm8:\ncmp/eq #{c['spell_mode']},r0\nbf mo")
    a.ldl('r11', 0x0022F740)
    a.ops('sel96:\nmov #96,r1\nmulu.w r1,r13\nsts macl,r1\nadd r1,r11\nbra go\nadd #12,r11\nmo:')
    kind = c['other']
    if kind[0] == 'table':     # COMBAT: base + size * byte[ptrtab[mode]][index]
        _, ptrtab, base, size = kind
        a.op('shll2 r0'); a.ldl('r1', ptrtab)
        a.ops(f'mov.l @(r0,r1),r0\nmov.b @(r0,r13),r1\nextu.b r1,r1\nmov #{size},r2\nmulu.w r2,r1\nsts macl,r1')
        a.ldl('r11', base)
    else:                      # NORMCOM: mode 3 -> other routine; else base + size * index
        _, m3mode, m3fn, base, size = kind
        a.ops(f'cmp/eq #{m3mode},r0\nbf mh')
        a.ldl('r1', m3fn); a.ops('jsr @r1\nnop\nbra end\nnop\nmh:')
        a.ops(f'mov #{size},r1\nmulu.w r1,r13\nsts macl,r1')
        a.ldl('r11', base)
    a.ops('''
        add r1,r11
    go:
        mov #2,r10
        mov #16,r9
        mov #0,r8
    loop:
        mov r10,r13
        shll8 r13
        shll2 r13
        shll r13
        add r14,r13
        mov r8,r0
        add r8,r0
        mov.w @(r0,r11),r12
    ''')
    a.ldw('r1', 0x8000); a.ops('cmp/eq r1,r12\nbt end')
    a.ldw('r1', 0x8001); a.ops('cmp/eq r1,r12\nbf notnl\nmov #4,r10\nbra next\nmov #16,r9\nnotnl:\nextu.w r12,r12')
    a.ldw('r1', 0x2000); a.ops('cmp/hs r1,r12\nbf/s single\nmov r12,r7\nshlr8 r7')
    a.ldw('r1', ASCII_TILE - 0x20); a.ops('bsr draw\nadd r1,r7\nmov r12,r7\nextu.b r7,r7\ntst r7,r7\nbt next')
    a.ldw('r1', ASCII_TILE - 0x20); a.ops('add r1,r7\nsingle:\nbsr draw\nnop')
    a.ops('''
    next:
        add #1,r8
        mov r8,r0
        cmp/eq #42,r0
        bf loop
    end:
        lds.l @r15+,pr
    ''')
    for r in (14, 13, 12, 11, 10, 9): a.op(f'mov.l @r15+,r{r}')
    a.ops('rts\nmov.l @r15+,r8')
    a.label('draw')   # r7 tile at (r9, row r13)
    a.ops('sts.l pr,@-r15\nmov #2,r0\nmov.l r0,@-r15\nmov r13,r4\nmov r9,r6')
    a.ldw('r5', 0x200); a.ldl('r1', c['blit'])
    a.ops('jsr @r1\nnop\nadd #4,r15\nadd r0,r9\nlds.l @r15+,pr\nrts\nnop')
    a.pool()
    return a

_build_talk = build
def build(combat_bin):
    d = bytearray(_build_talk(combat_bin))
    d = bytearray(apply_stub(bytes(d), 'COMBAT'))
    for org, end, mk in ((BLIT, BLIT_END, blitter), (DESC, DESC_END, desc)):
        c = mk().assemble()
        assert org + len(c) <= end, (hex(org), len(c), end - org)
        d[org - BASE:end - BASE] = c + bytes(end - org - len(c))
    reward_labels(d)
    return bytes(d)

# ---- battle results window labels -------------------------------------------------------------------
# 0x0604EB14 builds "EXP" "ITEM" "ませき" "ほうぎょく" byte by byte in a stack buffer (8x8 HUD font codes) and
# draws [0..2], [4..7], [8..10], [12..16]. Bytes 8..19 are free for the last two, so "Stone" at 8 (loop
# bound 3 -> 5 chars) and "Jewel" at 13; the fill code is rewritten as mov #c,r0 / mov.b r0,@(k,r15).
REWARD_FILL, REWARD_FILL_END = 0x0604EB28, 0x0604EB9A
REWARD_LOOP1, REWARD_PTR2 = 0x0604EE04, 0x0604EE4C
REWARD_TEXT = {0: 'EXP', 4: 'ITEM', 8: 'Stone', 13: 'Jewel'}

def reward_labels(d):
    from font_build import name_tile
    o = REWARD_FILL - BASE
    assert d[o:o + 4] == b'\xe3\x0f\x2f\x30' and d[REWARD_LOOP1 - BASE:REWARD_LOOP1 - BASE + 8] == bytes.fromhex('6193 7101 691C 3986')
    assert d[REWARD_PTR2 - BASE:REWARD_PTR2 - BASE + 2] == b'\x71\x0c'
    a = Asm(REWARD_FILL); hi = False
    for k0, s in REWARD_TEXT.items():
        for i, ch in enumerate(s):
            k = k0 + i
            if k >= 16 and not hi: a.ops('mov r15,r2\nadd #16,r2'); hi = True
            a.ops(f'mov #{name_tile(ch)},r0\nmov.b r0,@({k - 16},r2)' if k >= 16 else f'mov #{name_tile(ch)},r0\nmov.b r0,@({k},r15)')
    c = a.assemble(); n = REWARD_FILL_END - REWARD_FILL; assert len(c) <= n, len(c)
    d[o:o + n] = c + bytes.fromhex('0009') * ((n - len(c)) // 2)
    loop = Asm(REWARD_LOOP1); loop.ops(f'add #1,r9\nmov r9,r0\ncmp/eq #{len(REWARD_TEXT[8])},r0\nnop')
    d[REWARD_LOOP1 - BASE:REWARD_LOOP1 - BASE + 8] = loop.assemble()
    d[REWARD_PTR2 - BASE + 1] = 13
    assert len(REWARD_TEXT[13]) == 5   # second loop bound (r9 <= 4) unchanged

# ---- NORMCOM.BIN (field menus): same description window + blitter copies ----------------------------
N_BLIT, N_BLIT_END = 0x06027F30, 0x06028044
N_DESC, N_DESC_END = 0x0602EA40, 0x0602EB94
NORMCOM_DESC = dict(org=N_DESC, tsel=0x0603F628, ttab=0x0603F62C, clear=0x0603DC64, blit=N_BLIT,
                    index_first=True, item_mode=2, spell_mode=1, other=('mode3', 3, 0x0602EBE4, 0x00204800, 84))
def build_normcom(normcom_bin):
    d = bytearray(apply_stub(normcom_bin, 'NORMCOM'))
    for org, end, code in ((N_BLIT, N_BLIT_END, blitter(N_BLIT).assemble()),
                           (N_DESC, N_DESC_END, desc(NORMCOM_DESC).assemble())):
        assert org + len(code) <= end, (hex(org), len(code), end - org)
        d[org - BASE:end - BASE] = code + bytes(end - org - len(code))
    return bytes(d)

if __name__ == '__main__':
    for org, end, mk in ((BLIT, BLIT_END, blitter), (DESC, DESC_END, desc)):
        print(f'{org:08X}: {len(mk().assemble())} / {end - org}')
    print(f'NORMCOM blit {len(blitter(N_BLIT).assemble())} / {N_BLIT_END - N_BLIT}, desc {len(desc(NORMCOM_DESC).assemble())} / {N_DESC_END - N_DESC}')


# ---- VWF column wrapper (replaces "draw tile at column" 0x06027B80 / 0x06046D48) ---------------------
# Code lives in unused FONT16 tiles (FONT16.FON is resident at 0x0021A000 in these overlays).
WRAP_STUBS = {'NORMCOM': (0x06027B80, N_BLIT, 0x670), 'COMBAT': (0x06046D48, BLIT, 0x690)}
def wrapper(org, blit):
    """r4 bitmap pos, r5 W, r6 column, r7 word, [sp] colour. Fixed position F = r4*2 + r6*16 (nibbles).
    4 tracking slots: if F == slot.lastF + 16 the call continues that string and is shifted by the slot's
    accumulated (width - 16) delta; otherwise a slot is recycled (round robin) with delta 0. This keeps
    interleaved strings (e.g. typewriter battle text + menus) independent. Words: tile or ASCII pair."""
    a = Asm(org)
    a.ops('sts.l pr,@-r15')
    for r in (8, 9, 10, 11, 12): a.op(f'mov.l r{r},@-r15')
    a.ops('''
        mov r4,r8
        mov r5,r9
        mov r7,r11
        extu.w r11,r11
        extu.w r6,r10
        shll2 r10
        shll2 r10
        mov r8,r2
        add r2,r2
        add r10,r2
        mova state,r0
        mov r0,r3
        mov #4,r1
    find:
        mov.l @r3,r0
        add #16,r0
        cmp/eq r0,r2
        bt found
        add #8,r3
        dt r1
        bf find
        mova state,r0
        mov r0,r3
        mov.l @(32,r3),r0
        add #1,r0
        and #3,r0
        mov.l r0,@(32,r3)
        shll2 r0
        shll r0
        add r0,r3
        mov #0,r0
        mov.l r0,@(4,r3)
    found:
        mov.l r2,@r3
        mov.l @(4,r3),r1
        add r1,r10
        mov r10,r12
        mov.l r3,@-r15
    ''')
    a.ldw('r1', 0x2000); a.ops('cmp/hs r1,r11\nbf/s single\nmov r11,r7\nshlr8 r7')
    a.ldw('r1', ASCII_TILE - 0x20); a.ops('bsr dr\nadd r1,r7\nmov r11,r7\nextu.b r7,r7\ntst r7,r7\nbt done')
    a.ldw('r1', ASCII_TILE - 0x20); a.ops('add r1,r7\nsingle:\nbsr dr\nnop')
    a.ops('''
    done:
        mov.l @r15+,r3
        mov.l @(4,r3),r1
        add r10,r1
        sub r12,r1
        add #-16,r1
        mov.l r1,@(4,r3)
    ''')
    for r in (12, 11, 10, 9, 8): a.op(f'mov.l @r15+,r{r}')
    a.ops('lds.l @r15+,pr\nrts\nnop')
    a.label('dr')
    a.ops('sts.l pr,@-r15\nmov.l @(32,r15),r0\nmov.l r0,@-r15\nmov r8,r4\nmov r9,r5\nmov r10,r6')
    a.ldl('r1', blit); a.ops('jsr @r1\nnop\nadd #4,r15\nadd r0,r10\nlds.l @r15+,pr\nrts\nnop')
    a.pool()
    a.align(4); a.label('state')
    for _ in range(9): a.long(0)   # 4 slots (lastF, delta) + round-robin index
    return a

def stub(org, target):
    a = Asm(org); a.ldl('r0', target); a.ops('jmp @r0\nnop'); a.pool()
    return a.assemble()

def font_blobs():
    """(FONT16 file offset, code) pairs to embed in FONT16.FON."""
    out = []
    for name, (site, blit, tile) in WRAP_STUBS.items():
        code = wrapper(FONT_LOW + tile * 32, blit).assemble()
        assert len(code) <= 0x200, len(code)
        out.append((tile * 32, code))
    return out

def apply_stub(binary, which):
    site, blit, tile = WRAP_STUBS[which]
    d = bytearray(binary); st = stub(site, FONT_LOW + tile * 32)
    d[site - BASE:site - BASE + len(st)] = st
    return bytes(d)

# ---- NORMCOM sprite-texture strings: 0x060391E4 (r4 words, r5 count, r6 colour, r7 X,
#      stack [Y, layer, records]); glyph routine 0x06038BA8 (r4 tile, r5 colour, r6 X, r7 Y, stack [layer, records])
N_TEXSTR, N_TEXGLYPH, N_TEXSTR_TILE = 0x060391E4, 0x06038BA8, 0x6B0
def tex_string(org, glyph):
    a = Asm(org)
    for r in (8, 9, 10, 11, 12, 13, 14): a.op(f'mov.l r{r},@-r15')
    a.ops('''
        sts.l pr,@-r15
        mov r4,r14
        mov r5,r10
        mov r6,r13
        mov r7,r9
        mov #0,r8
    loop:
        cmp/hs r10,r8
        bt end
        mov r8,r0
        add r8,r0
        mov.w @(r0,r14),r12
    ''')
    a.ldw('r1', 0x8000); a.ops('cmp/eq r1,r12\nbt end\nextu.w r12,r12')
    a.ldw('r1', 0x2000); a.ops('cmp/hs r1,r12\nbf/s single\nmov r12,r4\nshlr8 r4')
    a.ldw('r1', ASCII_TILE - 0x20); a.ops('bsr one\nadd r1,r4\nmov r12,r4\nextu.b r4,r4\ntst r4,r4\nbt next')
    a.ldw('r1', ASCII_TILE - 0x20); a.ops('add r1,r4\nsingle:\nbsr one\nnop\nnext:\nadd #1,r8\nbra loop\nnop\nend:\nlds.l @r15+,pr')
    for r in (14, 13, 12, 11, 10, 9): a.op(f'mov.l @r15+,r{r}')
    a.ops('rts\nmov.l @r15+,r8')
    a.label('one')   # r4 tile at X r9
    a.ops('''
        sts.l pr,@-r15
        mov r4,r11
        mov.l @(44,r15),r2
        mov.l r2,@-r15
        mov.l @(44,r15),r2
        mov.l r2,@-r15
        mov.l @(44,r15),r7
        mov r9,r6
        mov r13,r5
    ''')
    a.ldl('r2', glyph); a.ops('jsr @r2\nmov r11,r4\nadd #8,r15\nmov #16,r2')
    a.ldl('r3', FONT_LOW + TABLE_OFS); a.ops('add r11,r3\nmov.b @r3,r3\ntst r3,r3\nbt w\nmov r3,r2\nw:\nadd r2,r9\nexts.w r9,r9\nlds.l @r15+,pr\nrts\nnop')
    a.pool()
    return a

# DA_3D (3D mode) and EVENT (field analyze) hold identical copies with their own glyph routines
D_TEXSTR, D_TEXGLYPH, D_TEXSTR_TILE = 0x0602B50C, 0x0602AED0, 0x720
E_TEXSTR, E_TEXGLYPH, E_TEXSTR_TILE = 0x060517C4, 0x06051188, 0x728
_font_blobs_base = font_blobs
def font_blobs():
    out = _font_blobs_base()
    code = tex_string(FONT_LOW + N_TEXSTR_TILE * 32, N_TEXGLYPH).assemble()
    assert len(code) <= 0x100   # 0x6C0 starts the width table
    dcode = tex_string(FONT_LOW + D_TEXSTR_TILE * 32, D_TEXGLYPH).assemble()
    ecode = tex_string(FONT_LOW + E_TEXSTR_TILE * 32, E_TEXGLYPH).assemble()
    assert len(dcode) <= (E_TEXSTR_TILE - D_TEXSTR_TILE) * 32 and len(ecode) <= (0x74E - E_TEXSTR_TILE) * 32
    return out + [(N_TEXSTR_TILE * 32, code), (D_TEXSTR_TILE * 32, dcode), (E_TEXSTR_TILE * 32, ecode)]

def tex_stub(binary, site, tile):
    d = bytearray(binary); st = stub(site, FONT_LOW + tile * 32)
    d[site - BASE:site - BASE + len(st)] = st
    return bytes(d)
build_da3d = lambda b: tex_stub(b, D_TEXSTR, D_TEXSTR_TILE)
build_event_tex = lambda b: tex_stub(b, E_TEXSTR, E_TEXSTR_TILE)

_build_normcom_base = build_normcom
def build_normcom(normcom_bin):
    d = bytearray(_build_normcom_base(normcom_bin))
    st = stub(N_TEXSTR, FONT_LOW + N_TEXSTR_TILE * 32)
    d[N_TEXSTR - BASE:N_TEXSTR - BASE + len(st)] = st
    return bytes(d)
