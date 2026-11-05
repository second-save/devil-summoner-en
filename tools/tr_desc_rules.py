#!/usr/bin/env python3
"""Rule-based translation of the formulaic item / spell descriptions (ITEMNAME/MAGNAME/BTL_HELP style).
Writes translations/desc_rules.json and prints anything it could not translate."""
import csv, json, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ELEM = {'火炎': 'Fire', '氷結': 'Ice', '電撃': 'Elec', '衝撃': 'Force', '念動': 'Psy', '破魔': 'Expel'}
TGT = {'敵1体': 'one foe', '敵1列全体': 'one row', 'すべての敵': 'all foes', '敵すべての敵': 'all foes',
       '複数の敵': 'several foes', '敵全体': 'all foes'}
STAT = {'攻撃力': 'attack', '防御力': 'defense', '命中力': 'accuracy', '魔法威力': 'magic', '能力値': 'stats'}
ALLY = {'味方1体': 'one ally', '味方全員': 'all allies', '味方全体': 'all allies'}
CURE = {'毒の状態': 'poison', '混乱・至福・睡眠': 'panic/happy/sleep', '魅了': 'charm', '石化': 'stone',
        '沈黙': 'close', '麻痺': 'paralysis', '混乱・至福・睡眠・呪縛': 'panic/happy/sleep/bind'}
RESIST = {'物理攻撃': 'physical', '銃弾': 'guns', '火炎': 'fire', '衝撃': 'force', '念動': 'psy', '精神攻撃': 'mind',
          'すべての攻撃': 'all attacks', '火炎・氷結': 'fire & ice', '電撃・衝撃': 'elec & force', '刃物': 'blades'}
HEADER = [('特殊魔法行動', 'Sp. magic'), ('特殊物理行動', 'Sp. attack'), ('殊物理行動', 'Sp. attack'),
          ('攻撃アイテム', 'Attack item'), ('回復アイテム', 'Healing item'), ('防御アイテム', 'Defense item'),
          ('特殊アイテム', 'Special item'), ('通常アイテム', 'Normal item'), ('攻撃魔法', 'Attack spell'),
          ('攻撃補助', 'Debuff'), ('回復魔法', 'Healing spell'), ('防御魔法', 'Defense spell'),
          ('補助魔法', 'Support spell'), ('特殊魔法', 'Special spell'), ('バッドステータス', 'ailment'),
          ('敵・味方全体', 'everyone'), ('移動時・戦闘時', 'field/battle'), ('移動時', 'field'), ('戦闘時', 'battle'),
          ('前列／後列に攻撃', 'front/back'), ('前列／後列攻撃', 'front/back'), ('前列全体攻撃', 'front row'),
          ('全体攻撃', 'all foes'), ('前列全体', 'front row'), ('前列／後列', 'front/back'), ('敵全体', 'all foes'),
          ('全体', 'all'), ('単体', 'single'), ('前列', 'front'), ('術者', 'self')]
