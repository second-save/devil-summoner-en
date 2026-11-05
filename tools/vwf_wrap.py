"""Pixel-width word wrap for English text (VWF). Pages are split by [WAIT]/[CLR]; explicit [NL] kept.
Placeholders that the game expands (names, numbers) are counted as NAME_PX pixels."""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))
WIDTHS = list(open(os.path.join(HERE, '..', 'table', 'latin_font.widths'), 'rb').read())
BOX_PX, MAX_LINES, NAME_PX, TILE_PX = 318, 3, 64, 16
EXPANDS = {'NAME', '8006', '8007', '8016', '8017', '8018', '8019', '801B', '801C', '801F', '8010',
           '8012', '8013', '8014', '8015', '8022', '8024'}
TOK = re.compile(r'(\[[0-9A-Z]+\]|\{[0-9A-F]{4}\}| )')
def tok_px(t, zero=()):
    if t.startswith('['): return NAME_PX if t[1:-1] in EXPANDS and t[1:-1] not in zero else 0
    return sum(WIDTHS[ord(c) - 0x20] if 0x20 <= ord(c) < 0x7F else TILE_PX for c in t)
def wrap(text, max_words=None, box_px=None, max_lines=None, zero_codes=()):
    """Return (wrapped_text, warnings). max_words: limit of encoded words per line (demon talk grid = 20)."""
    from dstext import encode_text
    fits_words = lambda line: max_words is None or len(encode_text(line)) <= max_words
    BOX = box_px or BOX_PX; MAXL = max_lines or MAX_LINES
    warns = []
    parts = re.split(r'(\[(?:WAIT|CLR)\])', text)
    out = []
    for part in parts:
        if part in ('[WAIT]', '[CLR]'): out.append(part); continue
        lines = []
        for para in part.split('[NL]'):
            cur, cur_px = '', 0
            for t in [t for t in TOK.split(para) if t != '']:
                px = tok_px(t, zero_codes)
                if t == ' ' and cur == '': continue
                if (cur_px + px > BOX or not fits_words(cur + t)) and t != ' ':
                    lines.append(cur.rstrip()); cur, cur_px = t, px
                else: cur += t; cur_px += px
            lines.append(cur.rstrip())
        if len(lines) > MAXL and part.strip(): warns.append(f'{len(lines)} lines in one box: {part[:40]}...')
        out.append('[NL]'.join(lines))
    return ''.join(out), warns
