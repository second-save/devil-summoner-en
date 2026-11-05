#!/usr/bin/env python3
"""Render dialogue through the patched EVENT.BIN in the SH-2 emulator -> PNG.
usage: preview_vwf.py font_prefix out.png "line[NL]line..." """
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vwf_testbed import make, bitmap, to_png, V
import vwf_patch
from test_vwf import run_text, ORIG, FONT
from dstext import encode_text
def patched_font(prefix):
    import font_build
    tiles = open(prefix + '.bin', 'rb').read(); widths = list(open(prefix + '.widths', 'rb').read())
    return vwf_patch.build(ORIG, font_build.build_font(latin=tiles, widths=widths), widths)
def render(prefix, text, out):
    ev, font = patched_font(prefix)
    cpu = make(ev, font)
    run_text(cpu, encode_text(text))
    to_png(bitmap(cpu), out)
if __name__ == '__main__':
    render(sys.argv[1], sys.argv[3], sys.argv[2])
