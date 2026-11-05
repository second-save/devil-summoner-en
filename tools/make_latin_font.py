#!/usr/bin/env python3
"""Render a proportional Latin font (ASCII 0x20-0x7E) into FONT16 tiles 0x600+ for the VWF.
usage: make_latin_font.py TTF SIZE BASELINE out_prefix
Writes <out>.bin (96 tiles x 32 bytes, 1bpp 16x16) and <out>.widths (96 bytes)."""
import sys
from PIL import Image, ImageDraw, ImageFont
def render(ttf, size, baseline, spacing=1, space_w=None):
    font = ImageFont.truetype(ttf, size)
    tiles, widths = bytearray(), []
    for c in range(0x20, 0x80):
        ch = chr(c) if c < 0x7F else ' '
        img = Image.new('1', (32, 24), 0); d = ImageDraw.Draw(img); d.fontmode = '1'
        d.text((2, baseline), ch, font=font, fill=1, anchor='ls')
        bbox = img.getbbox()
        if bbox and ch != ' ':
            x0, x1 = bbox[0], bbox[2]
            ink = x1 - x0
            assert ink <= 15, (ch, ink)
            cell = img.crop((x0, 0, x0 + 16, 16))
            w = ink + spacing
        else:
            cell = Image.new('1', (16, 16), 0)
            w = space_w or max(3, round(font.getlength(' ')))
        for y in range(16):
            v = 0
            for x in range(16):
                if cell.getpixel((x, y)): v |= 0x8000 >> x
            tiles += v.to_bytes(2, 'big')
        widths.append(min(w, 16))
    return bytes(tiles), widths
if __name__ == '__main__':
    ttf, size, base, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    t, w = render(ttf, size, base)
    open(out + '.bin', 'wb').write(t); open(out + '.widths', 'wb').write(bytes(w))
    print('widths', w)
