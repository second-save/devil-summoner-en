"""Shared test bed: loads EVENT.BIN + FONT16 into the SH-2 emulator with the text-box variables set."""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh2emu import SH2
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
FONT_AT, BMP_AT = 0x06080000, 0x060C0000
V = dict(X=0x06076E20, W=0x06076E24, Y=0x06076E28, BOXH=0x06076E2C, ADV=0x06076754, LINEH=0x0607675C,
         FONTP=0x06062598, BMPP=0x06067C90, COLOR=0x060BFC98, PEND=0x060BFD00, STATE=0x06076938)
def make(event_bin=None, font=None, W=320, H=48, color=0xF):
    cpu = SH2()
    cpu.load(0x06020000, event_bin or open(os.path.join(ROOT, 'extracted/EVENT.BIN'), 'rb').read())
    cpu.load(FONT_AT, font or open(os.path.join(ROOT, 'extracted/FONT16.FON'), 'rb').read())
    cpu.wl(V['FONTP'], FONT_AT); cpu.wl(V['BMPP'], BMP_AT)
    cpu.ww(V['W'], W); cpu.ww(V['BOXH'], H); cpu.ww(V['ADV'], 16); cpu.ww(V['LINEH'], 16)
    cpu.wb(V['COLOR'], color); cpu.ww(V['X'], (-16) & 0xFFFF); cpu.ww(V['Y'], 0)
    return cpu
def bitmap(cpu, W=320, H=48):
    m, o = cpu._m(BMP_AT); raw = m[o:o + W * H // 2]
    return [[(raw[(y * W + x) // 2] >> (4 if x % 2 == 0 else 0)) & 15 for x in range(W)] for y in range(H)]
def to_png(bm, path, scale=3):
    from PIL import Image
    H, W = len(bm), len(bm[0])
    pal = {0: (40, 60, 110), 1: (10, 10, 20)}
    img = Image.new('RGB', (W, H))
    img.putdata([pal.get(v, (240, 240, 240)) for row in bm for v in row])
    img.resize((W * scale, H * scale), Image.NEAREST).save(path)
