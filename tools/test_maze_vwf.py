"""MAZE location window: original vs patched 0x0603E758 per-cell drawing in the SH-2 emulator.
Japanese names and floors must be pixel-identical; renders work/maze_en.png for the English table."""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh2emu import SH2
import maze_vwf_patch as P, font_build
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
MAZE = open(os.path.join(ROOT, 'extracted/MAZE.BIN'), 'rb').read()
BMP, W = 0x25E60000, 0x200

def font(names=True):
    f = bytearray(font_build.build_font(names=names))
    for off, code in P.font_blobs(): f[off:off + len(code)] = code
    return bytes(f)

def draw(binary, lines, names=True):
    """lines: list of word lists, one per 16-px row, drawn cell by cell like the window code."""
    cpu = SH2(); cpu.load(0x06020000, binary); cpu.load(0x0021A000, font(names))
    for row, ws in enumerate(lines):
        for i, t in enumerate(ws):
            cpu.wl(0x060FFF00, 2)
            cpu.call(0x0603E758, BMP + row * 16 * 0x100, W, i, t, sp=0x060FFF00)
    return bytes(cpu.vdp2[0x60000:0x60000 + 0x100 * 16 * len(lines)])

def names(binary, n=5):
    return [list(struct.unpack_from(f'>{n}H', binary, P.TABLE - 0x06020000 + k * 0x20 + 2)) for k in range(0, P.NREC, 9)]

if __name__ == '__main__':
    patched = P.build(MAZE)
    jp = [ws[:4] for ws in names(MAZE)] + [[0x138, 0x22B, 2, 0x22C], [0, 0, 2, 0x22C]]
    # Japanese has 0000 in the 5th word, so the 5-word loop draws nothing more
    # names=False: plain-width A-Z tiles, as in the original font (東亜TV)
    assert draw(MAZE, jp, False) == draw(patched, [ws + [0] for ws in jp], False), 'Japanese differs'
    print('MAZE: Japanese names and floors pixel-identical to the original')
    img = draw(patched, names(patched) + [[0, name_for('B'), 2, name_for('F')] for name_for in [font_build.name_tile]])
    from PIL import Image
    rows = len(img) // 0x100 // 16
    im = Image.new('L', (128, 16 * rows))
    for y in range(16 * rows):
        for x in range(128):
            v = img[y * 0x100 + x // 2] >> (0 if x & 1 else 4) & 15
            im.putpixel((x, y), 255 if v == 2 else (90 if v else 0))
    im.resize((128 * 3, 16 * rows * 3), Image.NEAREST).save(os.path.join(ROOT, 'work/maze_en.png'))
    print('preview work/maze_en.png')
