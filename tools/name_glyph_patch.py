#!/usr/bin/env python3
"""Latin player names: proportional glyphs in the name slots (FONT16 tiles 0x750-0x75F) and their widths.

Typed names and the address are kept as KANJI.FON indices (JIS row/column: (row-0x21)*94 + col-0x21), at
0x002029E8 + 2*(slot - 0x750) in low WRAM (family 0x750, given 0x754, city 0x758, ward 0x75C; 0x8000 = none).
Three copies of "glyph of index -> slot" exist: NAME 0x06030738 (pick, defaults; KANJI.FON at *0x06035E94),
LOAD 0x0602AA60 and SAVE 0x0602AFDC (KANJI.FON at 0x00250000; 0x8000 copies tile 0 and returns 0, else 1).
All three are stubbed to code in FONT16 tile 0x698 which, besides copying, writes the slot's width into the
per-tile width table (FONT16 + TABLE_OFS + slot), so every VWF renderer draws the name narrow:
  - full-width A-Z, a-z, 0-9 and a few punctuation marks -> the proportional Latin glyph (ASCII_TILE + c - 0x20);
  - an index 0x2020-0x7E7E (never a KANJI.FON index, which stay below 0x1E7E) = two ASCII letters in one slot,
    side by side;
  - an index 0x7F01+n (a pair never has DEL as its first letter) = STRINGS[n], up to three letters in one slot;
    with pairs, used for the English default address. The address fields keep 3 slots, as in the original
    (NAME's final copy, MAP2D and EVENT terminate the city / ward tile arrays at 0x002029D0 / D8 after 3);
  - anything else -> the KANJI.FON glyph, width 0 (= 16 px, as before).
The width table lives inside FONT16.FON, which NORMCOM, EVENT and CFG_SET reload; the slot bitmaps sit past the
file's end and survive. Those reloads go through wrappers that call fix_all afterwards, which rebuilds the 16
slot widths from the persistent indices."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from sh2asm import Asm
from font_build import ASCII_TILE, TABLE_OFS

FONT_LOW, TILE = 0x0021A000, 0x698
STR_TILE = 0x6B8   # STRINGS, 4 bytes each (tiles 0x6B6-0x6BF are free)
CODE = FONT_LOW + TILE * 32
NAMES, SLOT0 = 0x002029E8, 0x750
KANJI_LS = 0x00250000
LOADER, EV_LOADER = 0x0600E934, 0x0602B91A

def kidx(ch):
    b = ch.encode('iso2022_jp')[3:-3]
    return (b[0] - 0x21) * 94 + (b[1] - 0x21)

# KANJI.FON index ranges -> ASCII: (first index, last index, first ASCII code)
RANGES = [(kidx('Ａ'), kidx('Ｚ'), ord('A')), (kidx('ａ'), kidx('ｚ'), ord('a')), (kidx('０'), kidx('９'), ord('0'))]
RANGES += [(kidx(f), kidx(f), ord(a)) for f, a in zip('．！？／‐’＆', ".!?/-'&")]

# default address 平崎市 / 朝日区: one letter group per slot, 3 slots per field (4th always empty)
DEFAULT_CITY, DEFAULT_WARD = ('Hir', 'as', 'aki'), ('As', 'ahi')
STRINGS = sorted({g for g in DEFAULT_CITY + DEFAULT_WARD if len(g) == 3})
STR0 = 0x7F01
STR_ADDR = FONT_LOW + STR_TILE * 32
STR_BIAS = (STR_ADDR - STR0 * 4) & 0xFFFFFFFF   # string of id = STR_BIAS + id * 4

def slot_index(g):
    """Letter group -> slot index: a pair word, or a STRINGS id; it must fit the 16-px slot."""
    w = open(os.path.join(HERE, '..', 'table/latin_font.widths'), 'rb').read()
    assert 1 <= len(g) <= 3 and sum(w[ord(c) - 0x20] for c in g) <= 16, g
    if len(g) == 3: return STR0 + STRINGS.index(g)
    return ord(g[0]) << 8 | (ord(g[1]) if len(g) > 1 else 0)

def field(groups, n=4):
    assert len(groups) <= 3, groups
    return [slot_index(g) for g in groups] + [0] * (n - len(groups))

def default_address(): return field(DEFAULT_CITY) + field(DEFAULT_WARD)

def latin(idx):
    """Python model of kmap (for tests)."""
    for lo, hi, a in RANGES:
        if lo <= idx <= hi: return a + idx - lo
    return 0

def code(org=CODE):
    a = Asm(org)
    # ---- entries ------------------------------------------------------------------------------------
    a.label('name_copy')                       # NAME 0x06030738(idx, slot)
    a.ldl('r6', 0x06035E94); a.ops('mov.l @r6,r6\nbra common\nnop')
    a.label('ls_copy')                         # LOAD/SAVE copy(idx, slot) -> 0 for 0x8000, else 1
    a.ops('sts.l pr,@-r15')
    a.ldl('r6', KANJI_LS); a.ldw('r0', 0x8000)
    a.ops('''
        extu.w r0,r0
        extu.w r4,r4
        cmp/eq r0,r4
        bf ls_go
    ''')
    a.ldl('r6', FONT_LOW)
    a.ops('''
        bsr common
        mov #0,r4
        lds.l @r15+,pr
        rts
        mov #0,r0
    ls_go:
        bsr common
        nop
        lds.l @r15+,pr
        rts
        mov #1,r0
    ''')
    # ---- loader wrappers: load, then rebuild the slot widths (keeps the loader's r0) ----------------
    a.label('ld_font')                         # NORMCOM: r4 = "FONT16.FON", dest FONT16
    a.ldl('r5', FONT_LOW)
    a.label('ld_e934')
    a.ldl('r0', LOADER); a.ops('bra ld_any\nnop')
    a.label('ld_event')
    a.ldl('r0', EV_LOADER)
    a.ops('''
    ld_any:
        sts.l pr,@-r15
        jsr @r0
        nop
        mov.l r0,@-r15
        bsr fix_all
        nop
        mov.l @r15+,r0
        lds.l @r15+,pr
        rts
        nop
    ''')
    # ---- common(r4 idx, r5 slot, r6 KANJI.FON base): glyph + width of one slot ----------------------
    a.label('common')
    a.ops('sts.l pr,@-r15\nextu.w r4,r4\nextu.w r5,r5')
    a.ldl('r7', FONT_LOW)
    a.ops('''
        mov r5,r1
        shll2 r1
        shll2 r1
        shll r1
        add r1,r7
        mov.l r5,@-r15
        mov r4,r0
        bsr width_of
        mov.l r4,@-r15
        mov.l @r15+,r4
        tst r0,r0
        bt kanji
        mov r0,r3
        mov r7,r1
        mov #0,r0
        mov #8,r2
    clr:
        mov.l r0,@r1
        dt r2
        bf/s clr
        add #4,r1
    ''')
    a.ldw('r0', 0x7F00)
    a.ops('cmp/hs r0,r4\nbt str')
    a.ldw('r0', 0x2020)
    a.ops('''
        cmp/hs r0,r4
        bt two
        mov r4,r0
        bsr kmap
        nop
        mov r0,r1
        bsr draw
        mov #0,r2
        bra setw
        nop
    two:
        mov r4,r1
        shlr8 r1
        bsr draw
        mov #0,r2
        mov r0,r2
        mov r4,r1
        extu.b r1,r1
        tst r1,r1
        bt setw
        bsr draw
        nop
        bra setw
        nop
    str:
        mov r4,r6
        shll2 r6
    ''')
    a.ldl('r1', STR_BIAS)
    a.ops('''
        add r1,r6
        mov #0,r2
    sloop:
        mov.b @r6+,r1
        extu.b r1,r1
        tst r1,r1
        bt setw
        bsr draw
        nop
        bra sloop
        mov r0,r2
    kanji:
        mov r4,r1
        shll2 r1
        shll2 r1
        shll r1
        add r6,r1
        mov #8,r2
    cpy:
        mov.l @r1+,r0
        mov.l r0,@r7
        dt r2
        bf/s cpy
        add #4,r7
        mov #0,r3
    setw:
        mov.l @r15+,r5
    ''')
    a.ldl('r1', FONT_LOW + TABLE_OFS)
    a.ops('add r5,r1\nmov.b r3,@r1\nlds.l @r15+,pr\nrts\nnop')
    a.pool()   # literals so far (mov.w reach)
    # ---- draw(r1 ASCII, r2 x, r7 slot bitmap): OR the glyph in at x; r0 = x + width ----------------
    a.label('draw')
    a.ldw('r0', ASCII_TILE - 0x20)
    a.ops('add r0,r1')
    a.ldl('r0', FONT_LOW + TABLE_OFS)
    a.ops('''
        add r1,r0
        mov.b @r0,r0
        extu.b r0,r0
        add r2,r0
        shll2 r1
        shll2 r1
        shll r1
    ''')
    a.ldl('r5', FONT_LOW)
    a.ops('''
        add r5,r1
        mov r7,r5
        mov.l r4,@-r15
        mov.l r6,@-r15
        mov #16,r6
    drow:
        mov.w @r1+,r3
        extu.w r3,r3
        tst r2,r2
        bt dput
        mov r2,r4
    dsh:
        dt r4
        bf/s dsh
        shlr r3
    dput:
        mov.w @r5,r4
        or r4,r3
        mov.w r3,@r5
        dt r6
        bf/s drow
        add #2,r5
        mov.l @r15+,r6
        mov.l @r15+,r4
        rts
        mov r0,r3
    ''')
    # ---- width_of(r0 idx) -> r0 width (0 = Japanese / none); r1-r3 clobbered -----------------------
    a.label('width_of')
    a.ldw('r1', 0x8000)
    a.ops('''
        extu.w r1,r1
        cmp/eq r1,r0
        bt wz
    ''')
    a.ldw('r1', 0x7F00)
    a.ops('cmp/hs r1,r0\nbt wstr')
    a.ldw('r1', 0x2020)
    a.ops('''
        cmp/hs r1,r0
        bf wone
        mov r0,r2
        shlr8 r0
        sts.l pr,@-r15
        bsr wasc
        nop
        mov r0,r3
        mov r2,r0
        extu.b r0,r0
        tst r0,r0
        bt wpair
        bsr wasc
        nop
        add r0,r3
    wpair:
        lds.l @r15+,pr
        rts
        mov r3,r0
    wone:
        sts.l pr,@-r15
        bsr kmap
        nop
        lds.l @r15+,pr
        tst r0,r0
        bt wz
        bra wasc
        nop
    wz:
        rts
        mov #0,r0
    wstr:
        sts.l pr,@-r15
        shll2 r0
    ''')
    a.ldl('r2', STR_BIAS)
    a.ops('''
        add r0,r2
        mov #0,r3
    wsl:
        mov.b @r2+,r0
        extu.b r0,r0
        tst r0,r0
        bt wsd
        bsr wasc
        nop
        bra wsl
        add r0,r3
    wsd:
        lds.l @r15+,pr
        rts
        mov r3,r0
    wasc:
    ''')
    a.ldl('r1', FONT_LOW + TABLE_OFS + ASCII_TILE - 0x20)
    a.ops('add r0,r1\nmov.b @r1,r0\nrts\nextu.b r0,r0')
    # ---- kmap(r0 KANJI.FON idx) -> r0 ASCII or 0; r1/r3 clobbered -----------------------------------
    a.label('kmap')
    a.ops('mov r0,r3')
    a.ldl('r1', 'ranges')
    a.ops('''
    kloop:
        mov.w @r1,r0
        tst r0,r0
        bt knone
        cmp/hs r0,r3
        bf knext
        mov.w @(2,r1),r0
        cmp/hi r0,r3
        bt knext
        mov.w @r1,r0
        sub r0,r3
        mov.w @(4,r1),r0
        rts
        add r3,r0
    knext:
        bra kloop
        add #6,r1
    knone:
        rts
        mov #0,r0
    ''')
    # ---- fix_all: widths of the 16 slots from the persistent indices -------------------------------
    a.label('fix_all')
    a.ops('sts.l pr,@-r15\nmov.l r8,@-r15\nmov.l r9,@-r15\nmov #0,r8')
    a.ldl('r9', NAMES)
    a.ops('''
    floop:
        mov.w @r9+,r0
        bsr width_of
        extu.w r0,r0
    ''')
    a.ldl('r1', FONT_LOW + TABLE_OFS + SLOT0)
    a.ops('''
        add r8,r1
        mov.b r0,@r1
        add #1,r8
        mov #16,r0
        cmp/eq r0,r8
        bf floop
        mov.l @r15+,r9
        mov.l @r15+,r8
        lds.l @r15+,pr
        rts
        nop
    ''')
    # ---- NAME default address (replaces 平崎 / 朝日): indices at 0x06045EC0[k], glyphs in slots 0x758+k --
    a.label('name_defaults')
    a.ops('sts.l pr,@-r15\nmov.l r8,@-r15\nmov.l r9,@-r15\nmov.l r10,@-r15\nmov #0,r8')
    a.ldl('r9', 'defaults'); a.ldl('r10', 0x06045EC0)
    a.ops('''
    dloop:
        mov.w @r9+,r4
        extu.w r4,r4
        mov.w r4,@r10
        add #2,r10
    ''')
    a.ldw('r5', 0x758)
    a.ops('bsr name_copy\nadd r8,r5\nadd #1,r8\nmov #8,r0\ncmp/eq r0,r8\nbf dloop')
    a.ops('mov.l @r15+,r10\nmov.l @r15+,r9\nmov.l @r15+,r8\nlds.l @r15+,pr\nrts\nnop')
    # ---- NAME: open fields on the Latin tab (state 8, row 1 column 1) instead of the kanji browser --------
    a.label('to_latin')
    a.ldl('r1', 0x06045E8E); a.ops('mov #8,r0\nmov.b r0,@r1')
    a.ldl('r1', 0x06045EF2); a.ops('mov #0,r0\nmov.w r0,@r1\nmov #1,r0')
    a.ldl('r1', 0x06045EEE); a.ops('mov.w r0,@r1')
    a.ldl('r1', 0x06045EF0); a.ops('mov.w r0,@r1')
    a.ldl('r0', 0x060308FC); a.ops('jmp @r0\nnop')
    a.pool()
    a.align(2); a.label('defaults')
    for v in default_address(): a.word(v)
    a.align(2); a.label('ranges')
    for lo, hi, asc in RANGES: a.word(lo); a.word(hi); a.word(asc)
    a.word(0)
    return a

# ---- Latin page: two letters per name slot (3 slots a field -> 6 letters) --------------------------------
# The picker (0x060315F4) stores the picked index at 0x06045EB0 + 2*pos, calls copy(idx, 0x750/0x758 + pos),
# redraws, then advances pos (0x06031550: 2 -> 4, 6 -> end, else +1). pick_copy: a first Latin letter keeps the
# cursor on its slot (pos - 1, so the advance lands on it again) and is remembered; a second one in that slot
# makes a pair (two ASCII codes, like the default address) and the cursor moves on. <- deletes the last letter:
# a half-filled slot is blanked (index 0, as untyped slots); else the cursor moves back as before and a pair there
# keeps its first letter, half-filled. Kanji / kana picks are unchanged.
PICK_TILE = 0x745                         # free tiles 0x745-0x74F (unused by the script); slot bitmaps follow
PICK, PICK_END = FONT_LOW + PICK_TILE * 32, FONT_LOW + SLOT0 * 32
BKSP_ORG, BKSP_END = FONT_LOW + 0x668 * 32, FONT_LOW + 0x670 * 32   # free tiles 0x668-0x66F: the <- code
POS, MODE, ARR = 0x06045EE8, 0x06045E8A, 0x06045EB0
BKSP, REDRAW1, REDRAW3 = 0x060314A8, 0x06031684, 0x0603171A   # NAME: original <-, name / address redraw blocks

def pick_code():
    a = Asm(PICK); copy, kmap = entry('name_copy'), entry('kmap')
    def store():   # ARR[slot - 0x750] = r4 (address slots 0x758+ land on 0x06045EC0+, its own array)
        a.ops('mov r5,r0\nadd r0,r0'); a.ldl('r1', ARR - 2 * SLOT0); a.op('mov.w r4,@(r0,r1)')
    a.label('pick_copy')                  # r4 idx, r5 slot
    a.ops('sts.l pr,@-r15\nmov.l r4,@-r15\nmov.l r5,@-r15')
    a.ldl('r1', kmap); a.ops('jsr @r1\nmov r4,r0\nmov r0,r2\nmov.l @r15+,r5\nmov.l @r15+,r4\nlds.l @r15+,pr')
    a.ldl('r6', 'vars')
    a.ops('tst r2,r2\nbt plain\nmov.w @r6,r1\nextu.w r1,r1\ncmp/eq r5,r1\nbf first')
    a.ldl('r1', FONT_LOW + TABLE_OFS); a.ops('add r5,r1\nmov.b @r1,r1\ntst r1,r1\nbt first')   # still our letter?
    a.ops('mov.w @(2,r6),r0\nshll8 r0\nor r2,r0\nextu.w r0,r4\nmov #0,r0\nmov.w r0,@r6')
    store()
    a.ops('bra tocopy\nnop')
    a.label('first')
    a.ops('mov.w r5,@r6\nmov r2,r0\nmov.w r0,@(2,r6)')
    a.ldl('r1', POS); a.ops('mov.w @r1,r0\nadd #-1,r0\nbra tocopy\nmov.w r0,@r1')
    a.label('plain')
    a.ops('mov #0,r0\nmov.w r0,@r6')
    a.label('tocopy')
    a.ldl('r1', copy); a.ops('jmp @r1\nnop')
    a.label('to_latin2')                  # field entry: forget any half-filled slot
    a.ldl('r1', 'vars'); a.ops('mov #0,r0\nmov.w r0,@r1')
    a.ldl('r1', entry('to_latin')); a.ops('jmp @r1\nnop')
    a.pool()
    a.align(4); a.label('vars'); a.word(0); a.word(0)   # half-filled slot, its letter
    return a

def bksp_code(vars_):
    """<- deletes one letter: from the slot under the cursor if it holds any (a pair keeps its first letter,
    half-filled; anything else is blanked), else the original <- moves back and deletes from that slot."""
    a = Asm(BKSP_ORG)
    a.label('bksp')                       # jsr'd by the picker, which exits afterwards
    a.ldl('r1', MODE); a.ops('mov.b @r1,r0\nextu.b r0,r0\ncmp/eq #1,r0\nbt m1\ncmp/eq #3,r0\nbf orig')
    a.ldw('r4', SLOT0 + 8); a.ldl('r7', REDRAW3); a.ops('bra go\nnop\nm1:')
    a.ldw('r4', SLOT0); a.ldl('r7', REDRAW1)
    a.ops('go:\nsts.l pr,@-r15\nmov.l r8,@-r15\nmov.l r9,@-r15\nmov.l r10,@-r15\nmov r4,r9\nmov r7,r10')
    a.ldl('r8', vars_); a.ops('bsr del1\nnop\ntst r0,r0\nbf redraw')
    a.ldl('r1', POS); a.ops('mov.w @r1,r0\ntst r0,r0\nbt out')
    a.ldl('r1', BKSP); a.ops('jsr @r1\nnop\nbsr del1\nnop\ntst r0,r0\nbt out')
    a.label('redraw')                     # cursor stays: pos - 1, the redraw block ends in the advance
    a.ldl('r1', POS); a.ops('mov.w @r1,r0\nadd #-1,r0\nmov.w r0,@r1\nmov r10,r7')
    a.ops('mov.l @r15+,r10\nmov.l @r15+,r9\nmov.l @r15+,r8\nlds.l @r15+,pr\njmp @r7\nnop')
    a.ops('out:\nmov.l @r15+,r10\nmov.l @r15+,r9\nmov.l @r15+,r8\nlds.l @r15+,pr\nrts\nnop')
    a.label('orig')
    a.ldl('r1', vars_); a.ops('mov #0,r0\nmov.w r0,@r1')
    a.ldl('r1', BKSP); a.ops('jmp @r1\nnop')
    a.label('del1')                       # current slot (r9 base, r8 vars): r0 = 1 if a letter was deleted
    a.ops('sts.l pr,@-r15')
    a.ldl('r1', POS); a.ops('mov.w @r1,r5\nextu.w r5,r5\nadd r9,r5\nmov r5,r2\nadd r2,r2')
    a.ldl('r1', ARR - 2 * SLOT0); a.ops('add r1,r2\nmov.w @r2,r4\nextu.w r4,r4\ntst r4,r4\nbt none\nmov #0,r0')
    a.ldw('r1', 0x2020); a.ops('cmp/hs r1,r4\nbf blank')
    a.ldw('r1', 0x7F00); a.ops('cmp/hs r1,r4\nbt blank\nextu.b r4,r1\ntst r1,r1\nbt blank')
    a.ops('mov r4,r0\nshlr8 r0\nmov.w r0,@(2,r8)\nmov r5,r0\nshlr8 r4\nshll8 r4')   # pair -> its first letter
    a.ops('blank:\nmov.w r0,@r8\ntst r0,r0\nbf keep\nmov #0,r4\nkeep:\nmov.w r4,@r2')
    a.ldl('r1', entry('name_copy')); a.ops('jsr @r1\nnop\nmov #1,r0\nlds.l @r15+,pr\nrts\nnop')
    a.ops('none:\nmov #0,r0\nlds.l @r15+,pr\nrts\nnop')
    a.pool()
    return a

def pick_entries():
    a = pick_code(); b = a.assemble()
    assert PICK + len(b) <= PICK_END, (len(b), PICK_END - PICK)
    k = bksp_code(a.labels['vars']); kb = k.assemble()
    assert BKSP_ORG + len(kb) <= BKSP_END, (len(kb), BKSP_END - BKSP_ORG)
    return b, dict(a.labels, bksp=k.labels['bksp']), kb

def assembled():
    a = code(); blob = a.assemble()
    assert len(blob) <= (0x6B0 - TILE) * 32, len(blob)
    return blob, {k: v for k, v in a.labels.items()}

def font_blobs():
    strs = b''.join(g.encode().ljust(4, b'\0') for g in STRINGS); assert len(strs) <= (0x6C0 - STR_TILE) * 32
    return [(TILE * 32, assembled()[0]), (STR_TILE * 32, strs), (PICK_TILE * 32, pick_entries()[0]),
            (BKSP_ORG - FONT_LOW, pick_entries()[2])]

def entry(name): return assembled()[1][name]

# ---- overlay patches --------------------------------------------------------------------------------
BASE = 0x06020000
CFG_TRAMP = 0x06026000
def stub(d, at, target):
    import combat_vwf_patch as C
    s = C.stub(at, target); d[at - BASE:at - BASE + len(s)] = s

def setl(d, at, old, new):
    assert struct.unpack_from('>I', d, at - BASE)[0] == old, (hex(at), hex(old))
    struct.pack_into('>I', d, at - BASE, new)

def setw(d, at, old, new):
    assert struct.unpack_from('>H', d, at - BASE)[0] == old, (hex(at), hex(old))
    struct.pack_into('>H', d, at - BASE, new)

def patch(name, binary):
    """Hook the copy routine / FONT16 reloads of one overlay (NAME, LOAD, SAVE, NORMCOM, EVENT, CFG_SET)."""
    d = bytearray(binary)
    if name == 'NAME.BIN':
        stub(d, 0x06030738, entry('name_copy'))
        # 0x06032F20-0x06032F5D set the default address 平崎 / 朝日 (4 index stores + copies) and leave
        # r8 = the copy routine: call name_defaults instead, keep r8, continue at 0x06032F5E
        assert d[0x06032F20 - BASE:0x06032F22 - BASE] == b'\x91\x5b' and d[0x06032F5E - BASE:0x06032F60 - BASE] == b'\xdb\x42'
        a = Asm(0x06032F20)
        a.ldl('r0', entry('name_defaults')); a.ops('jsr @r0\nnop'); a.ldl('r8', 0x06030738)
        a.ops('bra 0x06032F5E\nnop'); a.pool()
        s = a.assemble(); assert 0x06032F20 + len(s) <= 0x06032F5E, len(s)
        d[0x06032F20 - BASE:0x06032F20 - BASE + len(s)] = s
        latin_pages(d)
        # field entry / end / back reset the grid to the kanji browser (0x06030850) through these pools
        pk = pick_entries()[1]
        for p in (0x06030D78, 0x06030E74, 0x06033054, 0x06031204):
            setl(d, p, 0x06030850, pk['to_latin2'])
        setl(d, 0x0603179C, 0x06030738, pk['pick_copy'])   # Latin page: name / address pick -> two letters a slot
        setl(d, 0x060318E4, BKSP, pk['bksp'])
        # the screen's own init then sets tab 7 (kanji) at row 0 / column 0: tab 8, row 1, column 1 instead
        # (r3 = 1 feeds the row / column stores, r13 = 0 the position store)
        setw(d, 0x0603309A, 0xE300, 0xE301); setw(d, 0x0603309C, 0x2131, 0x21D1); setw(d, 0x060330AC, 0xE107, 0xE108)
        # address row: the 市 / 区 cells (columns 13 / 17) show the 4th city / ward slot instead
        setw(d, 0x06040BC8 + 26, 0x296, 0x75B); setw(d, 0x06040BC8 + 34, 0x298, 0x75F)
    elif name == 'LOAD.BIN':
        stub(d, 0x0602AA60, entry('ls_copy'))
    elif name == 'SAVE.BIN':
        stub(d, 0x0602AFDC, entry('ls_copy'))
    elif name == 'NORMCOM.BIN':     # 0x06028460: mov.l FONT16,r5 / mov.l "FONT16.FON",r4 / jsr @r8 -> jsr ld_font
        setl(d, 0x06028534, FONT_LOW, entry('ld_font'))
        setw(d, 0x06028460, 0xD534, 0xD034); setw(d, 0x06028464, 0x480B, 0x400B)
    elif name == 'EVENT.BIN':       # both FONT16 loads call the loader 0x0602B91A through these pool entries
        for p in (0x06041770, 0x0604286C): setl(d, p, EV_LOADER, entry('ld_event'))
    elif name == 'CFG_SET.BIN':   # from the title FONT16 is not resident yet: ld_e934 (in FONT16) would run zeros,
        a = Asm(CFG_TRAMP)       # so load with the original loader, then call fix_all from the font just loaded
        a.ops('sts.l pr,@-r15'); a.ldl('r0', LOADER); a.ops('jsr @r0\nnop\nmov.l r0,@-r15')
        a.ldl('r1', entry('fix_all')); a.ops('jsr @r1\nnop\nmov.l @r15+,r0\nlds.l @r15+,pr\nrts\nnop'); a.pool()
        t = a.assemble(); o = CFG_TRAMP - BASE
        assert d[o:o + len(t)] == bytes(len(t)); d[o:o + len(t)] = t   # unreferenced zero block 0x06020000-0x060264FF
        setl(d, 0x060278C8, LOADER, CFG_TRAMP)
    else:
        raise KeyError(name)
    return bytes(d)
# the hiragana page (rows 1-6, cells in columns 1-5 / 7-11 / 13-17) becomes the Latin page: its picker
# (0x060315F4) stores KANJI.FON indices for the name / address and FONT16 words for the code name
LATIN_ROWS = ['ABCDEFGHIJKLMNO', "PQRSTUVWXYZ.-'", 'abcdefghijklmno', 'pqrstuvwxyz!?/', '0123456789', '']
KANA_COLS = [1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17]

def latin_pages(d):
    """Hiragana page -> A-Z / a-z / 0-9 / punctuation, keeping the ← → end controls (row 6, columns 15-17).
    Name / address grid: KANJI.FON indices (full-width forms; the copy hook turns them proportional),
    0x13 words a row at 0x060402F8 (also what the page shows). Code-name grid: FONT16 words (narrow name tiles,
    font_build.name_tile; ! ? / keep their original tiles), 0x14 words a row at 0x060407B8."""
    from font_build import name_tile
    full = lambda ch: kidx({'-': '‐', "'": '’'}.get(ch) or chr(ord(ch) + 0xFEE0))
    narrow = lambda ch: {'!': 0xB3, '?': 0xB4, '/': 0xC6}.get(ch) or name_tile(ch)
    for table, stride, enc in ((0x060402F8, 0x13, full), (0x060407B8, 0x14, narrow)):
        o = table - BASE
        rows = [list(struct.unpack_from(f'>{stride}H', d, o + r * stride * 2)) for r in range(8)]
        ctrls = rows[6][15:18]
        assert ctrls in ([0x68, 0x67, 0x1F7], [0xBF, 0xBD, 0x74F]) or table == 0x060407B8, [hex(w) for w in ctrls]
        for r, text in enumerate(LATIN_ROWS, 1):
            cells = [0] * stride
            if stride == 0x14: cells[-1] = 0x8000
            for col, ch in zip(KANA_COLS, text): cells[col] = enc(ch)
            if r == 6: cells[15:18] = ctrls
            struct.pack_into(f'>{stride}H', d, o + r * stride * 2, *cells)

FILES = ('NAME.BIN', 'LOAD.BIN', 'SAVE.BIN', 'NORMCOM.BIN', 'EVENT.BIN', 'CFG_SET.BIN')
