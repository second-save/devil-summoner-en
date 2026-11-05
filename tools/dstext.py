"""Shared text codec for Devil Summoner (Saturn). Text = big-endian 16-bit FONT16 tile indices.
Control codes (>=0x8000) are written as [XXXX]; unmapped tiles as {XXXX}."""
import os, re, struct
HERE = os.path.dirname(os.path.abspath(__file__))
TBL = os.path.join(HERE, '..', 'table', 'font16.tbl')
CTRL_NAMES = {0x8000: 'END', 0x8001: 'NL', 0x8002: 'CLR', 0x8003: 'WAIT', 0x8023: 'NAME'}
def load_table():
    dec = {}
    for line in open(TBL, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line: continue
        k, v = line.split('=', 1)
        dec[int(k, 16)] = v
    enc = {}
    for k, v in dec.items():
        if v not in enc and not (v.startswith('{') and v.endswith('}') and len(v) == 6): enc[v] = k
    return dec, enc
DEC, ENC = load_table()
# ASCII punctuation typed by translators -> existing full-width tiles (until an English font is built)
for a, f in {' ': ' ', ':': '：', '-': '−', '!': '！', '?': '？', '.': '．', ',': '，', "'": '’',
             '"': '”', '(': '（', ')': '）', '/': '／', '&': '＆', '%': '％', '=': '＝', '+': '＋',
             '#': '＃', '$': '＄', '~': '〜', '<': '＜', '>': '＞', '*': '＊', '…': '…'}.items():
    if f in ENC: ENC.setdefault(a, ENC[f])
def decode_words(words):
    out = []
    for x in words:
        if x >= 0x8000:
            n = CTRL_NAMES.get(x)
            out.append(f'[{n}]' if n else f'[{x:04X}]')
        elif x in DEC: out.append(DEC[x])
        else: out.append(f'{{{x:04X}}}')
    return ''.join(out)
TOKEN = re.compile(r'\[([0-9A-Z]+)\]|\{([0-9A-F]{4})\}|\{(\d\d)\}|(.)', re.S)
def encode_text(s, vwf=True):
    """Inverse of decode_words. With vwf=True (default) printable ASCII is packed two characters per
    word (0x2020-0x7E7E, high byte first, odd tail padded with 0x00) for the VWF patch; other
    characters map to FONT16 tiles. Raises KeyError for characters missing from the table."""
    rev_ctrl = {v: k for k, v in CTRL_NAMES.items()}
    words = []; run = []
    def flush():
        for i in range(0, len(run), 2):
            hi = ord(run[i]); lo = ord(run[i + 1]) if i + 1 < len(run) else 0
            words.append(hi << 8 | lo)
        run.clear()
    for m in TOKEN.finditer(s):
        c, raw, two, ch = m.groups()
        if ch is not None and vwf and 0x20 <= ord(ch) < 0x7F:
            run.append(ch); continue
        flush()
        if c is not None: words.append(rev_ctrl[c] if c in rev_ctrl else int(c, 16))
        elif raw is not None: words.append(int(raw, 16))
        elif two is not None: words.append(ENC['{' + two + '}'])
        else: words.append(ENC[ch])
    flush()
    return words
def decode_any(words):
    """decode_words that also understands packed ASCII pairs."""
    out = []
    for x in words:
        if 0x2000 <= x < 0x8000: out.append(chr(x >> 8) + (chr(x & 0xFF) if x & 0xFF else ''))
        else: out.append(decode_words([x]))
    return ''.join(out)
