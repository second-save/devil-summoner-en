"""Regression + preview tests for the VWF patch, run in the SH-2 emulator."""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vwf_testbed import make, bitmap, to_png, V
import vwf_patch
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ORIG = open(os.path.join(ROOT, 'extracted/EVENT.BIN'), 'rb').read()
import font_build
FONT = font_build.build_font(names=False)

def run_text(cpu, words):
    """Mimic the interpreter loop (0602BB38) for plain text: 0000 = space (X += ADV), 8001 = newline."""
    for w in words:
        if w == 0x8001:
            cpu.ww(V['X'], -cpu.rw(V['ADV']) & 0xFFFF)
            cpu.ww(V['Y'], cpu.rw(V['Y']) + cpu.rw(V['LINEH']))
        elif w == 0:
            cpu.ww(V['X'], cpu.rw(V['X']) + cpu.rw(V['ADV']))
        else:
            cpu.call(0x0602BC4C, w)
            assert cpu.rw(V['PEND']) == 0, 'box full in test'

def test_blitter_equivalence():
    patched, font = vwf_patch.build(ORIG, FONT, [8] * 96)
    rnd = random.Random(7)
    for trial in range(6):
        cells = rnd.sample([(x * 16, y * 16) for x in range(20) for y in range(3)], 25)
        jobs = [(rnd.randrange(1, 0x5FA), x, y) for x, y in cells]
        out = []
        for ev in (ORIG, patched):
            cpu = make(ev, font)
            for t, x, y in jobs: cpu.call(0x0602BCC0, t, x, y)
            out.append(bitmap(cpu))
        assert out[0] == out[1], f'blitter mismatch in trial {trial}'
    print('blitter: identical to original on 150 random aligned glyphs')

def test_japanese_line_equivalence():
    patched, font = vwf_patch.build(ORIG, FONT, [8] * 96)
    rnd = random.Random(3)
    # 2 lines: one auto-wrapping run of 30 tiles (wraps at 20), spaces, then a newline
    words = [rnd.randrange(0x3F, 0x5F9) for _ in range(30)] + [0, 0x111, 0x112, 0x8001, 0x40, 0x41]
    out = []
    for ev in (ORIG, patched):
        cpu = make(ev, font); run_text(cpu, words); out.append(bitmap(cpu))
    assert out[0] == out[1], 'Japanese text layout differs'
    to_png(out[1], os.path.join(ROOT, 'work/vwf_jp_check.png'))
    print('dialogue: Japanese layout (incl. auto-wrap, spaces, newline) identical to original')

def run_msg(ev, font, eve, idx, entry):
    cpu = make(ev, font)
    cpu.load(0x060D0000, eve)
    cpu.wl(0x06062590, 0x060D0000 + 0x4800); cpu.wl(0x06062594, 0x060D0000 + 0x5000)
    cpu.call(entry, idx, 8, 16)
    return bitmap(cpu)
def test_menu_loops():
    patched, font = vwf_patch.build(ORIG, FONT, [8] * 96)
    eve = open(os.path.join(ROOT, 'extracted/EVFILE_0.EVE'), 'rb').read()
    for entry in (0x0602EFDC, 0x06030C14):
        for idx in (29, 30, 31, 40, 12, 13, 2):
            assert run_msg(ORIG, font, eve, idx, entry) == run_msg(patched, font, eve, idx, entry), (hex(entry), idx)
    print('menu/message loops: Japanese identical to original')
def menu_preview(path):
    import font_build, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from insert_eve import build as eve_build
    from dstext import encode_text
    widths = list(open(os.path.join(ROOT, 'table/latin_font.widths'), 'rb').read())
    fnt = font_build.build_font()
    patched, f2 = vwf_patch.build(ORIG, fnt, widths)
    eve = open(os.path.join(ROOT, 'extracted/EVFILE_0.EVE'), 'rb').read()
    from extract_eve import read_eve
    msgs = [w for _, _, w in read_eve(os.path.join(ROOT, 'extracted/EVFILE_0.EVE'))]
    msgs[29] = encode_text('Just coffee'); msgs[30] = encode_text('Blue Mountain'); msgs[31] = encode_text('Mohican')
    ev2, _ = eve_build(eve, msgs)
    cpu = make(patched, f2); cpu.load(0x060D0000, ev2)
    cpu.wl(0x06062590, 0x060D0000 + 0x4800); cpu.wl(0x06062594, 0x060D0000 + 0x5000)
    for k, idx in enumerate((29, 30, 31)): cpu.call(0x06030C14, idx, 8, k * 16)
    to_png(bitmap(cpu), path)

if __name__ == '__main__':
    test_blitter_equivalence()
    test_japanese_line_equivalence()
    test_menu_loops()
    menu_preview(os.path.join(ROOT, 'work/menu_event_en.png'))
