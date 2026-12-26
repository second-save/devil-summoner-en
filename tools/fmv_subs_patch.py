#!/usr/bin/env python3
"""BGDATA/START2.CPK (new-game intro: TV news voice-over in the hero's room): English subtitles burned in.

The file is Sega FILM: 320x224 Cinepak at 12 fps + 44.1 kHz mono PCM. ffmpeg decodes it, the lines are drawn
with Pixel Operator (black outline), and ffmpeg's cinepak encoder + film_cpk muxer (which writes Sega's extra
2-byte cvid header) re-encode the video. Only the new video chunks are kept: they are spliced into the original
file, so header, audio chunks and chunk order stay as shipped, and the bytes read by each point of the
movie never exceed the original's (rate control per GOP, see build).
usage: fmv_subs_patch.py OUT.CPK [--frames DIR]   (DIR: PNGs of the decoded patched file, for checking)"""
import concurrent.futures, os, struct, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FILE = 'BGDATA/START2.CPK'
W, H, FPS = 320, 224, 12
FONT = os.path.join(ROOT, 'table/fonts/PixelOperator.ttf')
QS = (8, 12, 16, 20, 24, 28, 34, 40, 50, 60)   # ffmpeg -q:v for cinepak, best first; each GOP takes the best that fits
# (start s, end s, lines). Transcript and timings: whisper large-v3, two passes agree, no Japanese text on disc.
# Heard どうやら起こった連続殺人事件 makes no sense; read as 同夜 ("the same night"), the closest fit.
SUBS = [
    (1.0, 2.5, ['And now for our next story.']),
    (3.1, 7.4, ['There are still no clues to the mysterious',
                'creature sighted all over the city last night,']),
    (7.4, 10.8, ['and local residents are growing uneasy.']),
    (11.7, 17.6, ['Some eyewitnesses say the creature looked',
                  'like a demon out of Western legend.']),
    (17.8, 19.7, ['The search of the scenes continues.']),
    (20.4, 26.2, ['Investigators also suspect a link to the',
                  'serial murders committed that same night,']),
    (26.4, 29.6, ['and are urging local residents to stay alert.']),
]
MARGIN, LINE, BOTTOM = 16, 15, 206   # safe-area margin, line pitch, baseline row of the last line

def parse(d):
    """FILM -> (header length, [(info1, info2, chunk bytes)])."""
    assert d[:4] == b'FILM' and d[0x30:0x34] == b'STAB'
    hl = struct.unpack_from('>I', d, 4)[0]; n = struct.unpack_from('>I', d, 0x3C)[0]
    out = []
    for i in range(n):
        off, ln, a, b = struct.unpack_from('>IIII', d, 0x40 + 16 * i)
        out.append((a, b, d[hl + off:hl + off + ln]))
    return hl, out

def draw(img, lines, font):
    dr = ImageDraw.Draw(img)
    for i, t in enumerate(lines):
        w = dr.textlength(t, font=font); assert w <= W - 2 * MARGIN, (t, w)
        x, y = (W - w) // 2, BOTTOM - LINE * (len(lines) - i)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1, 2):
                if dx or dy: dr.text((x + dx, y + dy), t, font=font, fill=(0, 0, 0))
        dr.text((x, y), t, font=font, fill=(255, 255, 255))

