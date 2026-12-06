#!/usr/bin/env python3
"""Title logo in English: 真・女神転生 デビルサマナー -> SHIN MEGAMI TENSEI / DEVIL SUMMONER.

- TESTLOGO.COF: the finished title screen, one VDP2 RGB888 bitmap 352x240 (4 bytes a pixel, 0x80BBGGRR).
  The Japanese lettering lies over the dimmed yin-yang face. The face without text is the last frame of
  TAITLFIX.CPK (Sega FILM / Cinepak, 180x160, decoded with ffmpeg): placed at (86, 38) and scaled per channel it
  matches the bitmap to a mean squared error of ~3, so every lettering pixel (differs from it by more than LIFT)
  is restored from it, then the English is drawn: Trattatello (macOS), stretched to the original's height, the
  original's purple-to-white gradient (sampled per row) and red, with a dark drop shadow. The ™ is kept.
- TITLE.BIN 0x1ce64: the 120x28 8bpp sprite of 真・女神転生 that sweeps in during the intro (palette after it:
  index 2 = 0x801F red, 3 = 0x801D), and 0x16644: the 288x53 8bpp デビルサマナー (194-colour palette after it, ends
  at (33, 52) on screen): redrawn with the same English, colours mapped to the nearest palette entry.
The 悪魔召喚師 diamonds are kept: a decorative kanji subtitle (= "devil summoner")."""
import os, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
FONT = '/System/Library/Fonts/Supplemental/Trattatello.ttf'
W, H, FACE_AT, LIFT = 352, 240, (86, 38), 24
TOP = dict(text='SHIN MEGAMI TENSEI', box=(112, 34, 240, 52))        # x0, y0, x1, y1 exclusive
MAIN = dict(text='DEVIL SUMMONER', box=(40, 60, 298, 105))
TM = (298, 96, 322, 112)                                               # left untouched
GRAD = [(0.0, (100, 12, 140)), (0.25, (108, 20, 225)), (0.45, (90, 42, 247)), (0.7, (92, 70, 245)),
        (0.85, (181, 196, 240)), (1.0, (242, 240, 246))]               # original logo, top -> bottom
RED = (222, 0, 0)
SPRITE, SW, SH = 0x1ce64, 120, 28
SWEEP, WW, WH, WAT, NPAL = 0x16644, 288, 53, (33, 52), 194   # デビルサマナー sprite: size, final screen pos, palette size

def text_alpha(text, w, h):
    """Coverage 0..1 of text stretched to exactly w x h."""
    f = ImageFont.truetype(FONT, 200); b = ImageDraw.Draw(Image.new('L', (1, 1))).textbbox((0, 0), text, font=f)
    im = Image.new('L', (b[2] - b[0] + 8, b[3] - b[1] + 8)); ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), text, font=f, fill=255)
    return np.asarray(im.crop(im.getbbox()).resize((w, h), Image.LANCZOS), float) / 255

def face():
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(ROOT, 'extracted/TAITLFIX.CPK'), os.path.join(d, 'f%03d.png')], check=True)
        last = sorted(os.listdir(d))[-1]
        return np.asarray(Image.open(os.path.join(d, last)).convert('RGB'), float)

def clean(T):
    """The bitmap with its lettering replaced by the movie's face."""
    F = face(); x, y = FACE_AT; fh, fw = F.shape[:2]
    R = np.zeros_like(T); R[y:y + fh, x:x + fw] = F
    ref = (slice(160, 200), slice(100, 250))                           # face below the lettering
    g = (T[ref] * R[ref]).sum((0, 1)) / np.maximum((R[ref] ** 2).sum((0, 1)), 1)
    R = (R * g).clip(0, 255)
    assert ((T[ref] - R[ref]) ** 2).mean() < 10, 'face does not line up'
    diff = np.abs(T - R).max(2) > LIFT; diff[114:] = False             # lettering only (diamonds below 114)
    x0, y0, x1, y1 = TM; diff[y0:y1, x0:x1] = False
    m = diff.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): m |= np.roll(np.roll(diff, dy, 0), dx, 1)
    assert 4000 < diff.sum() < 12000, diff.sum()
    out = T.copy(); out[m] = R[m]
    return out

