#!/usr/bin/env python3
"""Bar menu names (Yarai Ginza bar): 16 records of 16 bytes (u32, 8-byte 8-bit-tile name, u16 price, ...),
one copy in EVENT.BIN and one in MSGR.COF. Same tile codes as ITEMNAME, so encoded with font_build.encode_name.
Descriptions are in SHOPSMP.EVE messages 790-805 (translated through script.csv).
TALK list: 6 records of 12 bytes (u32, 8-byte name; 0x00 is the space) right after, at TALK_OFF from the drinks."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from font_build import encode_name
TABLES = {'EVENT.BIN': 0x47404, 'MSGR.COF': 0x15EB4}
NAMES = [('かちわりロック', 'Rocks'), ('スパークミクサー', 'SparkMix'), ('クールスライダー', 'Slider'),
         ('かるこざかワイン', 'OK Wine'), ('ジン＆ビンガラ', 'GinBinga'), ('ナチュラルハイ', 'Nat.High'),
         ('アドレナルソーダ', 'Adrenal'), ('メグスリビア', 'EyeBeer'), ('ノーザンエチル', 'N.Ethyl'),
         ('ガムシロップ', 'GumSyrup'), ('バイオリキュール', 'Bio-Liq'), ('メタモルトニック', 'MetaMolt'),
         ('オーガスクイーズ', 'OgreSqz'), ('せいしゅねこまた', 'Nekomata'), ('マッハシトロン', 'MachCitr'),
         ('デモンズミネラル', 'DemonMin')]

TALK_OFF = 0x198   # EVENT.BIN 0x4759C / MSGR.COF 0x1604C
TALK = [('マスター', 'Master'), ('わかい おとこ', 'YoungMan'), ('ホワイトレディ', 'WhiteLdy'), ('おくの フタり', 'Couple'),
        ('わかい おんな', 'Woman'), ('すみの オンナ', 'Lady')]

def _kana():
    t = {}
    for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../table/font12.tbl'), encoding='utf-8'):
        k, _, v = l.rstrip('\n').partition('=')
        if v: t[int(k, 16)] = v
    return t

def build(name, data):
    d = bytearray(data); t = _kana(); base = TABLES[name]
    for i, (jp, en) in enumerate(NAMES):
        o = base + i * 16
        got = ''.join(t[b] for b in d[o:o + 8] if b)
        assert got == jp, f'{name} drink {i}: {got} != {jp}'
        d[o:o + 8] = encode_name(en)
    for i, (jp, en) in enumerate(TALK):
        o = base + TALK_OFF + i * 12 + 4
        got = ''.join(t[b] if b else ' ' for b in d[o:o + 8]).rstrip()
        assert got == jp, f'{name} talk {i}: {got} != {jp}'
        d[o:o + 8] = encode_name(en)
    return bytes(d)

if __name__ == '__main__':
    ex = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../extracted')
    for f in TABLES: build(f, open(os.path.join(ex, f), 'rb').read())
    print('ok')
