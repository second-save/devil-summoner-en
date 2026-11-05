"""Emulator tests for the MSGR.COF (first-person mode) VWF port: Japanese identical to the original,
English preview rendered to work/msgr_en.png."""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh2emu import SH2
from vwf_testbed import to_png
import msgr_vwf_patch as M
import font_build
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ex = lambda p: open(os.path.join(ROOT, 'extracted', p), 'rb').read()
ORIG, EVENT = ex('MSGR.COF'), ex('EVENT.BIN')
V = M.V
BMP_AT, FONT_AT = 0x060C0000, M.FONT_LOW
BLIT, CHAR = V.B[0], V.A[0]
MENU_LOOP = 0x0606C69C           # = EVENT 0x06030C14 (menu loop)
MSGTAB, MSGDATA = 0x06075E80, 0x06075E84

def font(names=False, latin=True):
    f = bytearray(font_build.build_font(names=names) if latin else ex('FONT16.FON'))
    _, blobs = M.build(ORIG, EVENT)
    for off, code in blobs: f[off:off + len(code)] = code
    if latin:
        w = list(open(os.path.join(ROOT, 'table/latin_font.widths'), 'rb').read())
        f[V.WTAB_OFS:V.WTAB_OFS + 96] = bytes(w)
    return bytes(f)

def make(msgr, fnt, W=320, H=48):
    cpu = SH2(); cpu.load(0x06060000, msgr); cpu.load(FONT_AT, fnt)
    cpu.wl(V.FONTP, FONT_AT); cpu.wl(V.BMPP, BMP_AT)
    cpu.ww(V.W, W); cpu.ww(V.BOXH, H); cpu.ww(V.ADV, 16); cpu.ww(V.LINEH, 16)
    cpu.wb(V.COLOR, 0xF); cpu.ww(V.X, (-16) & 0xFFFF); cpu.ww(V.Y, 0)
    return cpu
def bitmap(cpu, W=320, H=48):
    m, o = cpu._m(BMP_AT); raw = m[o:o + W * H // 2]
    return [[(raw[(y * W + x) // 2] >> (4 if x % 2 == 0 else 0)) & 15 for x in range(W)] for y in range(H)]
def run_text(cpu, words):
    for w in words:
        if w == 0x8001:
            cpu.ww(V.X, -cpu.rw(V.ADV) & 0xFFFF); cpu.ww(V.Y, cpu.rw(V.Y) + cpu.rw(V.LINEH))
        elif w == 0:
            cpu.ww(V.X, cpu.rw(V.X) + cpu.rw(V.ADV))
        else:
            cpu.call(CHAR, w); assert cpu.rw(V.PEND) == 0, 'box full in test'

PATCHED = M.build(ORIG, EVENT)[0]
FONT_JP = font(names=False)

def test_blitter():
    rnd = random.Random(7)
    for trial in range(4):
        cells = rnd.sample([(x * 16, y * 16) for x in range(20) for y in range(3)], 25)
        jobs = [(rnd.randrange(1, 0x5FA), x, y) for x, y in cells]
        out = []
        for m in (ORIG, PATCHED):
            cpu = make(m, FONT_JP)
            for t, x, y in jobs: cpu.call(BLIT, t, x, y)
            out.append(bitmap(cpu))
        assert out[0] == out[1], f'blitter mismatch {trial}'
    print('MSGR blitter: identical to original')

def test_japanese_line():
    rnd = random.Random(3)
    words = [rnd.randrange(0x3F, 0x5F9) for _ in range(30)] + [0, 0x111, 0x112, 0x8001, 0x40, 0x41]
    out = []
    for m in (ORIG, PATCHED):
        cpu = make(m, FONT_JP); run_text(cpu, words); out.append(bitmap(cpu))
    assert out[0] == out[1], 'Japanese layout differs'
    print('MSGR dialogue: Japanese layout identical to original')

def run_menu(m, fnt, eve, idx):
    cpu = make(m, fnt); cpu.load(0x060D0000, eve)
    cpu.wl(MSGTAB, 0x060D0000 + 0x4800); cpu.wl(MSGDATA, 0x060D0000 + 0x5000)
    cpu.call(MENU_LOOP, idx, 8, 16)
    return bitmap(cpu)
def test_menu_loop():
    eve = ex('EVFILE_0.EVE')
    for idx in (29, 30, 31, 40, 12, 13, 2):
        assert run_menu(ORIG, FONT_JP, eve, idx) == run_menu(PATCHED, FONT_JP, eve, idx), idx
    print('MSGR menu loop: Japanese identical to original')

def preview(path):
    from dstext import encode_text
    from vwf_wrap import wrap
    fnt = font(names=True)
    cpu = make(PATCHED, fnt)
    text = wrap("Old woman: This is no place for you. The shrine's closed for repairs, so go on home.")[0]
    words = []
    for part in text.split('[NL]'):
        words += encode_text(part, vwf=True) + [0x8001]
    run_text(cpu, words[:-1])
    to_png(bitmap(cpu), path)
    print('preview', path)

if __name__ == '__main__':
    test_blitter(); test_japanese_line(); test_menu_loop()
    preview(os.path.join(ROOT, 'work/msgr_en.png'))