def paint(img, alpha, box, colour_rows):
    x0, y0, x1, y1 = box; a = alpha[..., None]
    sa = np.zeros((y1 - y0 + 1, x1 - x0 + 1)); sa[1:, 1:] = alpha            # drop shadow (+1, +1), 70% black
    img[y0:y1 + 1, x0:x1 + 1] *= (1 - 0.7 * sa[..., None])
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + colour_rows[:, None, :] * a

def gradient(h):
    ts, cs = zip(*GRAD); t = np.linspace(0, 1, h)
    return np.stack([np.interp(t, ts, [c[k] for c in cs]) for k in range(3)], 1)

def build_testlogo(data):
    raw = np.frombuffer(data, 'u1').reshape(H, W, 4)
    assert (raw[:, :, 0] == 0x80).all()
    img = clean(raw[:, :, [3, 2, 1]].astype(float))
    for spec, colours in ((TOP, lambda h: np.tile(RED, (h, 1)).astype(float)), (MAIN, gradient)):
        x0, y0, x1, y1 = spec['box']
        paint(img, text_alpha(spec['text'], x1 - x0, y1 - y0), spec['box'], colours(y1 - y0))
    out = raw.copy(); out[:, :, [3, 2, 1]] = img.round().clip(0, 255).astype('u1')
    return out.tobytes()

def build_title(data):
    d = bytearray(data)
    assert d[SPRITE + SW * SH + 2:SPRITE + SW * SH + 6] == bytes.fromhex('8000801f'), 'palette not after the sprite'
    old = np.frombuffer(bytes(d[SPRITE:SPRITE + SW * SH]), 'u1')
    assert set(old.tolist()) <= {0, 2, 3, 4} and (old == 2).sum() > 400
    a = np.zeros((SH, SW)); a[8:20, 2:118] = text_alpha(TOP['text'], 116, 12)
    idx = np.where(a > 0.55, 2, np.where(a > 0.3, 3, 0)).astype('u1')
    d[SPRITE:SPRITE + SW * SH] = idx.tobytes()
    # the gradient デビルサマナー that sweeps in: same English, at its place on the final screen, nearest palette colour
    n = WW * WH; old = np.frombuffer(bytes(d[SWEEP:SWEEP + n]), 'u1')
    assert old.max() == NPAL - 1 and d[SWEEP + n:SWEEP + n + 4] == bytes.fromhex('00008000')
    pal = np.frombuffer(bytes(d[SWEEP + n:SWEEP + n + 2 * NPAL]), '>u2').astype(int)
    rgb = np.stack([(pal & 31) << 3, (pal >> 5 & 31) << 3, (pal >> 10 & 31) << 3], 1).astype(float); rgb[0] = 1e9   # 0 = transparent
    x0, y0, x1, y1 = MAIN['box']; ox, oy = x0 - WAT[0], y0 - WAT[1]; assert oy + y1 - y0 <= WH and ox + x1 - x0 <= WW
    a = text_alpha(MAIN['text'], x1 - x0, y1 - y0); col = gradient(y1 - y0)[:, None, :] * np.minimum(1, a[..., None] * 1.5)
    near = ((col[..., None, :] - rgb[None, None]) ** 2).sum(-1).argmin(-1)
    new = np.zeros((WH, WW), 'u1'); new[oy:oy + y1 - y0, ox:ox + x1 - x0] = np.where(a > 0.3, near, 0)
    d[SWEEP:SWEEP + n] = new.tobytes()
    return bytes(d)

if __name__ == '__main__':   # preview: title_logo_patch.py out.png
    import sys
    t = np.frombuffer(build_testlogo(open(os.path.join(ROOT, 'extracted/TESTLOGO.COF'), 'rb').read()), 'u1').reshape(H, W, 4)
    s = np.frombuffer(build_title(open(os.path.join(ROOT, 'extracted/TITLE.BIN'), 'rb').read())[SPRITE:SPRITE + SW * SH], 'u1').reshape(SH, SW)
    o = Image.new('RGB', (W, H + SH + 4)); o.paste(Image.fromarray(t[:, :, [3, 2, 1]].copy()), (0, 0))
    o.paste(Image.fromarray((s > 0).astype('u1') * 220).convert('RGB'), (0, H + 4))
    o.resize((W * 3, (H + SH + 4) * 3), Image.NEAREST).save(sys.argv[1])
