#!/usr/bin/env python3
"""VWF for MSGR.COF: the message renderer used by the first-person (3D) exploration mode.

MSGR.COF (loaded at 0x06060000) holds a relocated copy of EVENT.BIN's text renderer: the same code at
EVENT address + 0x430AC, but with its own variables (laid out in a different order). This module reuses
vwf_patch's generators with the MSGR addresses.

Two direct-blitter loops (name loop, menu/choice loop) are redirected to a helper like in EVENT. MSGR has no
safe free space (its leading zero block is runtime data), so the helper lives in FONT16 tile 0x700 and the VWF cursor code (part 2) in tile 0x710
(FONT16.FON is resident at 0x0021A000, which MSGR itself references)."""
import importlib.util, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

def _fresh_vwf():
    spec = importlib.util.spec_from_file_location('vwf_patch_msgr', os.path.join(HERE, 'vwf_patch.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

V = _fresh_vwf()
EV_BASE, BASE = 0x06020000, 0x06060000
CODE_DELTA = 0x430AC                    # EVENT renderer address -> MSGR renderer address
V.BASE = BASE
V.A = tuple(x + CODE_DELTA for x in V.A); V.B = tuple(x + CODE_DELTA for x in V.B); V.C = tuple(x + CODE_DELTA for x in V.C)
V.P_VAR = V.A[1] - 4
V.PUSHSTATE = 0x0602BEA8 + CODE_DELTA
V.X, V.W, V.Y, V.BOXH = 0x06079AA8, 0x06079AA4, 0x06079AB0, 0x06079AAC
V.ADV, V.LINEH = 0x06079594, 0x06079598
V.FONTP, V.BMPP, V.COLOR, V.PEND, V.STATE = 0x06075E88, 0x06079568, 0x0607A8C4, 0x0607A8D0, 0x06079728
V.CURWORD, V.STACKERR = 0x06079894, 0x0607A430

FONT_LOW, HELPER_TILE, PART2_TILE = 0x0021A000, 0x700, 0x710
V.MENU_HELPER = FONT_LOW + HELPER_TILE * 32
MENU_PATCHES = [  # (literal holding the blitter address, instruction, old opcode, new opcode)
    (0x0606C690, 0x0606C66A, 0x6111, 0x6103),   # name loop:  mov.w @r1,r1  -> mov r0,r1
    (0x0606C7A8, 0x0606C75A, 0x61B1, 0x6103),   # menu loop:  mov.w @r11,r1 -> mov r0,r1
]

def check_layout(msgr, event):
    """The original MSGR renderer must be EVENT's code (pools aside) so the region sizes carry over."""
    a0, a1 = 0x0602BC4C, 0x0602BEA8
    diff = sum(event[a - EV_BASE:a - EV_BASE + 2] != msgr[a + CODE_DELTA - BASE:a + CODE_DELTA - BASE + 2]
               for a in range(a0, a1, 2))
    assert diff < 40, f'MSGR renderer differs from EVENT ({diff} halfwords)'

def build(msgr, event):
    """Return (patched MSGR.COF, [(font offset, helper code)])."""
    check_layout(msgr, event)
    blit, _ = V.layout()
    V.PART2 = FONT_LOW + PART2_TILE * 32   # MSGR's part 2 needs 4 more bytes than region C has: run it from FONT16
    d = bytearray(msgr)
    def put(org, code, limit):
        assert org + len(code) <= limit, (hex(org), len(code), hex(limit - org))
        d[org - BASE:org - BASE + len(code)] = code
    d[V.A[0] - BASE:V.C[1] - BASE] = bytes(V.C[1] - V.A[0])
    put(V.A[0], V.region_a().assemble(), V.P_VAR)
    put(V.B[0], blit, V.C[1])
    part2 = V.region_c(V.PART2).assemble()
    for lit, ins, old, new in MENU_PATCHES:
        assert struct.unpack_from('>I', d, lit - BASE)[0] == V.B[0], hex(lit)
        assert struct.unpack_from('>H', d, ins - BASE)[0] == old, hex(ins)
        struct.pack_into('>I', d, lit - BASE, V.MENU_HELPER)
        struct.pack_into('>H', d, ins - BASE, new)
    helper = V.menu_helper().assemble()
    assert len(helper) <= (PART2_TILE - HELPER_TILE) * 32 and len(part2) <= 0x30 * 32
    return bytes(d), [(HELPER_TILE * 32, helper), (PART2_TILE * 32, part2)]

if __name__ == '__main__':
    ex = lambda p: open(os.path.join(HERE, '..', 'extracted', p), 'rb').read()
    m, blobs = build(ex('MSGR.COF'), ex('EVENT.BIN'))
    print('ok', len(m), [(hex(o), len(c)) for o, c in blobs])
