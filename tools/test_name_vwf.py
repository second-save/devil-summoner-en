"""Name-entry VWF: original vs patched grid redraw (0x0602F628) in the SH-2 emulator.
Japanese rows must be pixel-identical; also renders work/name_en.png from the patched strings."""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh2emu import SH2
import name_vwf_patch as P, font_build
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
NAME = open(os.path.join(ROOT, 'extracted/NAME.BIN'), 'rb').read()
GRID, BUF = 0x0603E4F4, 0x06035E98

def font():
    f = bytearray(font_build.build_font())
    for off, code in P.font_blobs(): f[off:off + len(code)] = code
    return bytes(f)

def rows_at(binary, offs):
    """Grid rows as the screen builds them: each string's words from column 0, up to 8000."""
    rows = []
    for off in offs:
        w = []
        while len(w) < 19:
            x = struct.unpack_from('>H', binary, off + 2 * len(w))[0]
            if x == 0x8000: break
            w.append(x)
        rows.append(w + [0] * (19 - len(w)))
    return rows

def draw(binary, rows):
    cpu = SH2(); cpu.load(0x06020000, binary); cpu.load(0x0021A000, font())
    cpu.load(0x00240000, open(os.path.join(ROOT, 'extracted/KANJI.FON'), 'rb').read())   # *0x06035E94
    for r in range(14):
        for c in range(20): cpu.ww(GRID + r * 0x28 + c * 2, 0xFFFF)
    for r, ws in enumerate(rows):
        for c, x in enumerate(ws): cpu.ww(GRID + r * 0x28 + c * 2, x)
        cpu.ww(GRID + r * 0x28 + 19 * 2, 0xFFFF)
        for c in range(20): cpu.wb(0x0603E724 + r * 0x14 + c, 1)
    cpu.call(0x0602F0C8)
    for r in range(len(rows)): cpu.call(0x0602F6AC, r)   # per-row redraw (FONT16 blitter)
    stride = struct.unpack_from('>h', binary, 0x0602F616 - 0x06020000)[0]
    return bytes(cpu.hi[BUF - 0x06000000:BUF - 0x06000000 + stride * 16 * 8]), stride

OFFS = [0x20B78, 0x20BF0, 0x207E0, 0x20808, 0x20C18, 0x20CB8, 0x20CE0, 0x20D30]
if __name__ == '__main__':
    patched = P.build(NAME)
    a, _ = draw(NAME, rows_at(NAME, OFFS)); b, stride = draw(patched, rows_at(NAME, OFFS))
    assert a == b, 'Japanese rows differ'
    print('NAME: Japanese grid rows pixel-identical to the original')
    img, stride = draw(patched, rows_at(patched, OFFS))
    assert img != a
    from PIL import Image
    w = stride * 2; im = Image.new('L', (w, 16 * 8))
    for y in range(16 * 8):
        for x in range(w):
            v = img[y * stride + x // 2] >> (0 if x & 1 else 4) & 15
            im.putpixel((x, y), 255 if v == 1 else (90 if v else 0))
    im.resize((w * 3, 16 * 8 * 3), Image.NEAREST).save(os.path.join(ROOT, 'work/name_en.png'))
    print('preview work/name_en.png')