def build(orig):
    hl, chunks = parse(orig)
    vid = [c for c in chunks if c[0] != 0xFFFFFFFF]
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'film_cpk', '-i', '-', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         input=orig, capture_output=True, check=True).stdout
    fs = W * H * 3; assert len(raw) == fs * len(vid), (len(raw), len(vid))
    font = ImageFont.truetype(FONT, 16); frames = bytearray()
    for i in range(len(vid)):
        img = Image.frombytes('RGB', (W, H), raw[i * fs:(i + 1) * fs]); t = i / FPS
        for s, e, lines in SUBS:
            if s <= t < e: draw(img, lines, font)
        frames += img.tobytes()
    # each GOP of the original (keyframe to keyframe) is encoded on its own at every quality, so its first frame
    # is a keyframe and any GOP can take any quality
    keys = [i for i, (a, _, _) in enumerate(vid) if not a & 0x80000000]; bounds = keys + [len(vid)]
    def encode(job):
        g, q = job; tmp = os.path.join(td, f'{g}_{q}.cpk')
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                            '-i', '-', '-c:v', 'cinepak', '-q:v', str(q), '-g', '1000', '-min_strips', '2', '-max_strips', '2',
                            '-f', 'film_cpk', '-y', tmp], input=bytes(frames[bounds[g] * fs:bounds[g + 1] * fs]), check=True)
        new = parse(open(tmp, 'rb').read())[1]; os.remove(tmp)   # the muxer needs a seekable file
        assert len(new) == bounds[g + 1] - bounds[g] and not new[0][0] & 0x80000000, (g, q)
        return job, sega_style([c for _, _, c in new])
    with tempfile.TemporaryDirectory() as td, concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as ex:
        seg = dict(ex.map(encode, [(g, q) for g in range(len(keys)) for q in QS]))
    enc = {q: [c for g in range(len(keys)) for c in seg[g, q]] for q in QS}
    # rate control: per GOP, the best quality that keeps the bytes read so far (audio + video, counted at each
    # audio chunk) within the original's. The original is constant-rate (~70 KB per 0.5 s) and the game streams
    # it from the CD while playing; never reading ahead of it keeps the player's buffer as it was.
    order = []   # (is audio, index) in file order
    for a, _, c in chunks: order.append((a == 0xFFFFFFFF, len(order) if a == 0xFFFFFFFF else sum(1 for x in order if not x[0])))
    def cum(sizes):   # cumulative bytes at every audio chunk, plus the total
        out_, t = [], 0
        for aud, i in order:
            if aud: out_.append(t); t += len(chunks[i][2])
            else: t += sizes[i]
        return out_ + [t]
    limit = cum([len(c) for _, _, c in vid])
    fits = lambda p: all(n <= o for n, o in zip(cum([len(enc[p[i]][i]) for i in range(len(vid))]), limit))
    for worst in QS:   # lowest worst-case quality first, then the best per GOP that leaves the rest feasible at it
        pick = [worst] * len(vid)
        if not fits(pick): continue
        for g in range(len(keys)):
            for q in QS[:QS.index(worst)]:
                trial = pick[:]; trial[bounds[g]:bounds[g + 1]] = [q] * (bounds[g + 1] - bounds[g])
                if fits(trial): pick = trial; break
        break
    else: raise AssertionError(f'does not fit even at q {QS[-1]}')
    out, vi = [], 0
    for a, b, c in chunks:
        if a == 0xFFFFFFFF: out.append((a, b, c)); continue
        out.append((a, b, enc[pick[vi]][vi])); vi += 1   # keyframe flags stay the original's
    head = bytearray(orig[:hl]); off = 0
    for i, (a, b, c) in enumerate(out):
        struct.pack_into('>IIII', head, 0x40 + 16 * i, off, len(c), a, b); off += len(c)
    data = bytes(head) + b''.join(c for _, _, c in out)
    assert len(data) <= len(orig)
    print('fmv_subs_patch: q per GOP', ' '.join(str(pick[k]) for k in keys), file=sys.stderr)
    return data

def strips(c):
    """Sega cvid frame (10-byte header + 2 pad bytes) -> [(strip header, [(chunk id, chunk data)])]."""
    assert struct.unpack_from('>I', c, 0)[0] & 0xFFFFFF == len(c) - 8, 'not a Sega FILM cvid frame'
    out, p = [], 12
    for _ in range(struct.unpack_from('>H', c, 8)[0]):
        ssz = struct.unpack_from('>H', c, p + 2)[0]; q, ch = p + 12, []
        while q < p + ssz:
            csz = struct.unpack_from('>I', c, q)[0] & 0xFFFFFF
            ch.append((c[q], c[q + 4:q + csz])); q += csz
        out.append((c[p:p + 12], ch)); p += ssz
    return out

