"""City map labels: original vs patched 0x06039534 in the SH-2 emulator (Japanese pixel-identical),
plus work/map2d_en.png with the English names and prompt."""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh2emu import SH2
import map2d_vwf_patch as P, font_build
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
MAP = open(os.path.join(ROOT, 'extracted/MAP2D.BIN'), 'rb').read()
BUF, STRIDE = 0x060C0000, 0x100   # pixels

def draw(binary, addrs, names=True):
    f = bytearray(font_build.build_font(names=names))
    for off, code in P.font_blobs(): f[off:off + len(code)] = code
    cpu = SH2(); cpu.load(0x06020000, binary); cpu.load(0x0021A000, bytes(f))
    for k, a in enumerate(addrs):
        cpu.wl(0x060FFF00, 0x8000)
        cpu.call(P.DRAW, BUF + k * 18 * STRIDE * 2, STRIDE, a, 0x7FFF, sp=0x060FFF00)
    return bytes(cpu.hi[BUF - 0x06000000:BUF - 0x06000000 + 18 * STRIDE * 2 * len(addrs)])

if __name__ == '__main__':
    addrs = [P.NAMES + i * 10 for i in range(P.NNAMES)] + [P.PROMPT, 0x0603E774]
    patched = P.build(MAP)
    import combat_vwf_patch as C
    code_only = bytearray(MAP); st = C.stub(P.DRAW, P.FONT_LOW + P.TILE * 32)
    code_only[P.DRAW - 0x06020000:P.DRAW - 0x06020000 + len(st)] = st     # new drawer, Japanese strings
    assert draw(MAP, addrs, False) == draw(bytes(code_only), addrs, False), 'Japanese differs'
    print('MAP2D: Japanese labels pixel-identical to the original')
    img = draw(patched, addrs)
    from PIL import Image
    h = 18 * len(addrs); im = Image.new('L', (STRIDE, h))
    for y in range(h):
        for x in range(STRIDE):
            v = struct.unpack_from('>H', img, (y * STRIDE + x) * 2)[0]
            im.putpixel((x, y), 255 if v == 0x7FFF else (60 if v else 0))
    im.resize((STRIDE * 3, h * 3), Image.NEAREST).save(os.path.join(ROOT, 'work/map2d_en.png'))
    print('preview work/map2d_en.png')
