#!/usr/bin/env python3
"""Render a 1bpp 16x16 font file into a PNG sheet with index labels per row. usage: font.FON out.png [start] [count] [cols]"""
import sys
from PIL import Image, ImageDraw
data = open(sys.argv[1], 'rb').read()
start = int(sys.argv[3]) if len(sys.argv) > 3 else 0
n = int(sys.argv[4]) if len(sys.argv) > 4 else len(data)//32 - start
cols = int(sys.argv[5]) if len(sys.argv) > 5 else 32
rows = (n + cols - 1)//cols
S = 2; cw = 18
img = Image.new('L', ((cols*cw + 40)*S, rows*cw*S), 255)
d = ImageDraw.Draw(img)
for i in range(n):
    g = start + i
    off = g*32
    cx, cy = 40*S + (i % cols)*cw*S, (i//cols)*cw*S
    for y in range(16):
        w = (data[off+2*y] << 8) | data[off+2*y+1]
        for x in range(16):
            if w & (0x8000 >> x):
                d.rectangle([cx+x*S, cy+y*S, cx+x*S+S-1, cy+y*S+S-1], fill=0)
    if i % cols == 0:
        d.text((2, cy+8), f'{g:04X}', fill=0)
img.save(sys.argv[2])
