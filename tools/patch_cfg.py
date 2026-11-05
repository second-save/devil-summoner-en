#!/usr/bin/env python3
"""Translate the CONFIG screen (CFG_SET.BIN) and apply its VWF patch (cfg_vwf_patch.py).
usage: patch_cfg.py extracted/CFG_SET.BIN out/CFG_SET.BIN

Label slots (tile words, 0000 = blank; English is packed 2 ASCII chars per word):
  page 1: 0x9E3A + 16*i, 8-word slots, word count in the table at 0x9E02 + 2*idx (idx 1..18)
  page 2: 0x9F6A (9 words), 0x9F7C, 0x9F8E (4 words, counts are code immediates -> pad with 0000)
          magic order 0x9FA0 + 10*i (4 x 5 words), item order 0x9FC8 + 10*i (3 x 5 words)
Every label is drawn into its own VDP1 texture sized for the Japanese text, so the English pixel
width must stay <= original word count x 16 px (checked here)."""
import sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dstext import encode_text, decode_words
import cfg_vwf_patch
WIDTHS = list(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'table', 'latin_font.widths'), 'rb').read())
# (offset, slot words, count-table address or None, japanese, english)
P1 = [('バトルメッセージ', 'Message Speed'), ('オートマッピング', 'Auto Mapping'), ('パーティーパネル', 'Party Panel'),
      ('デビルアナライズ', 'Devil Analyze'), ('サウンド', 'Sound'), ('魔法の表示順序', 'Magic Order'),
      ('ITEM表示順序', 'Item Order'), ('速い', 'Fast'), ('普通', 'Norm'), ('遅い', 'Slow'),
      ('固定', 'Fixed'), ('フリー', 'Free'), ('グラフ', 'Graph'), ('MAX', 'MAX'), ('通常表示', 'Normal'),
      ('逆順表示', 'Reverse'), ('ステレオ', 'Stereo'), ('モノラル', 'Mono')]
FIELDS = [(0x9E2A + 16 * (i + 1), 8, 0x9E02 + 2 * (i + 1), jp, en) for i, (jp, en) in enumerate(P1)]
FIELDS += [(0x9F6A, 9, None, 'コントロールパッド', 'Controller'), (0x9F7C, 4, None, 'ノーマル', 'Normal'),
           (0x9F8E, 4, None, 'カスタム', 'Custom')]
FIELDS += [(0x9FA0 + 10 * i, 5, None, jp, en) for i, (jp, en) in
           enumerate([('回復', 'Healing'), ('補助・特殊', 'Support'), ('攻撃', 'Attack'), ('攻撃補助', 'Atk Boost')])]
FIELDS += [(0x9FC8 + 10 * i, 5, None, jp, en) for i, (jp, en) in
           enumerate([('消費タイプ', 'Consumable'), ('宝石', 'Gems'), ('装備タイプ', 'Equipment')])]
def px(words):
    t = 0
    for w in words:
        if w >= 0x2000:
            t += WIDTHS[(w >> 8) - 0x20] + (WIDTHS[(w & 0xFF) - 0x20] if w & 0xFF else 0)
        elif w: t += 16
    return t
def main(src, dst):
    d = bytearray(open(src, 'rb').read())
    for off, slot, cnt, jp, en in FIELDS:
        cur = list(struct.unpack_from(f'>{slot}H', d, off))
        assert decode_words(cur).strip(' ') == jp, (hex(off), decode_words(cur), jp)
        orig_n = struct.unpack_from('>H', d, cnt)[0] if cnt else slot
        limit = orig_n * 16
        w = encode_text(en)
        assert len(w) <= slot, (en, 'too many characters')
        assert px(w) <= limit, f'"{en}" is {px(w)} px, texture holds {limit} px'
        struct.pack_into(f'>{slot}H', d, off, *(w + [0] * (slot - len(w))))
        if cnt: struct.pack_into('>H', d, cnt, len(w))
        print(f'  {jp:10s} -> {en:14s} {px(w):3d}/{limit} px')
    d = cfg_vwf_patch.build(bytes(d))
    os.makedirs(os.path.dirname(dst) or '.', exist_ok=True)
    open(dst, 'wb').write(d); print(f'patched {len(FIELDS)} labels + VWF')
if __name__ == '__main__': main(*sys.argv[1:3])
