# Shin Megami Tensei: Devil Summoner (Saturn): English translation

A fan translation toolkit and script for *Shin Megami Tensei: Devil Summoner* (Sega Saturn, Japan, Rev B).
**No game data is included.** You need your own disc image.

## Status
- Full first-pass English script: story, NPCs, shops, boss talk, all 15 demon-negotiation personalities, demon/item/spell names, descriptions, help and battle messages.
- Variable-width font patches for dialogue, CONFIG screen, demon talk, battle and field description windows, menus, and sprite text.
- 8-character Latin names through a narrow-glyph tile set and a per-tile width table.
- Not done yet: the hero's default names, debug menus, strings embedded in program files (`csv/embedded.csv`), the name-entry screen, and the NORMCOM fixed-width ASCII drawer.

## Layout
- `tools/`: extraction, text codec (`dstext.py`), SH-2 assembler/disassembler/emulator, VWF patches, inserters, disc patcher (EDC/ECC), and tests.
- `translations/*.json`: the source of truth for the translations (Japanese → English).
- `csv/`: script and database tables with the English applied (`tools/tr.py sync`).
- `table/`: tile tables and the Latin font used by the VWF.
- `RESEARCH.md`: notes on the formats, renderers and patches.

## Build
Requires Python 3 and your own `Shin Megami Tensei - Devil Summoner (Japan) (Rev B)` image (cue + bin tracks).
```
python tools/extract_all.py          # extract files from your disc into extracted/
python tools/tr.py sync              # apply translations/*.json to the CSVs
python tools/build_disc.py           # writes build/Devil Summoner EN test.cue (original image untouched)
```
Tests: `python tools/test_vwf.py`, `tools/test_cfg_vwf.py`, `tools/test_combat_vwf.py`.

## Translation workflow
See the "Translation workflow" section in `RESEARCH.md` (`tr.py dump / apply / sync / stats`).

*Shin Megami Tensei* and *Devil Summoner* are trademarks of Atlus/Sega. This is an unofficial, non-commercial fan project.
