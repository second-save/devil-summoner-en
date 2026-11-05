#!/usr/bin/env python3
"""Build FONT16 tile -> Unicode table by matching glyph bitmaps against JIS-ordered KANJI.FON.
Output: table/font16.tbl  (hex=char, one per line; unmatched tiles get {XXXX})"""
import numpy as np, sys, os
def load(p):
    d = np.frombuffer(open(p,'rb').read(), dtype='>u2')
    g = d[:len(d)//16*16].reshape(-1,16)
    bits = ((g[:,:,None] >> np.arange(15,-1,-1)) & 1).astype(np.int8)
    return bits.reshape(len(g), 256)
f16 = load('extracted/FONT16.FON'); kj = load('extracted/KANJI.FON')
def jis_char(i):
    ku, ten = i//94 + 1, i%94 + 1
    try: return bytes([0x20+ku+0x80, 0x20+ten+0x80]).decode('euc_jp')
    except: return None
kchars = [jis_char(i) for i in range(len(kj))]
valid = np.array([c is not None and kj[i].any() for i,c in enumerate(kchars)])
kjv = kj[valid]; kcv = [c for c,v in zip(kchars, valid) if v]
# hamming distance via dot products
A = f16.astype(np.int32); B = kjv.astype(np.int32)
dist = A.sum(1)[:,None] + B.sum(1)[None,:] - 2 * A @ B.T
best = dist.argmin(1); bd = dist.min(1)
os.makedirs('table', exist_ok=True)
stats = {'exact':0,'near':0,'none':0}
with open('table/font16.tbl','w') as o, open('work/match_report.txt','w') as r:
    for i in range(len(f16)):
        if not f16[i].any():
            ch = ' ' if i == 0 else f'{{{i:04X}}}'
        elif bd[i] == 0: ch = kcv[best[i]]; stats['exact'] += 1
        elif bd[i] <= 12: ch = kcv[best[i]]; stats['near'] += 1; r.write(f'{i:04X} {ch} d={bd[i]}\n')
        else: ch = f'{{{i:04X}}}'; stats['none'] += 1; r.write(f'{i:04X} ?? best={kcv[best[i]]} d={bd[i]}\n')
        o.write(f'{i:04X}={ch}\n')
print(stats)
# --- manual overrides (Latin set uses a different style than KANJI.FON) ---
lines = open('table/font16.tbl').read().splitlines()
tbl = dict(l.split('=', 1) for l in lines)
ov = {}
for i, c in enumerate('0123456789'): ov[1+i] = c
for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'): ov[0x0B+i] = c
for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'): ov[0x25+i] = c
ov.update({0xC2: '{10}', 0xC3: '{11}', 0xC4: '{12}', 0x5E1: '祟'})
for k, v in ov.items(): tbl[f'{k:04X}'] = v
open('table/font16.tbl', 'w').write(''.join(f'{k}={v}\n' for k, v in tbl.items()))
print('overrides applied')
# --- tiles whose KANJI.FON slot holds a custom kanji (Greek slots reused), verified visually ---
tbl = dict(l.split('=', 1) for l in open('table/font16.tbl', encoding='utf-8').read().splitlines())
for k, v in {0x17C: '痺', 0x579: '踪', 0x57A: '祠', 0x59C: '國', 0x59F: '彌', 0x5A0: '礒', 0x5BC: '拉',
             0x74F: '{074F}'}.items():
    tbl[f'{k:04X}'] = v
open('table/font16.tbl', 'w', encoding='utf-8').write(''.join(f'{k}={v}\n' for k, v in tbl.items()))

# --- FONT12.FON table (12x12 font, Devil Analyzer UI). 0x00-0xBF shares FONT16's layout. ---
f12 = {int(k, 16): v for k, v in tbl.items() if int(k, 16) < 0xC0}
f12[0xB6] = '＿'
for i, c in enumerate('▮?●◎◇＞／、〜＜（），'): f12[0xC0 + i] = c
f12[0xC1] = '{00C1}'
for k in range(0xCD, 0x100): f12[k] = tbl[f'{k:04X}']
rows = {0x100: ['…','“','”','「','」','『','』','＝','％','｜','○','※','＋','−','×','÷','{10}','{11}','{12}','◀','▶','＞','＜','―','{Lv}','{L}','{R}','▲','▼','＊','＊','＊'],
        0x120: ['＊']*8 + list('魔神女秘破壊地母鬼邪死幻妖精夜王大天使堕龍霊鳥凶'),
        0x140: list('獣聖珍御魂幽悪屍樹虫外道英雄造何合体目最後足本剣出名称記号始見方'),
        0x160: list('種類知誰身検索前法則可能通常表一覧示並変更族結果不基現元同力組存'),
        0x180: list('在色青白赤属性十字内容左右上下選択以省略形仲順高低五音終了晶誕生'),
        0x1A0: list('位召喚士中仮人間飛別化特殊向') + ['＊', '＊']}
for base, chars in rows.items():
    assert len(chars) in (16, 32), (hex(base), len(chars))
    for i, c in enumerate(chars): f12[base + i] = c
open('table/font12.tbl', 'w', encoding='utf-8').write(''.join(f'{k:04X}={f12[k]}\n' for k in sorted(f12)))
print('font12 table:', len(f12), 'entries')