def coded(blocks, key):
    """(V4?, data) per block -> a 0x30 (key: one flag bit per block) or 0x31 (inter: 'updated' bit, always 1, then
    the V4 bit) body. Flag words are read when the decoder runs out of bits, so each goes where that happens."""
    out, pos, n = bytearray(), 0, 32
    def bit(v):
        nonlocal pos, n
        if n == 32: pos = len(out); out.extend(bytes(4)); n = 0
        if v: out[pos + n // 8] |= 0x80 >> (n % 8)
        n += 1
    for v4, data in blocks:
        if not key: bit(1)
        bit(v4); out.extend(data)
    return bytes(out)

def sega_style(gop):
    """Rewrite one GOP of ffmpeg Cinepak frames into the layout of Sega's own files, which the Saturn player
    decodes in time: only the keyframe's first strip loads full codebooks (0x20/0x22); every other strip sends
    the entries that changed (0x21/0x23, per ffmpeg's codebook semantics: a keyframe strip starts from the strip
    above, an inter strip from its own last one); strip ids 0x10 then 0x11; no V1-only (0x32) chunks and no 0x30
    in inter frames: both become the 0x30 / 0x31 form (see coded); every chunk padded to a multiple of 4 bytes.
    The decoded picture is unchanged (checked with ffmpeg). The padding is what matters: unpadded chunks played
    several times too slow with broken blocks in Ymir (the SH-2 decoder reads longs), padded ones play right."""
    out, state = [], {}
    for fi, c in enumerate(gop):
        key = not c[0] & 1; assert key or fi, 'GOP must start with a keyframe'   # ffmpeg may add more
        body = b''
        for si, (sh, ch) in enumerate(strips(c)):
            if key and si > 0: state[si] = {k: v[:] for k, v in state[si - 1].items()}   # keyframe: inherit
            cur = state.setdefault(si, {0x20: [None] * 256, 0x22: [None] * 256})
            y0, x0, y1, x1 = struct.unpack_from('>4H', sh, 4); nb = (y1 - y0) // 4 * ((x1 - x0) // 4)
            sb = b''
            for cid, d in ch:
                assert cid not in (0x21, 0x23), 'ffmpeg wrote a partial codebook'
                if cid in (0x20, 0x22):
                    base, new = cur[cid], cur[cid][:]
                    for i in range(len(d) // 6): new[i] = d[6 * i:6 * i + 6]
                    if key and si == 0: data = d; cid_out = cid
                    else:
                        cid_out, data = cid | 1, b''
                        last = max([i for i in range(256) if new[i] != base[i]], default=-1)
                        for g in range(0, max(last + 1, 1), 32):
                            m = sum(0x80000000 >> b for b in range(32) if new[g + b] != base[g + b])
                            data += struct.pack('>I', m) + b''.join(new[g + b] for b in range(32) if m & (0x80000000 >> b))
                    cur[cid] = new; cid, d = cid_out, data
                elif cid in (0x30, 0x32) and (cid == 0x32 or not key):   # every block coded: (V4?, data)
                    blocks, p, m = [], 0, 0
                    for _ in range(nb):
                        if cid == 0x32: blocks.append((0, d[p:p + 1])); p += 1; continue
                        if not m: flag = struct.unpack_from('>I', d, p)[0]; p += 4; m = 0x80000000
                        v4 = bool(flag & m); m >>= 1; blocks.append((v4, d[p:p + (4 if v4 else 1)])); p += 4 if v4 else 1
                    assert p == len(d), (p, len(d))
                    d, cid = coded(blocks, key), 0x30 if key else 0x31
                assert cid in (0x20, 0x22, 0x30) if key and si == 0 else cid in (0x21, 0x23, 0x30 if key else 0x31), hex(cid)
                d += bytes(-len(d) % 4)   # Sega pads every chunk to 4 bytes (the SH-2 reads longs); unpadded stalls
                sb += struct.pack('>I', cid << 24 | len(d) + 4) + d
            sid = b'\x10\x00' if key and si == 0 else b'\x11\x00'
            body += sid + struct.pack('>H', len(sb) + 12) + sh[4:] + sb
        hdr = bytearray(c[:12]); struct.pack_into('>I', hdr, 0, c[0] << 24 | len(body) + 4)   # frame length - 8
        out.append(bytes(hdr) + body)
    return out

if __name__ == '__main__':
    data = build(open(os.path.join(ROOT, 'extracted', FILE), 'rb').read())
    open(sys.argv[1], 'wb').write(data); print(sys.argv[1], len(data))
    if '--frames' in sys.argv:
        d = sys.argv[sys.argv.index('--frames') + 1]; os.makedirs(d, exist_ok=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', sys.argv[1], '-vf', 'fps=2', os.path.join(d, 'f_%03d.png')], check=True)
