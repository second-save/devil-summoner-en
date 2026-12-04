#!/usr/bin/env python3
"""3D-mode location window (MAZE.BIN, base 0x06020000): VWF + English place names and floors.

The window shows the location name (4 words of a 0x20-byte record in the 144-entry table at 0x0604532C:
+0 floor byte, +2 name, 5 words) and the floor ("1階", "地下1階") through 0x0603E758(bitmap, W, index,
tile, colour), which draws tile at X = index * 16 with the 4-px-granular blitter 0x0603EB38 (byte-identical
to COMBAT's 0x060470F8). Changes:
  - 0x0603EB38: the pixel-precise blitter of combat_vwf_patch (returns the glyph's advance width);
  - 0x0603E758: stub to VWF code in FONT16 tile 0x740: index 0 restarts at X = 0, packed ASCII pairs draw two
    Latin glyphs, every glyph advances by its width (Japanese tiles: 16, as before);
  - the name loop draws 5 words (0x0603FF80 mov #3 -> #4), so a name holds 10 Latin characters;
  - floor tiles 地 / 下 / 階 -> blank / B / F (pool words), giving "1F" and "B1F";
  - the same two changes in the copies in NORMCOM and COMBAT (WINDOWS, build_window);
  - the table's names from translations/locations.json (must fit the 64-px window: checked);
  - the "Someone's here. Talk?" prompt (MAZE's own copy of MAP2D's string, translations/map2d.json).
  - MAZE's own messages (search results, item found / full, encounter banners, Auto Recover, no effect:
    translations/maze.json).
The same table is copied into SAVE.BIN, LOAD.BIN and AUTOMAPC.BIN, whose renderers are not patched yet,
so only MAZE's copy is translated."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); sys.path.insert(0, HERE)
from sh2asm import Asm
from dstext import encode_text, DEC
from font_build import name_tile, ASCII_TILE
import combat_vwf_patch as C

BASE, FONT_LOW = 0x06020000, 0x0021A000
BLIT, BLIT_END = 0x0603EB38, 0x0603EB38 + (C.BLIT_END - C.BLIT)
CELL, TILE = 0x0603E758, 0x740
TABLE, NREC = 0x0604532C, 144
TALK, TALK_WORDS = 0x060450E4, 14   # "＞誰かいる。話しかけますか？", drawn by count through CELL (same text as MAP2D)
# MAZE's own messages, drawn by count (14 words) through CELL; 6-word slots are suffixes appended to an
# item name (<= 8 words) in the 14-word buffer 0x060451C0 (0x06034270). (address, words)
MSGS = [(0x06045124, 14), (0x06045150, 14), (0x0604516C, 14), (0x06045188, 14), (0x060451A4, 14),
        (0x060451D0, 6), (0x060451DC, 6), (0x060451E8, 6), (0x060451F4, 6),
        (0x06045234, 14), (0x06045250, 14), (0x0604526C, 14), (0x060452B4, 14), (0x060452D0, 14)]
# the window code is copied in NORMCOM (menus open over 3D mode) and COMBAT (battle screen), which draw
# through their own VWF column wrappers: (name-loop 'mov #3' address, floor pools 地下 / 地下階)
WINDOWS = {'MAZE.BIN': (0x0603FF80, 0x060400C2, 0x06040194),
           'NORMCOM.BIN': (0x06029C80, 0x06029DC2, 0x06029E94),
           'COMBAT.BIN': (0x0604B1A0, 0x0604B2E2, 0x0604B3B4)}
WINDOW_PX = 64

def cell(org):
    """r4 bitmap, r5 W, r6 index, r7 tile, @r15 colour (same ABI as 0x0603E758)."""
    a = Asm(org)
    for r in (8, 9, 10, 11, 12): a.op(f'mov.l r{r},@-r15')
    a.ops('sts.l pr,@-r15\nmov.l @(24,r15),r11\nmov r4,r8\nmov r5,r9\nmov r7,r10')
    a.ldl('r1', 'state'); a.ops('tst r6,r6\nbf keep\nmov #0,r0\nmov.l r0,@r1\nkeep:\nmov.l @r1,r12')
    a.ldw('r0', 0x2020)
    a.ops('''
        extu.w r10,r10
        cmp/hs r0,r10
        bt pair
        bsr one
        mov r10,r4
        bra done
        nop
    pair:
        mov r10,r4
        shlr8 r4
    ''')
    a.ldw('r0', ASCII_TILE - 0x20)
    a.ops('bsr one\nadd r0,r4\nmov r10,r4\nextu.b r4,r4\ntst r4,r4\nbt done')
    a.ldw('r0', ASCII_TILE - 0x20)
    a.ops('bsr one\nadd r0,r4\ndone:')
    a.ldl('r1', 'state'); a.ops('mov.l r12,@r1\nlds.l @r15+,pr')
    for r in (12, 11, 10, 9): a.op(f'mov.l @r15+,r{r}')
    a.ops('rts\nmov.l @r15+,r8')
    a.label('one')   # r4 tile at X r12; X += returned width
    a.ops('sts.l pr,@-r15\nmov r4,r7\nmov r8,r4\nmov r9,r5\nmov r12,r6\nmov.l r11,@-r15')
    a.ldl('r0', BLIT); a.ops('jsr @r0\nnop\nadd #4,r15\nadd r0,r12\nlds.l @r15+,pr\nrts\nnop')
    a.pool()
    a.align(4); a.label('state'); a.long(0)
    return a

def font_blobs():
    code = cell(FONT_LOW + TILE * 32).assemble()
    assert len(code) <= (0x74F - TILE) * 32, len(code)
    return [(TILE * 32, code)]

def widths():
    w = open(os.path.join(ROOT, 'table/latin_font.widths'), 'rb').read()
    return lambda s: sum(w[ord(c) - 0x20] for c in s)

def name_words(en):
    ws = encode_text(en)
    assert len(ws) <= 5 and widths()(en) <= WINDOW_PX, (en, len(ws), widths()(en))
    return ws + [0] * (5 - len(ws))

def put_names(d, table_off, tr):
    for k in range(NREC):
        o = table_off + k * 0x20 + 2
        jp = ''.join(DEC.get(x, '?') for x in struct.unpack_from('>5H', d, o) if x)
        if jp in tr: struct.pack_into('>5H', d, o, *name_words(tr[jp]))

def window(d, name):
    loop, pool2, pool3 = WINDOWS[name]
    assert d[loop - BASE:loop - BASE + 2] == b'\xED\x03'; d[loop - BASE + 1] = 4
    for a, old, new in ((pool2, [0x138, 0x22B], [0, name_tile('B')]),
                        (pool3, [0x138, 0x22B, 0x22C], [0, name_tile('B'), name_tile('F')])):
        assert list(struct.unpack_from(f'>{len(old)}H', d, a - BASE)) == old
        struct.pack_into(f'>{len(new)}H', d, a - BASE, *new)

def build_window(name, binary):
    d = bytearray(binary); window(d, name); return bytes(d)

def build(maze):
    tr = json.load(open(os.path.join(ROOT, 'translations/locations.json'), encoding='utf-8'))
    d = bytearray(maze)
    blit = C.blitter(BLIT).assemble(); assert len(blit) <= BLIT_END - BLIT
    d[BLIT - BASE:BLIT - BASE + len(blit)] = blit
    st = C.stub(CELL, FONT_LOW + TILE * 32); d[CELL - BASE:CELL - BASE + len(st)] = st
    window(d, 'MAZE.BIN')
    put_names(d, TABLE - BASE, tr)
    jp = '＞誰かいる。話しかけますか？'
    assert ''.join(DEC[x] for x in struct.unpack_from(f'>{TALK_WORDS}H', d, TALK - BASE)) == jp
    en = encode_text(json.load(open(os.path.join(ROOT, 'translations/map2d.json'), encoding='utf-8'))[jp])
    assert len(en) <= TALK_WORDS   # padding: tile 0 is blank
    struct.pack_into(f'>{TALK_WORDS}H', d, TALK - BASE, *(en + [0] * (TALK_WORDS - len(en))))
    tr = json.load(open(os.path.join(ROOT, 'translations/maze.json'), encoding='utf-8'))
    for addr, words in MSGS:
        o = addr - BASE; w = struct.unpack_from(f'>{words}H', d, o)
        jp = ''.join(DEC[x] for x in w if x)
        en = encode_text(tr[jp]); assert len(en) <= words, (jp, len(en))
        struct.pack_into(f'>{words}H', d, o, *(en + [0] * (words - len(en))))
    return bytes(d)

def build_mazedata(data, tr=None):
    """MAZEDATA stair (*KAI*) and elevator (*ELV*) files carry their own location records (shown by the
    same window on floor changes): 4 name words + a zero word, so the 5-word English name fits.
    Returns the patched file, or None when it holds no known name."""
    tr = tr or json.load(open(os.path.join(ROOT, 'translations/locations.json'), encoding='utf-8'))
    d = bytearray(data); n = 0
    for jp, en in tr.items():
        ws = encode_text(jp, vwf=False); pat = struct.pack(f'>{len(ws)}H', *ws); i = d.find(pat)   # source text: tiles, not packed ASCII
        while i >= 0:
            if all(x == 0 for x in d[i + 2 * len(ws):i + 10]):   # a 5-word name field
                struct.pack_into('>5H', d, i, *name_words(en)); n += 1
            i = d.find(pat, i + 1)
    return bytes(d) if n else None

if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    open(dst, 'wb').write(build(open(src, 'rb').read()))
