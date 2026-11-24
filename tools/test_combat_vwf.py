"""Demon-talk (COMBAT.BIN) VWF tests in the SH-2 emulator: Japanese equivalence + English preview."""
import os, sys, struct, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh2emu import SH2
import combat_vwf_patch as P
from test_cfg_vwf import latin_font
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
COMBAT = open(os.path.join(ROOT, 'extracted/COMBAT.BIN'), 'rb').read()
BUF, FONT = 0x060C0000, 0x00280000
def run(binary, grid, attrs):
    cpu = SH2(); cpu.load(0x06020000, binary); cpu.load(FONT, latin_font())
    cpu.wl(P.BUF_P, BUF); cpu.wl(P.FONT_P, FONT)
    cpu.load(BUF, bytes(range(256)) * 30)            # dirty buffer: the routine must clear it
    for ln in range(3):
        for c in range(21): cpu.ww(P.GRIDBUF + ln * 42 + c * 2, grid[ln][c] if c < len(grid[ln]) else 0x8000)
        for c in range(21): cpu.wb(P.ATTR + ln * 21 + c, attrs[ln][c])
    cpu.call(P.GRID)
    return bytes(cpu.hi[BUF - 0x06000000:BUF - 0x06000000 + 0x1E00])
def to_png(buf, path, scale=3):
    from PIL import Image
    img = Image.new('RGB', (320, 48))
    pal = lambda v: (40, 60, 110) if v == 0 else (10, 10, 20) if v in (2, 4) else (240, 240, 240)
    img.putdata([pal((buf[(y * 320 + x) // 2] >> (4 if x % 2 == 0 else 0)) & 15) for y in range(48) for x in range(320)])
    img.resize((960, 144), Image.NEAREST).save(path)
def test_equivalence():
    patched = P.build(COMBAT); rnd = random.Random(5)
    for trial in range(4):
        grid = [[rnd.randrange(1, 0x5F9) for _ in range(rnd.randrange(5, 21))] for _ in range(3)]
        attrs = [[rnd.choice((1, 3, 5, 7)) for _ in range(21)] for _ in range(3)]
        assert run(COMBAT, grid, attrs) == run(patched, grid, attrs), f'trial {trial} differs'
    print('demon talk: Japanese grid rendering identical to original (4 random full boxes)')
def preview(lines, path):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from dstext import encode_text
    grid = [encode_text(l) for l in lines]
    assert all(len(g) <= 20 for g in grid), [len(g) for g in grid]
    to_png(run(P.build(COMBAT), grid, [[1] * 21] * 3), path)
# ---------------- battle description window ----------------
def run_desc(binary, mode, index, item=None, mag=None):
    cpu = SH2(); cpu.load(0x06020000, binary); cpu.load(0x0021A000, latin_font())
    cpu.load(0x00228BA0, item or open(os.path.join(ROOT, 'extracted/ITEMNAME.DAT'), 'rb').read())
    cpu.load(0x0022F740, mag or open(os.path.join(ROOT, 'extracted/MAGNAME.DAT'), 'rb').read())
    cpu.wl(0x0606F1CC, 0x060FE000); cpu.wb(0x060FE000, 0)
    cpu.vdp2[0x60000:0x70000] = bytes(range(256)) * 256     # dirty VRAM: window must be cleared
    cpu.call(0x06047930, mode, index)
    return bytes(cpu.vdp2[0x60000:0x60000 + 0x800 * 8])
def desc_png(vram, path):
    from PIL import Image
    tb = struct.unpack_from('>B', COMBAT, 0x0606F1D0 - 0x06020000)[0]
    W, H = 352, 48; base = (tb + 1) * 0x800
    img = Image.new('RGB', (W, H))
    pal = lambda v: (40, 60, 110) if v == 0 else (10, 10, 20) if v == 1 else (240, 240, 240)
    img.putdata([pal((vram[base + y * 256 + x // 2] >> (4 if x % 2 == 0 else 0)) & 15) for y in range(H) for x in range(W)])
    img.resize((W * 3, H * 3), Image.NEAREST).save(path)
def test_desc_equivalence():
    patched = P.build(COMBAT)
    for mode, idx in ((7, 0), (7, 5), (7, 100), (8, 0), (8, 3), (8, 77)):
        assert run_desc(COMBAT, mode, idx) == run_desc(patched, mode, idx), (mode, idx)
    print('battle descriptions: Japanese item/spell descriptions identical to original (6 cases)')

# ---------------- battle description window ----------------
# ---------------- field description window (NORMCOM.BIN) ----------------
NORMCOM = open(os.path.join(ROOT, 'extracted/NORMCOM.BIN'), 'rb').read()
def run_ndesc(binary, mode, index, item=None):
    cpu = SH2(); cpu.load(0x06020000, binary); cpu.load(0x0021A000, latin_font())
    cpu.load(0x00228BA0, item or open(os.path.join(ROOT, 'extracted/ITEMNAME.DAT'), 'rb').read())
    cpu.load(0x0022F740, open(os.path.join(ROOT, 'extracted/MAGNAME.DAT'), 'rb').read())
    cpu.load(0x00204800, open(os.path.join(ROOT, 'extracted/NORMHELP.DAT'), 'rb').read())
    cpu.wl(0x0603F628, 0x060FE000); cpu.wb(0x060FE000, 0)
    cpu.vdp2[0x60000:0x70000] = bytes(range(256)) * 256
    cpu.call(0x0602EA40, index, mode)
    return bytes(cpu.vdp2[0x60000:0x60000 + 0x800 * 8])
def test_ndesc_equivalence():
    patched = P.build_normcom(NORMCOM)
    for mode, idx in ((2, 0), (2, 40), (1, 0), (1, 9), (0, 0), (0, 5), (4, 11)):
        assert run_ndesc(NORMCOM, mode, idx) == run_ndesc(patched, mode, idx), (mode, idx)
    print('field descriptions: Japanese item/spell/menu help identical to original (7 cases)')

# ---------------- column wrapper (menus) ----------------
def run_wrapper(binary, site, calls, base=0x00228BA0):
    """calls: list of (r4 addr, r6 column, word). Uses a bitmap in VDP2 at 0x25E60000, W=512."""
    cpu = SH2(); cpu.load(0x06020000, binary); cpu.load(0x0021A000, latin_font())
    for r4, col, w in calls:
        cpu.wl(0x060FFF00, 2)
        cpu.call(site, r4, 0x200, col, w, sp=0x060FFF00)
    return bytes(cpu.vdp2[0x60000:0x68000])
def test_wrapper_equivalence():
    rnd = random.Random(9)
    for name, binary, site, patched in (('NORMCOM', NORMCOM, 0x06027B80, P.build_normcom(NORMCOM)),
                                        ('COMBAT', COMBAT, 0x06046D48, P.build(COMBAT))):
        calls = []
        for line in range(4):   # two styles: column in r6, and column folded into r4
            for c in range(12):
                calls.append((0x25E60000 + line * 0x1000, c + 1, rnd.randrange(1, 0x5F9)))
                calls.append((0x25E64000 + line * 0x1000 + (c + 1) * 8, 0, rnd.randrange(1, 0x5F9)))
        assert run_wrapper(binary, site, calls) == run_wrapper(patched, site, calls), name
    print('menu column wrapper: Japanese identical to original (NORMCOM + COMBAT)')
def wrapper_preview(path):
    from dstext import encode_text
    calls = []
    for line, text in enumerate(['Medicine', 'Bead of Life', 'Recover 50 HP for one ally.']):
        for c, w in enumerate(encode_text(text)): calls.append((0x25E60000 + line * 0x1000, c + 1, w))
    v = run_wrapper(P.build_normcom(NORMCOM), 0x06027B80, calls)
    from PIL import Image
    img = Image.new('RGB', (256, 48))
    pal = lambda q: (40, 60, 110) if q == 0 else (10, 10, 20) if q == 1 else (240, 240, 240)
    img.putdata([pal((v[y * 256 + x // 2] >> (4 if x % 2 == 0 else 0)) & 15) for y in range(48) for x in range(256)])
    img.resize((768, 144), Image.NEAREST).save(path)



def test_wrapper_interleave():
    from dstext import encode_text
    a = [(0x25E60000, c + 1, w) for c, w in enumerate(encode_text('Pixie joined the party!'))]
    b = [(0x25E61000, c + 3, w) for c, w in enumerate(encode_text('HP 120/120  Lv 7'))]
    mixed = [x for pair in zip(a, b) for x in pair] + a[len(b):] + b[len(a):]
    patched = P.build(COMBAT)
    assert run_wrapper(patched, 0x06046D48, a + b) == run_wrapper(patched, 0x06046D48, mixed)
    print('menu column wrapper: interleaved strings render the same as sequential ones')

# ---------------- NORMCOM sprite-texture strings ----------------
def run_tex(binary, strings, TEXW=160, entry=0x060391E4):
    cpu = SH2(); cpu.load(0x06020000, binary); cpu.load(0x0021A000, latin_font())
    RECS, SP = 0x060F8000, 0x060FFF00
    for i in range(len(strings)):
        rec = RECS + (i + 1) * 16
        cpu.ww(rec, TEXW); cpu.ww(rec + 2, 17); cpu.ww(rec + 4, 1); cpu.ww(rec + 12, (0x1000 + i * TEXW * 17 * 2) // 8)
    for i, words in enumerate(strings):
        s = 0x060F0000; cpu.load(s, struct.pack('>%dH' % len(words), *words))
        cpu.wl(SP, 0); cpu.wl(SP + 4, i + 1); cpu.wl(SP + 8, RECS)
        cpu.call(entry, s, len(words), 0x7FFF, 0, sp=SP)
    return bytes(cpu.vdp1[0x1000:0x1000 + len(strings) * TEXW * 17 * 2])
def test_tex_equivalence():
    rnd = random.Random(11)
    strings = [[rnd.randrange(1, 0x5F9) for _ in range(rnd.randrange(2, 9))] for _ in range(6)]
    strings.append([0x40, 0x41, 0x8000, 0x42])          # terminator stops early
    assert run_tex(NORMCOM, strings) == run_tex(P.build_normcom(NORMCOM), strings)
    print('field sprite-texture strings: Japanese identical to original')
    DA3D = open(os.path.join(ROOT, 'extracted/DA_3D.BIN'), 'rb').read()
    assert run_tex(DA3D, strings, entry=P.D_TEXSTR) == run_tex(P.build_da3d(DA3D), strings, entry=P.D_TEXSTR)
    from dstext import encode_text
    en = [encode_text('Herald'), encode_text('Deity')]
    assert run_tex(P.build_da3d(DA3D), en, entry=P.D_TEXSTR) == run_tex(P.build_normcom(NORMCOM), en)
    print('3D-mode sprite-texture strings: Japanese identical, English same as NORMCOM')
    EV = open(os.path.join(ROOT, 'extracted/EVENT.BIN'), 'rb').read()
    assert run_tex(EV, strings, entry=P.E_TEXSTR) == run_tex(P.build_event_tex(EV), strings, entry=P.E_TEXSTR)
    assert run_tex(P.build_event_tex(EV), en, entry=P.E_TEXSTR) == run_tex(P.build_normcom(NORMCOM), en)
    print('EVENT sprite-texture strings: Japanese identical, English same as NORMCOM')
def tex_preview(path, TEXW=160):
    from dstext import encode_text
    from PIL import Image
    labels = ['Status', 'Equipment', 'Devil Analyze', 'Magnetite 1200']
    v = run_tex(P.build_normcom(NORMCOM), [encode_text(l) for l in labels], TEXW)
    img = Image.new('RGB', (TEXW, 18 * len(labels)), (60, 60, 70))
    for k in range(len(labels)):
        for y in range(17):
            for x in range(TEXW):
                q = struct.unpack_from('>H', v, ((k * 17 + y) * TEXW + x) * 2)[0]
                if q == 0x8000: img.putpixel((x, k * 18 + y), (0, 0, 0))
                elif q: img.putpixel((x, k * 18 + y), (240, 240, 240))
    img.resize((TEXW * 3, img.height * 3), Image.NEAREST).save(path)

if __name__ == '__main__':
    test_equivalence()
    test_desc_equivalence()
    test_ndesc_equivalence()
    test_wrapper_equivalence()
    test_wrapper_interleave()
    test_tex_equivalence()
    tex_preview(os.path.join(ROOT, 'work/tex_en.png'))
    preview(["Heh heh... You look like a tasty one.", "Hand over some Magnetite and maybe",
             "I'll let you live. Why the long face?"], os.path.join(ROOT, 'work/combat_en.png'))
    wrapper_preview(os.path.join(ROOT, 'work/menu_en.png'))

