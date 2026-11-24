# Glossary

Rulings (see `docs/decisions.md`): no honorifics, Western name order, Atlus's official English spellings where they
exist, otherwise Hepburn without macrons. Demon, item and spell names: `translations/names_*.json` (8-char menu
forms); dialogue uses the full, untruncated name. `[8006]` = hero's given name, `[8007]` = surname; write
`[8006] [8007]` for Japanese `[8007][8006]`.

## Characters
| Japanese | English | Note |
|---|---|---|
| キョウジ / 葛葉キョウジ | Kyoji / Kyoji Kuzunoha | Kuzunoha is Atlus official (Raidou, Soul Hackers) |
| レイ | Rei | |
| 久美子 | Kumiko | hero's girlfriend (default name, [8017] may expand to it) |
| マリー | Marie | |
| シド / シド・デイビス | Sid / Sid Davis | Atlus official (Soul Hackers) |
| ヴィクトル | Victor | Atlus official (Soul Hackers); "Doctor Victor" |
| マダム銀子 | Madame Ginko | Atlus official (Soul Hackers) |
| 百地警部 | Inspector Momochi | |
| 磯野刑事 | Detective Isono | |
| 吾妻教授 | Professor Azuma | |
| 陳健民 | Chen Jianmin | |
| タカシ | Takashi | |
| ドクター・スリル | Doctor Thrill | |
| カロン | Charon | |
| フロスト / ランタン | Frost / Lantern | Jack Frost and Pyro Jack duo; keep these short forms in dialogue |
| ホクトセイクン / ナントセイクン | Hokuto Seikun / Nanto Seikun | |
| 天山 | Tenzan | |
| 山城 | Yamashiro | |
| イヌイ | Inui | |
| 謎の男 | Masked man | |

| 秦野久美子 | Kumiko Hatano | |
| 天堂天山 / 天堂組 | Tenzan Tendo / Tendo-gumi | |
| 山城議員 | Councilman Yamashiro | |
| 名探偵さん | ace detective | Madame Ginko teasing Kyoji |
| シドの先生 | Mister Sid / Sid | Takashi's address for Sid |
| スサノオ / ダンタリアン / オルゴンゴースト | Susano-o / Dantalian / Orgone Ghost | full names in dialogue; `names_demons.json` holds 8-char menu forms |

## Places
雲雀ヶ丘 Hibarigaoka · 矢来区 Yarai Ward · 矢来銀座 Yarai Ginza · 矢東ビル Yato Building · 笠置山 Mt. Kasagi ·
かさぎ荘 Kasagi Manor · 臨海公園 Rinkai Park · 臨海病院 Rinkai Hospital · 中央図書館 Central Library ·
氷川神社 Hikawa Shrine · 関帝廟 Guandi Temple · 四川飯店 Sichuan Hanten · 喫茶アフロ Cafe Afro ·
カーサ乾 Casa Inui · 東亜テレビ Toa TV · 擬似アストラル界 Pseudo-Astral Plane · 三途の川 River Sanzu ·
無間地獄 Hell of Endless Suffering

## Terms
| Japanese | English |
|---|---|
| 悪魔 | demon |
| デビルサマナー / サマナー | Devil Summoner / summoner |
| 異界 / 異界化 | Otherworld / turned into an Otherworld |
| 仲魔 | ally (demon ally) |
| 葛葉探偵事務所 | Kuzunoha Detective Agency |
| 業魔殿 | Gouma-Den |
| DDS−NET | DDS-NET |
| 新市庁舎 | the new city hall |
| 藤原市長 | Mayor Fujiwara |
| マグネタイト | Magnetite |
| COMP | COMP |
| 警部 / 刑事 | Inspector / Detective |

## Demon races (6 characters max, `translations/races.json`)
Atlus English race names (Nocturne / Soul Hackers 3DS) where known. Own choices: 秘神 Enigma, 精霊 Spirit
(Atlus "Element" is 7 letters), 悪霊 Wraith, 幽鬼 Ghost, 珍獣 Oddity, 妖虫 Vermin, 造魔 Golem.

魔神 Deity, 女神 Megami, 大天使 Herald, 霊鳥 Avian, 神樹 Tree, 秘神 Enigma, 幻魔 Genma, 神獣 Avatar, 聖獣 Holy, 精霊 Spirit, 御魂 Mitama, 英雄 Hero, 破壊神 Fury, 地母神 Lady, 鬼神 Kishin, 龍神 Dragon, 天使 Divine, 妖鳥 Flight, 妖魔 Yoma, 妖精 Fairy, 龍王 Snake, 魔獣 Beast, 珍獣 Oddity, 地霊 Jirae, 夜魔 Night, 堕天使 Fallen, 妖鬼 Brute, 鬼女 Femme, 邪神 Vile, 凶鳥 Raptor, 妖樹 Wood, 死神 Reaper, 妖獣 Wilder, 邪鬼 Jaki, 屍鬼 Haunt, 妖虫 Vermin, 魔王 Tyrant, 邪龍 Drake, 幽鬼 Ghost, 悪霊 Wraith, 外道 Foul, 造魔 Golem, 人 Human

## Resistances (analyze screen, `translations/resist.json`, 2 lines x 16 characters)
Wk weak, Res resist (に強), Nul null (無効), Rpl repel (反射), Drn drain (吸収). Elements as in the descriptions:
Phys, Magic, Fire, Ice, Elec, Force, Psy (念動), Expel (破魔), Death (呪殺), Nerve (神経), Mind (精神), Mag (魔力),
Sword (剣技/剣), Skill (技), Tech (特技), Charge (突撃), Gun, Demon (悪魔の攻撃).