FLAVOR = {
 '妖精ピクシーの親愛がこもる': "Imbued with Pixie's affection",
 '魔獣ヘアリージャックの忠魂が主人を守る': "Hairy Jack's loyal soul guards you",
 '妖鳥タクヒの魂が宿る': "Houses the soul of Takuhi", '妖鬼ベルセルクの化身': 'Incarnation of Berserk',
 '龍王ヤマタノオロチの怒りが敵を打ち払う': "Orochi's fury smites your foes",
 '魔獣ネコマタ愛の結晶': "Nekomata's love, crystallized", '妖鬼ヤクシャが身を変じたもの': 'A Yaksha in another form',
 '鬼女ヨモツシコメの精魂がこもる': "Holds Shikome's spirit", '妖精ジャックフロスト 魂の結晶': "Jack Frost's crystallized soul",
 '妖精ジャックランタン 友情の魔晶変化': "Pyro Jack's friendship, crystallized",
 '妖精スプリガンの霊魂が宿る': "Houses Spriggan's soul", '鬼女ユキジョロウの情愛がこもる': "Imbued with Yukijoro's love",
 '地霊カワンチャが持ち主を守護する': 'Kawancha protects its wearer',
 '妖魔ガネーシャが持ち主を精神攻撃から守る': 'Ganesha wards off mind attacks', '妖魔テングが化けたもの': 'A Tengu in disguise',
 '魔獣ドゥンの闘気が宿る': "Holds Dun's fighting spirit", '神聖防具': 'Holy armor', '魔性防具': 'Cursed armor',
 '後列から攻撃可能': 'Usable from back row',
 'その大胆な色使いに 見た者は皆 息を飲む': 'Its bold colors leave viewers breathless',
 '作り手の愛が伝わる 美しいブロンズ像': "A lovely bronze full of its maker's love",
 'テーマは「くしゃみ」': 'Its theme: "A Sneeze"', '質素な中にも 光るものがある': 'Plain, yet somehow it shines',
 '肉体と精神に働きかける': 'Acts on body and mind', '深い血の色をした宝石': 'A gem the color of deep blood',
 '至福の愛をあらわす': 'Embodies blissful love', 'むらさき色のクリスタル': 'A purple crystal',
 'マリンブルーに輝く': 'Shines a marine blue', '平和とやさしさの女神': 'Goddess of peace and kindness',
 '魔をはらい邪を屈する': 'Banishes evil and subdues malice', '宝石の王': 'King of gems',
 '古来より魔除として用いられた': 'An ancient charm against evil', 'あざやかな緑の石': 'A vivid green stone',
 '慈愛の心を育む': 'Nurtures a loving heart', '母なる海の贈り物': 'A gift from Mother Sea',
 '鮮やかに燃え立つ': 'Burns brilliantly', '勇気と力のシンボル': 'Symbol of courage and strength',
 '繊細な表情を見せる': 'Shows delicate expressions', '情熱と神秘のメノウ': 'Agate of passion and mystery',
 '青く澄んだ輝きで': 'With its clear blue light', '危険を遠ざける神秘の石': 'A mystic stone that wards off danger',
 '苦悩を消し去る': 'Erases anguish', '希望の象徴': 'Symbol of hope', '黄金色に輝く': 'Shines golden',
 '知性の具現': 'Intellect made manifest', '生命力あふれる': 'Brimming with vitality', '戦士の守護石': "A warrior's guardian stone",
 'このりょういきは ほんらい ひょうじ': 'This area should not be', 'されません おかしいですね': 'displayed. How odd.',
 '敵のみ': 'Enemy only', 'ボスのみ': 'Boss only', 'ミテイ': 'TBD',
}
def line(s):
    s = s.strip()
    if s == '': return ''
    if s in FLAVOR: return FLAVOR[s]
    parts = s.split('／')
    if len(parts) > 1 and all(translate_phrase(p) for p in parts):
        return ' / '.join(translate_phrase(p) for p in parts)
    return translate_phrase(s)
