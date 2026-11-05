#!/usr/bin/env python3
"""Extract message tables from .EVE event files.
EVE layout (64 KiB): 0x0000 script entry table, 0x0800.. bytecode,
0x4800 message pointer table (u16 BE word offsets, relative to 0x5000), 0x5000.. message data.
Each message ends with 0x8000."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dstext import decode_words
PTR, DATA = 0x4800, 0x5000
def read_eve(path):
    d = open(path, 'rb').read()
    w = struct.unpack('>%dH' % (len(d)//2), d)
    ptrs = []
    for i in range(0x400):
        p = w[PTR//2 + i]
        if p == 0xFFFF or (i > 0 and p == 0): break
        ptrs.append(p)
    msgs = []
    for i, p in enumerate(ptrs):
        start = DATA//2 + p
        j = start
        while j < len(w) and w[j] != 0x8000: j += 1
        msgs.append((i, p, w[start:j]))
    return msgs
if __name__ == '__main__':
    for i, p, ws in read_eve(sys.argv[1]):
        print(f'{i:04d} @{p:04X} {decode_words(ws)}')
