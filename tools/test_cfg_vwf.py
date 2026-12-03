"""CONFIG-screen VWF tests: original vs patched label drawing in the SH-2 emulator, plus a preview."""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh2emu import SH2
import cfg_vwf_patch, vwf_patch
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CFG = open(os.path.join(ROOT, 'extracted/CFG_SET.BIN'), 'rb').read()
RECS, TEXW, SP = 0x060625C0, 128, 0x060FFF00
LABEL_OFS = [0x9E2A + 16 * i for i in range(1, 19)]
def latin_font(names=False):
    import font_build
    return font_build.build_font(names=names)
def draw_labels(cfg, labels, color=0x7FFF):
    """labels: list of (words, length). Returns VDP1 texture bytes per label."""
    cpu = SH2(); cpu.load(0x06020000, cfg); cpu.load(0x0021A000, latin_font())
    for i in range(len(labels)):
        rec = RECS + (i + 1) * 16
        cpu.ww(rec, TEXW); cpu.ww(rec + 2, 17); cpu.ww(rec + 12, (0x1000 + i * TEXW * 17 * 2) // 8)
    out = []
    for i, (words, n) in enumerate(labels):
        s = 0x060F0000; cpu.load(s, struct.pack('>%dH' % len(words), *words))
        cpu.wl(SP, 0); cpu.wl(SP + 4, i + 1); cpu.wl(SP + 8, RECS)
        cpu.call(0x06027E74, s, n, color, 0, sp=SP)
        o = 0x1000 + i * TEXW * 17 * 2; out.append(bytes(cpu.vdp1[o:o + TEXW * 17 * 2]))
    return out
def jp_labels():
    out = []
    for i, off in enumerate(LABEL_OFS):
        n = struct.unpack_from('>H', CFG, 0x9E04 + 2 * i)[0]
        out.append((list(struct.unpack_from('>8H', CFG, off)), n))
    return out
def to_png(textures, path, scale=3):
    from PIL import Image
    img = Image.new('RGB', (TEXW, 18 * len(textures)), (60, 60, 70))
    for k, t in enumerate(textures):
        for y in range(17):
            for x in range(TEXW):
                v = struct.unpack_from('>H', t, (y * TEXW + x) * 2)[0]
                if v == 0x8000: img.putpixel((x, k * 18 + y), (0, 0, 0))
                elif v: img.putpixel((x, k * 18 + y), (240, 240, 240))
    img.resize((img.width * scale, img.height * scale), Image.NEAREST).save(path)
if __name__ == '__main__':
    patched = cfg_vwf_patch.build(CFG)
    a, b = draw_labels(CFG, jp_labels()), draw_labels(patched, jp_labels())
    row = TEXW * 2   # the patch draws glyphs one row higher (cfg_vwf_patch FONT_LIT); otherwise identical
    for x, y in zip(a, b):
        assert x[:row] == bytes(row) and y == x[row:] + bytes(row), 'Japanese labels differ'
    print('CONFIG: all 18 Japanese labels pixel-identical to original, one row higher')
    to_png(b, os.path.join(ROOT, 'work/cfg_jp.png'))

def english_preview(path):
    import patch_cfg
    cfg = open(os.path.join(ROOT, 'work/CFG_SET.BIN'), 'rb').read()
    labels = []
    for off, slot, cnt, jp, en in patch_cfg.FIELDS:
        n = struct.unpack_from('>H', cfg, cnt)[0] if cnt else slot
        labels.append((list(struct.unpack_from(f'>{slot}H', cfg, off)), n))
    to_png(draw_labels(cfg, labels), path)