def translate_phrase(s):
    if s in FLAVOR: return FLAVOR[s]
    m = re.fullmatch(r'(.+?)に([A-Z]+)の効果', s)
    if m and m.group(1) in TGT: return f'Inflicts {m.group(2).replace("PALYSE", "PALYZE")} on {TGT[m.group(1)]}'
    m = re.fullmatch(r'([A-Z]+)の効果', s)
    if m: return f'Inflicts {m.group(1).replace("PALYSE", "PALYZE")}'
    m = re.fullmatch(r'(.+?)に(複数回の)?(\S\S)系ダメージ', s)
    if m and m.group(1) in TGT and m.group(3) in ELEM:
        return f'{ELEM[m.group(3)]} damage to {TGT[m.group(1)]}' + (', multiple hits' if m.group(2) else '')
    m = re.fullmatch(r'(.+?)(?:に|へ)(大)?ダメージ', s)
    if m and m.group(1) in TGT: return f'{"Heavy d" if m.group(2) else "D"}amage to {TGT[m.group(1)]}'
    m = re.fullmatch(r'(.+?)を呪殺', s)
    if m and m.group(1) in TGT: return f'Death curse on {TGT[m.group(1)]}'
    m = re.fullmatch(r'(すべての敵|敵全体|味方全員|味方全体)の(.+)(アップ|ダウン)(?:・(.+)(アップ|ダウン))?', s)
    if m:
        who = "all foes'" if '敵' in m.group(1) else "allies'"
        def st(x): return ' & '.join(STAT[y] for y in x.split('・') if y in STAT) if all(y in STAT for y in x.split('・')) else None
        a = st(m.group(2))
        if a and not m.group(4): return f'{"Raises" if m.group(3) == "アップ" else "Lowers"} {who} {a}'
        if a and m.group(4) and st(m.group(4)):
            return f'{who.capitalize()} {a} {"up" if m.group(3) == "アップ" else "down"}, {st(m.group(4))} {"up" if m.group(5) == "アップ" else "down"}'
    m = re.fullmatch(r'(すべての敵|味方全員)の能力値(アップ|ダウン)を無効化', s)
    if m: return f"Cancels {'foes' if '敵' in m.group(1) else 'allies'}' stat {'boosts' if m.group(2) == 'アップ' else 'drops'}"
    m = re.fullmatch(r'(味方1体|味方全員)のHPを(少しだけ|中程度|MAXまで|完全|最大)回復', s)
    if m:
        amt = {'少しだけ': 'a little', '中程度': 'some', 'MAXまで': 'all', '完全': 'all', '最大': 'all'}[m.group(2)]
        return f'Restores {amt} HP to {ALLY[m.group(1)]}' if amt != 'all' else f'Fully restores {ALLY[m.group(1)]}' + ("'s HP" if m.group(1) == '味方1体' else "' HP")
    m = re.fullmatch(r'(味方1体|味方全員)の(.+)を治療', s)
    if m and m.group(2) in CURE: return f'Cures {CURE[m.group(2)]} ({ALLY[m.group(1)]})'
    m = re.fullmatch(r'(.+)に対する耐性', s)
    if m and m.group(1) in RESIST: return f'Resists {RESIST[m.group(1)]}'
    m = re.fullmatch(r'(火炎|電撃|氷結|念動)攻撃を吸収', s)
    if m: return f'Absorbs {ELEM[m.group(1)].lower()}'
    m = re.fullmatch(r'(火炎|氷結|念動)攻撃を1ターン無効化', s)
    if m: return f'Nullifies {ELEM[m.group(1)].lower()} for 1 turn'
    m = re.fullmatch(r'味方1体のMPを(\d+)回復', s)
    if m: return f'Restores {m.group(1)} MP to one ally'
    m = re.fullmatch(r'人間の「(.)(.?)」を1アップしHP完全回復', s)
    if m: return {'力': 'Str', '知': 'Int', '魔': 'Mag', '体': 'Vit', '速': 'Agi', '運': 'Luck'}[m.group(1)] + ' +1 (human), full HP'
    fixed = {'味方1体を復活': 'Revives one ally', '味方1体をHP最大で復活': 'Revives one ally with full HP',
             '味方1体をHP1／8で復活': 'Revives one ally with 1/8 HP', '味方1体をHP1／2で復活': 'Revives one ally with 1/2 HP',
             '味方全員のHPを最大回復し術者は死亡': 'Fully heals allies; caster dies',
             '破魔・呪殺・エナジードレインを1回防止': 'Blocks Expel/Death/Drain once',
             '物理攻撃を1ターン防ぎ敵に反射': 'Reflects physical for 1 turn', '魔法攻撃を1ターン防ぎ敵に反射': 'Reflects magic for 1 turn',
             '物理攻撃を1ターン防ぐ': 'Blocks physical for 1 turn', '死亡した味方1体を戦闘参加': 'A dead ally keeps fighting',
             'マグネタイトを消費しないで仲魔1体を召喚': 'Summons a demon with no MAG cost',
             'ダンジョンより脱出': 'Escape from a dungeon', '月1周の間 低レベル悪魔の出現を抑止': 'Repels weak demons for a lunar cycle',
             'パーティー周辺のマップを表示': 'Shows the map around you', '月1周の間 ダメージゾーンを無効化': 'No floor damage for a lunar cycle',
             '術者と属性の異なる者すべてにダメージ': 'Damages all of other alignments',
             '術者と属性の異なる者すべてに大ダメージ': 'Heavy damage to other alignments',
             'ロウ・ニュートラルの味方のHPを回復': 'Heals Law/Neutral allies', 'カオス・ニュートラルの味方のHPを回復': 'Heals Chaos/Neutral allies',
             '術者の命とひきかえに敵1体へ大ダメージ': 'Sacrifice self: heavy damage, 1 foe',
             '術者の命とひきかえに敵全体へ大ダメージ': 'Sacrifice self: heavy damage, all',
             '使用HPの3倍を回復': 'Recovers 3x the HP spent', '味方1体を完全回復': 'Fully restores one ally',
             '味方1体をMAX・HPの1／4回復': 'Restores 1/4 of max HP', 'MAX．HPを一時的に増加': 'Temporarily raises max HP',
             '戦闘から離脱': 'Escape from battle', '1回だけ「行動の記録」ができる': 'Lets you save once',
             '味方1体の変身を解く': "Undoes one ally's transformation",
             '敵全体の攻撃力アップ・防御力ダウン': 'Foes: attack up, defense down',
             '敵全体の防御力アップ・攻撃力ダウン': 'Foes: defense up, attack down'}
    if s in fixed: return fixed[s]
    # header line: space separated tokens
    out = []
    for tok in s.split(' '):
        if not tok: continue
        t = tok
        m = re.fullmatch(r'攻撃力(\d+)', t) or re.fullmatch(r'防御力(\d+)', t)
        if m: out.append(('Atk ' if t.startswith('攻') else 'Def ') + m.group(1)); continue
        m = re.fullmatch(r'命中(\d+)', t)
        if m: out.append('Hit ' + m.group(1)); continue
        m = re.fullmatch(r'回避(\d+)', t)
        if m: out.append('Eva ' + m.group(1)); continue
        m = re.fullmatch(r'威力(\d+)', t)
        if m: out.append('Pow ' + m.group(1)); continue
        m = re.fullmatch(r'(\d+)〜(\d+)回(攻撃)?', t)
        if m: out.append(f'{m.group(1)}-{m.group(2)} hits'); continue
        m = re.fullmatch(r'(\d+)回(攻撃)?', t)
        if m: out.append(f'{m.group(1)} hits'); continue
        if re.fullmatch(r'[♂♀]+', t): out.append(t); continue
        for jp, en in HEADER:
            if t == jp: out.append(en); break
        else:
            return None
    return ' '.join(out)
def translate(jp):
    lines = [line(x) for x in jp.split('[NL]')]
    if any(l is None for l in lines): return None
    return '[NL]'.join(lines)
if __name__ == '__main__':
    res, bad = {}, []
    for r in csv.DictReader(open(os.path.join(ROOT, 'csv/database.csv'), encoding='utf-8-sig')):
        if r['kind'] not in ('item-desc', 'spell-desc') or not r['japanese'].strip() or r['japanese'] in res: continue
        en = translate(r['japanese'])
        if en is None: bad.append(r['japanese'])
        elif en.strip(): res[r['japanese']] = en
    json.dump(res, open(os.path.join(ROOT, 'translations/desc_rules.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f'translated {len(res)}, untranslated {len(bad)}')
    for b in bad: print('  ', b)
