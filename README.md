# Shin Megami Tensei: Devil Summoner (Saturn): English translation

A fan translation toolkit and script for *Shin Megami Tensei: Devil Summoner* (Sega Saturn, Japan, Rev B).
**No game data is included.** You need your own disc image.

![Demo](docs/media/demo.gif)

| | |
|---|---|
| ![Dialogue](docs/media/dialogue.png) | ![Agency menu](docs/media/agency-menu.png) |
| ![Party formation](docs/media/party.png) | ![City map](docs/media/city-map.png) |
| ![TV Tower](docs/media/tv-tower.png) | ![Kitayama](docs/media/kitayama.png) |

## Playing (release patch)
1. You need the Japanese Rev B disc image (Redump): `Shin Megami Tensei - Devil Summoner (Japan) (Rev B)` (cue + 2 bin tracks).
   Track 1 SHA-1: `f2bac79dd9b5885fe435d3d24293d4308dd26b4c` (MD5 `eff0ff17ada30e96dfb5b8e006267474`).
2. Apply the `.xdelta` from the release to Track 1 with xdelta3 (or Delta Patcher / xdelta UI):
   `xdelta3 -d -s "...(Track 1).bin" "Devil Summoner EN v1.1 (Track 1).xdelta" "patched (Track 1).bin"`.
   Result SHA-1: `ac6dddcb30e0624e04ad6fd1f2da236129ec077a`.
3. Replace Track 1 with the patched file under the same name (Track 2, audio, is unchanged), or point the cue at it.
   The image runs on emulators and can be converted to CHD (`chdman createcd -i game.cue -o game.chd`).

## Status
- Whole game in English: story, NPCs, shops, demon negotiation, names, items, spells, menus, battle, help, staff roll,
  signs and textures, title logo, subtitles for the TV news in the intro movie. Checked screen by screen in an emulator, through to the ending; no full human playthrough yet.
- Proportional (variable-width) text everywhere; names take up to 6 Latin letters per field on the name-entry screen.
- Text font: Pixel Operator by Jayvee Enaguas (CC0, `table/fonts/`).

## Credits
- Prior English patch for this game: Janos42us (SMT-DS-Saturn-EN-Patch). None of its text is used here.

## Layout
- `tools/`: extraction, text codec (`dstext.py`), SH-2 assembler/disassembler/emulator, VWF patches, inserters, disc patcher (EDC/ECC), and tests.
- `translations/*.json`: the source of truth for the translations (Japanese → English).
- `csv/`: script and database tables with the English applied (`tools/tr.py sync`).
- `table/`: tile tables and the Latin font used by the VWF.
- `RESEARCH.md`: notes on the formats, renderers and patches.

## Build
Requires Python 3 (with Pillow), ffmpeg (title logo, intro movie subtitles) and your own `Shin Megami Tensei - Devil Summoner (Japan) (Rev B)` image (cue + bin tracks).
```
python tools/extract_all.py          # extract files from your disc into extracted/
python tools/tr.py sync              # apply translations/*.json to the CSVs
python tools/build_disc.py           # writes build/Devil Summoner EN test.cue (original image untouched)
```
Tests: `python tools/test_vwf.py`, `tools/test_cfg_vwf.py`, `tools/test_combat_vwf.py`.

## Translation workflow
See the "Translation workflow" section in `RESEARCH.md` (`tr.py dump / apply / sync / stats`).

*Shin Megami Tensei* and *Devil Summoner* are trademarks of Atlus/Sega. This is an unofficial, non-commercial fan project.
