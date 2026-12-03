"""SAVE / LOAD / AUTOMAPC texture strings (save_vwf_patch) in the SH-2 emulator: Japanese identical to the
original, English identical to NORMCOM's (verified in game) and the automap title fits its 10-character names."""
import os, sys, struct, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh2emu import SH2
import save_vwf_patch as S, combat_vwf_patch as C, font_build
from dstext import encode_text
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

def font():
    f = bytearray(font_build.build_font())
    for off, code in S.font_blobs() + C.font_blobs(): f[off:off + len(code)] = code
    return bytes(f)
FONT = font()

def run_tex(binary, strings, entry, TEXW=160):   # as test_combat_vwf.run_tex, with this file's stubs in FONT16
    cpu = SH2(); cpu.load(0x06020000, binary); cpu.load(0x0021A000, FONT)
    RECS, SP = 0x060F8000, 0x060FFF00
    for i in range(len(strings)):
        rec = RECS + (i + 1) * 16
        cpu.ww(rec, TEXW); cpu.ww(rec + 2, 17); cpu.ww(rec + 4, 1); cpu.ww(rec + 12, (0x1000 + i * TEXW * 17 * 2) // 8)
    for i, words in enumerate(strings):
        s = 0x060F0000; cpu.load(s, struct.pack('>%dH' % len(words), *words))
        cpu.wl(SP, 0); cpu.wl(SP + 4, i + 1); cpu.wl(SP + 8, RECS)
        cpu.call(entry, s, len(words), 0x7FFF, 0, sp=SP)
    return bytes(cpu.vdp1[0x1000:0x1000 + len(strings) * TEXW * 17 * 2])

def ink_width(v, k, TEXW=160):
    """Rightmost inked column + 1 of string k."""
    xs = [x for y in range(17) for x in range(TEXW) if struct.unpack_from('>H', v, ((k * 17 + y) * TEXW + x) * 2)[0]]
    return max(xs) + 1 if xs else 0

if __name__ == '__main__':
    rnd = random.Random(5)
    # full-width tiles only (tiles with a width, like 0x1B / 0x3C, are proportional on purpose); no 8000: these
    # strings are drawn by count and the originals skip an 8000 where the stub stops
    fw = [t for t in range(1, 0x5F9) if not FONT[font_build.TABLE_OFS + t]]
    jp = [[rnd.choice(fw) for _ in range(rnd.randrange(2, 9))] for _ in range(8)]
    NORMCOM = open(os.path.join(ROOT, 'extracted/NORMCOM.BIN'), 'rb').read()
    en = [encode_text(t) for t in ('Library', 'Hirasaki City Museum', 'Empty')]
    ref = run_tex(C.build_normcom(NORMCOM), en, 0x060391E4)
    for name, c in S.FILES.items():
        orig = open(os.path.join(ROOT, 'extracted', name), 'rb').read(); patched = S.build(name, orig)
        assert run_tex(orig, jp, c['tex']) == run_tex(patched, jp, c['tex']), name
        assert run_tex(patched, en, c['tex']) == ref, name
        print(f'{name}: Japanese identical to original, English identical to NORMCOM')
    # automap title: the 5-word name record (count patched 4 -> 5), widest of the 10-character names
    import json
    names = json.load(open(os.path.join(ROOT, 'translations/locations.json'), encoding='utf-8')).values()
    v = run_tex(S.build('AUTOMAPC.BIN', open(os.path.join(ROOT, 'extracted/AUTOMAPC.BIN'), 'rb').read()),
        [(encode_text(n) + [0] * 5)[:5] for n in names], S.FILES['AUTOMAPC.BIN']['tex'])
    w = max(ink_width(v, k) for k in range(len(names)))
    jpw = 4 * 16   # the Japanese record: 4 full-width glyphs
    print(f'AUTOMAPC: widest English title {w} px (Japanese {jpw} px)')
    assert w <= jpw + 1, w   # +1: the shadow column
    # marker menu label (6 words by count from 0x0602A69C)
    am = S.build('AUTOMAPC.BIN', open(os.path.join(ROOT, 'extracted/AUTOMAPC.BIN'), 'rb').read())
    ws = list(struct.unpack_from('>6H', am, 0xA69C)); w = ink_width(run_tex(am, [ws], S.FILES['AUTOMAPC.BIN']['tex']), 0)
    print(f'AUTOMAPC: marker label {w} px (Japanese 96 px)'); assert w <= 6 * 16 + 1, w
