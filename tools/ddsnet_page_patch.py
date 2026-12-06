#!/usr/bin/env python3
"""DDS-NET page (agency NET access): English body text.

The page is one raw RGB555 352x240 VDP1 sprite, stored in 7 event files. Its body is ~16 lines of Japanese shrunk
to ~4 px a character, unreadable even on the original disc, so the English is a new in-world front page set in a
3x5 pixel font (7 px line pitch) on the same flat panel: x 32-311, y 109-199, background 0xE318, ink 0xC210 (the
original text grey)."""
import os, struct
OFFSETS = {'EVN01B0.ECD': 0x100, 'EVN0B01.ECD': 0x23100, 'EVN0500.ECD': 0x23100, 'EVN0501.ECD': 0x23100,
           'EVN0511.ECD': 0x23100, 'EVN0993.ECD': 0x23100, 'EVN1E63.ECD': 0x23100}
W, X0, X1, Y0, Y1, BG, INK = 352, 32, 311, 109, 199, 0xE318, 0xC210
LEFT, TOP, PITCH, COLS, ROWS = 38, 113, 7, 67, 12
TEXT = ["WELCOME TO DDS-NET, THE PRIVATE NETWORK OF THE DEVIL SUMMONERS. ACCESS IS LIMITED TO "
        "REGISTERED MEMBERS: YOUR TERMINAL AND CODE NAME ARE CHECKED EACH TIME YOU CONNECT.",
        "FROM THIS PAGE YOU CAN READ AND SEND MAIL AND CONSULT THE DEMON DATABASE. NEW INFORMATION IS "
        "POSTED AS SOON AS THE ADMINISTRATORS HAVE CONFIRMED IT.",
        "REPORTS OF DEMONS AND OTHERWORLD INCIDENTS IN HIRASAKI CITY ARE ON THE RISE. MEMBERS ARE ASKED "
        "TO SHARE WHAT THEY LEARN AND NOT TO ACT ALONE.",
        "NEVER GIVE YOUR ACCESS CODE TO ANYONE OUTSIDE THE NETWORK."]
FONT = {   # 3x5, rows top to bottom, '#' = ink
    'A': '.#. #.# ### #.# #.#', 'B': '##. #.# ##. #.# ##.', 'C': '.## #.. #.. #.. .##', 'D': '##. #.# #.# #.# ##.',
    'E': '### #.. ##. #.. ###', 'F': '### #.. ##. #.. #..', 'G': '.## #.. #.# #.# .##', 'H': '#.# #.# ### #.# #.#',
    'I': '### .#. .#. .#. ###', 'J': '..# ..# ..# #.# .#.', 'K': '#.# #.# ##. #.# #.#', 'L': '#.. #.. #.. #.. ###',
    'M': '#.# ### ### #.# #.#', 'N': '##. #.# #.# #.# #.#', 'O': '.#. #.# #.# #.# .#.', 'P': '##. #.# ##. #.. #..',
    'Q': '.#. #.# #.# ##. .##', 'R': '##. #.# ##. #.# #.#', 'S': '.## #.. .#. ..# ##.', 'T': '### .#. .#. .#. .#.',
    'U': '#.# #.# #.# #.# ###', 'V': '#.# #.# #.# #.# .#.', 'W': '#.# #.# ### ### #.#', 'X': '#.# #.# .#. #.# #.#',
    'Y': '#.# #.# .#. .#. .#.', 'Z': '### ..# .#. #.. ###', '.': '... ... ... ... .#.', ',': '... ... ... .#. #..',
    ':': '... .#. ... .#. ...', '-': '... ... ### ... ...', "'": '.#. .#. ... ... ...', ' ': '... ... ... ... ...',
}

def lines():
    out = []
    for p in TEXT:
        line = '  '   # paragraph indent, as the original
        for w in p.split():
            if len(line) + len(w) + (line.strip() != '') > COLS: out.append(line); line = ''
            line += (' ' if line.strip() else '') + w
        out.append(line)
    assert len(out) <= ROWS, len(out)
    return out

def build(name, data):
    d = bytearray(data); o = OFFSETS[name]
    px = lambda x, y: o + 2 * (y * W + x)
    rect = b''.join(d[px(X0, y):px(X1 + 1, y)] for y in range(Y0, Y1 + 1))
    assert rect.count(struct.pack('>H', INK)) > 1000 and d[px(X0, Y0):px(X0, Y0) + 2] == struct.pack('>H', BG), name
    for y in range(Y0, Y1 + 1): d[px(X0, y):px(X1 + 1, y)] = struct.pack('>H', BG) * (X1 + 1 - X0)
    for r, line in enumerate(lines()):
        for c, ch in enumerate(line):
            for y, row in enumerate(FONT[ch].split()):
                for x, v in enumerate(row):
                    if v == '#': d[px(LEFT + 4 * c + x, TOP + PITCH * r + y):px(LEFT + 4 * c + x, TOP + PITCH * r + y) + 2] = struct.pack('>H', INK)
    return bytes(d)

if __name__ == '__main__':   # preview: ddsnet_page_patch.py out.png
    import sys
    from PIL import Image
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    n = build('EVN01B0.ECD', open(os.path.join(root, 'extracted/EVN01B0.ECD'), 'rb').read())
    im = Image.new('RGB', (W, 240))
    for i in range(W * 240):
        v = struct.unpack_from('>H', n, 0x100 + 2 * i)[0]
        im.putpixel((i % W, i // W), ((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3))
    im.resize((W * 3, 720), Image.NEAREST).save(sys.argv[1])
