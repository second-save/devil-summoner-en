#!/usr/bin/env python3
"""EVENT.BIN: the healing spot's "メンバーすべて" (whole party) target label -> "Party".

The routine at 0x06036860 draws the label one FONT8 character per call, 8 px apart (x = 16..64): characters 1-4
and 6 are mov.w literals at 0x060368F6..0x060368FE, 5 and 7 are mov #imm (す / て) at 0x060368BA / 0x060368DA.
FONT8 codes: A-Z 0x0B-0x24, a-z 0x25-0x3E, 0x00 blank."""
import struct
BASE = 0x06020000
LIT, IMM5, IMM7 = 0x060368F6, 0x060368BA, 0x060368DA
TEXT = 'Party'

def code(ch):
    if ch == ' ': return 0
    return 0x0B + ord(ch) - 65 if ch.isupper() else 0x25 + ord(ch) - 97

def build(event):
    d = bytearray(event)
    assert struct.unpack_from('>5H', d, LIT - BASE) == (0x97, 0xA3, 0xF6, 0xAD, 0xDF)
    assert d[IMM5 - BASE:IMM5 - BASE + 2] == b'\xe2\x4b' and d[IMM7 - BASE:IMM7 - BASE + 2] == b'\xe2\x51'
    c = [code(ch) for ch in TEXT.ljust(7)]
    struct.pack_into('>5H', d, LIT - BASE, c[0], c[1], c[2], c[3], c[5])
    d[IMM5 - BASE + 1], d[IMM7 - BASE + 1] = c[4], c[6]
    return bytes(d)

if __name__ == '__main__':
    print([hex(code(ch)) for ch in TEXT])
