#!/usr/bin/env python3
"""Build the translated test disc into ./build (original image untouched).
  - EVENT.BIN : VWF patch (tools/vwf_patch.py)
  - COMBAT.BIN: VWF for demon talk + battle descriptions + battle menus (tools/combat_vwf_patch.py)
  - NORMCOM.BIN: VWF for field descriptions + menus (column wrapper code lives in FONT16 tiles 0x670+)
  - DA_3D.BIN : VWF for 3D-mode sprite strings; races + resistances (tools/insert_analyze.py)
  - CFG_SET.BIN: CONFIG screen VWF + English (tools/patch_cfg.py)
  - NAME.BIN  : name-entry screen VWF, English prompts/tabs/jobs (tools/name_vwf_patch.py)
  - MAZE.BIN  : 3D location window VWF, English place names and floors (tools/maze_vwf_patch.py)
  - MAZEDATA/*KAI*, *ELV*: their own location records (maze_vwf_patch.build_mazedata)
  - MAP2D.BIN : city map labels VWF + English names (tools/map2d_vwf_patch.py)
  - SAVE/LOAD/AUTOMAPC.BIN: label VWF, English messages and place names (tools/save_vwf_patch.py)
  - EVN*.ECD (7): DDS-NET page body in English (tools/ddsnet_page_patch.py)
  - EVN0600.ECD: Kyoji's TV photo caption (tools/kyoji_caption_patch.py)
  - TESTLOGO.COF, TITLE.BIN: title logo in English (tools/title_logo_patch.py; needs ffmpeg)
  - TEX3D/*_CHR.BIN: Japanese signs in 3D textures (tools/tex_signs_patch.py)
  - BGDATA/START2.CPK: English subtitles burned into the intro TV-news movie (tools/fmv_subs_patch.py; ffmpeg)
  - END_ROLL.BIN: staff roll names in English (tools/end_roll_patch.py)
  - SAVE/LOAD: SYSTEM / CARTRIDGE memory buttons redrawn (tools/load_buttons_patch.py)
  - NAME/LOAD/SAVE/NORMCOM/EVENT/CFG_SET: Latin name glyphs + slot widths (tools/name_glyph_patch.py)
  - NORMCOM/EVENT/LEVEL_UP/DA_3D: stat icons + labels redrawn in English (tools/stat_labels_patch.py)
  - NORMCOM/EVENT: EQUIP screen stat labels and Auto / Off (tools/equip_labels_patch.py)
  - BTL_MES.MD8: battle log kanji entries in English (tools/btl_mes_patch.py)
  - EVENT.BIN: healing spot "Party" target label (tools/heal_label_patch.py)
  - EVENT.BIN, FONT12.FON: Gouma-den fusion menus in proportional English, FONT12 m/n/g fixed (tools/gouma_vwf_patch.py)
  - LEVEL_UP.BIN: "Spell learned" banner, 5 proportional tiles in FONT16 0x663-0x667 (tools/levelup_spell_patch.py)
  - COMBAT.BIN: its kana copy of the item names (tools/insert_names.py)
  - FONT16.FON: proportional Latin glyphs at tiles 0x600+ and width table (table/latin_font.*)
  - *.EVE     : rebuilt from csv/script.csv (english column, auto-wrapped, ASCII packed 2 chars/word)
usage: build_disc.py [--no-cfg] [--test-placeholders]
--test-placeholders: untranslated demon talk + item/spell descriptions show tagged English test text."""
import os, subprocess, sys, glob, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
import vwf_patch, combat_vwf_patch
SRC_DIR = os.path.join(ROOT, 'Shin Megami Tensei - Devil Summoner (Japan) (Rev B)', 'Shin Megami Tensei - Devil Summoner (Japan) (Rev B)')
SRC = 'Shin Megami Tensei - Devil Summoner (Japan) (Rev B)'
OUT = os.path.join(ROOT, 'build'); FILES = os.path.join(OUT, 'files'); NAME = 'Devil Summoner EN test'
PY = sys.executable
def run(*a): subprocess.run([PY, *a], check=True, cwd=ROOT)
def main():
    shutil.rmtree(FILES, ignore_errors=True); os.makedirs(FILES)
    ex = lambda p: open(os.path.join(ROOT, 'extracted', p), 'rb').read()
    import font_build
    font = font_build.build_font()
    widths = list(open(os.path.join(ROOT, 'table/latin_font.widths'), 'rb').read())
    ev, font = vwf_patch.build(ex('EVENT.BIN'), bytes(font), widths)
    import msgr_vwf_patch   # first-person (3D) mode message renderer
    msgr, blobs = msgr_vwf_patch.build(ex('MSGR.COF'), ex('EVENT.BIN'))
    import name_vwf_patch   # name-entry screen
    import maze_vwf_patch   # 3D-mode location window
    import save_vwf_patch   # save / load screens, automap title
    import map2d_vwf_patch  # city map
    blobs = list(blobs) + name_vwf_patch.font_blobs() + maze_vwf_patch.font_blobs() + save_vwf_patch.font_blobs() + map2d_vwf_patch.font_blobs()
    import name_glyph_patch; blobs += name_glyph_patch.font_blobs()
    import levelup_spell_patch; blobs += levelup_spell_patch.font_blobs()   # level-up "Spell learned" tiles
    font = bytearray(font)
    for off, code in blobs:
        assert font[off:off + len(code)] == ex('FONT16.FON')[off:off + len(code)], 'font tile area already used'
        font[off:off + len(code)] = code
    import gouma_vwf_patch   # fusion menu glyph wrapper (in EVENT.BIN)
    open(os.path.join(FILES, 'MSGR.COF'), 'wb').write(msgr)
    open(os.path.join(FILES, 'EVENT.BIN'), 'wb').write(combat_vwf_patch.build_event_tex(gouma_vwf_patch.build(ev)))
    open(os.path.join(FILES, 'FONT16.FON'), 'wb').write(font)
    open(os.path.join(FILES, 'COMBAT.BIN'), 'wb').write(maze_vwf_patch.build_window('COMBAT.BIN', combat_vwf_patch.build(ex('COMBAT.BIN'))))
    open(os.path.join(FILES, 'NORMCOM.BIN'), 'wb').write(maze_vwf_patch.build_window('NORMCOM.BIN', combat_vwf_patch.build_normcom(ex('NORMCOM.BIN'))))
    open(os.path.join(FILES, 'DA_3D.BIN'), 'wb').write(combat_vwf_patch.build_da3d(ex('DA_3D.BIN')))
    open(os.path.join(FILES, 'NAME.BIN'), 'wb').write(name_vwf_patch.build(ex('NAME.BIN')))
    open(os.path.join(FILES, 'MAZE.BIN'), 'wb').write(maze_vwf_patch.build(ex('MAZE.BIN')))
    open(os.path.join(FILES, 'MAP2D.BIN'), 'wb').write(map2d_vwf_patch.build(ex('MAP2D.BIN')))
    for f_ in save_vwf_patch.FILES: open(os.path.join(FILES, f_), 'wb').write(save_vwf_patch.build(f_, ex(f_)))
    import load_buttons_patch   # SYSTEM / CARTRIDGE memory buttons (raw sprites in LOAD + SAVE)
    for f_ in load_buttons_patch.OFFSETS:
        p_ = os.path.join(FILES, f_); data_ = load_buttons_patch.build(f_, open(p_, 'rb').read()); open(p_, 'wb').write(data_)
    run('tools/insert_analyze.py', FILES)
    run('tools/insert_embedded.py', 'extracted', FILES)   # battle quips etc. (csv/embedded.csv)
    test = '--test-placeholders' in sys.argv; patches_mdt = []
    run('tools/insert_eve.py', 'csv/script.csv', 'extracted', FILES, *(['--placeholder', 'COMBDATA/'] if test else []))
    run('tools/insert_db.py', 'csv/database.csv', 'extracted', FILES, *(['--placeholder'] if test else []))
    run('tools/insert_names.py', 'csv/database.csv', 'extracted', FILES, *(['--placeholder'] if test else []))
    run('tools/insert_mdt.py', 'csv/database.csv', 'extracted', FILES, *(['--placeholder'] if test else []))
    for f_ in ('BTL_SRF.MDT', 'BUTU_SRF.MDT'):
        if os.path.exists(os.path.join(FILES, f_)): patches_mdt.append(f_)
    patches = {'EVENT.BIN': 'EVENT.BIN', 'FONT16.FON': 'FONT16.FON', 'COMBAT.BIN': 'COMBAT.BIN', 'NORMCOM.BIN': 'NORMCOM.BIN', 'MSGR.COF': 'MSGR.COF', 'DA_3D.BIN': 'DA_3D.BIN', 'NAME.BIN': 'NAME.BIN', 'MAZE.BIN': 'MAZE.BIN', 'SAVE.BIN': 'SAVE.BIN', 'LOAD.BIN': 'LOAD.BIN', 'AUTOMAPC.BIN': 'AUTOMAPC.BIN', 'MAP2D.BIN': 'MAP2D.BIN', 'HOSI.BIN': 'HOSI.BIN'}
    # only EVE files that actually contain English
    import csv
    eng = {r['file'] for r in csv.DictReader(open(os.path.join(ROOT, 'csv/script.csv'), encoding='utf-8-sig')) if r['english']}
    for f in sorted(eng): patches[f] = f
    for f in patches_mdt: patches[f] = f
    if test:
        import glob as _g
        for p_ in _g.glob(os.path.join(FILES, 'COMBDATA', '*.EVE')): patches['COMBDATA/' + os.path.basename(p_)] = 'COMBDATA/' + os.path.basename(p_)
    db_en = any(r['english'] for r in csv.DictReader(open(os.path.join(ROOT, 'csv/database.csv'), encoding='utf-8-sig')) if r['file'] in ('ITEMNAME.DAT', 'MAGNAME.DAT', 'NORMHELP.DAT', 'BTL_HELP.DAT', 'DVLNAME.DAT', 'CHARNAME.DAT'))
    if test or db_en:
        for f_ in ('ITEMNAME.DAT', 'MAGNAME.DAT', 'NORMHELP.DAT', 'BTL_HELP.DAT', 'DVLNAME.DAT', 'CHARNAME.DAT'):
            if os.path.exists(os.path.join(FILES, f_)): patches[f_] = f_
    if '--no-cfg' not in sys.argv:
        run('tools/patch_cfg.py', 'extracted/CFG_SET.BIN', os.path.join(FILES, 'CFG_SET.BIN'))
    else:
        open(os.path.join(FILES, 'CFG_SET.BIN'), 'wb').write(ex('CFG_SET.BIN'))
    patches['CFG_SET.BIN'] = 'CFG_SET.BIN'
    import name_glyph_patch   # Latin name glyphs + widths: copy hooks and FONT16-reload wrappers
    for f_ in name_glyph_patch.FILES:
        p_ = os.path.join(FILES, f_); data_ = name_glyph_patch.patch(f_, open(p_, 'rb').read()); open(p_, 'wb').write(data_)
    os.makedirs(os.path.join(FILES, 'MAZEDATA'), exist_ok=True)   # stair / elevator location records
    for p_ in sorted(glob.glob(os.path.join(ROOT, 'extracted/MAZEDATA/*.BIN'))):
        data_ = maze_vwf_patch.build_mazedata(open(p_, 'rb').read())
        if data_:
            f_ = 'MAZEDATA/' + os.path.basename(p_); open(os.path.join(FILES, f_), 'wb').write(data_); patches[f_] = f_
    f8 = bytearray(ex('FONT8.FON')); sp = font_build.NAME_PUNCT[' ']   # name space in the 8x8 menu lists:
    f8[sp * 8:sp * 8 + 8] = bytes(8)                                    # its ・ (unused by English names) blank
    open(os.path.join(FILES, 'FONT8.FON'), 'wb').write(f8); patches['FONT8.FON'] = 'FONT8.FON'
    open(os.path.join(FILES, 'FONT12.FON'), 'wb').write(gouma_vwf_patch.build_font12(ex('FONT12.FON'))); patches['FONT12.FON'] = 'FONT12.FON'
    import btl_mes_patch   # battle log: English for the kanji entries
    open(os.path.join(FILES, 'BTL_MES.MD8'), 'wb').write(btl_mes_patch.build(ex('BTL_MES.MD8'))); patches['BTL_MES.MD8'] = 'BTL_MES.MD8'
    import stat_labels_patch   # status / level-up stat icons and labels (raw sprites, 4 copies)
    stat_labels_patch.check({f_: ex(f_) for f_ in stat_labels_patch.OFFSETS})
    for f_ in stat_labels_patch.OFFSETS:
        p_ = os.path.join(FILES, f_); src_ = open(p_, 'rb').read() if os.path.exists(p_) else ex(f_)
        open(p_, 'wb').write(stat_labels_patch.build(f_, src_)); patches[f_] = f_
    p_ = os.path.join(FILES, 'LEVEL_UP.BIN')   # level-up "Spell learned" banner (after stat_labels wrote it)
    data_ = levelup_spell_patch.build(open(p_, 'rb').read()); open(p_, 'wb').write(data_); patches['LEVEL_UP.BIN'] = 'LEVEL_UP.BIN'
    import heal_label_patch   # healing spot "Party" target label (FONT8 chars in code)
    p_ = os.path.join(FILES, 'EVENT.BIN'); data_ = heal_label_patch.build(open(p_, 'rb').read()); open(p_, 'wb').write(data_)
    import bar_menu_patch   # Ginza bar drink + talk names (EVENT.BIN + MSGR.COF)
    for f_ in bar_menu_patch.TABLES:
        p_ = os.path.join(FILES, f_); data_ = bar_menu_patch.build(f_, open(p_, 'rb').read()); open(p_, 'wb').write(data_)
    import end_roll_patch   # staff roll names in English (tile bank in END_ROLL)
    open(os.path.join(FILES, 'END_ROLL.BIN'), 'wb').write(end_roll_patch.build(ex('END_ROLL.BIN'))); patches['END_ROLL.BIN'] = 'END_ROLL.BIN'
    import ddsnet_page_patch   # DDS-NET page body (raw sprite in 7 event files)
    for f_ in ddsnet_page_patch.OFFSETS:
        open(os.path.join(FILES, f_), 'wb').write(ddsnet_page_patch.build(f_, ex(f_))); patches[f_] = f_
    import kyoji_caption_patch   # café TV photo caption (N30.EVC)
    f_ = kyoji_caption_patch.FILE; open(os.path.join(FILES, f_), 'wb').write(kyoji_caption_patch.build(ex(f_))); patches[f_] = f_
    import title_logo_patch   # title screen bitmap + intro sprite
    open(os.path.join(FILES, 'TESTLOGO.COF'), 'wb').write(title_logo_patch.build_testlogo(ex('TESTLOGO.COF'))); patches['TESTLOGO.COF'] = 'TESTLOGO.COF'
    open(os.path.join(FILES, 'TITLE.BIN'), 'wb').write(title_logo_patch.build_title(ex('TITLE.BIN'))); patches['TITLE.BIN'] = 'TITLE.BIN'
    import tex_signs_patch   # Japanese signs in 3D-mode textures
    os.makedirs(os.path.join(FILES, 'TEX3D'), exist_ok=True)
    for b_ in tex_signs_patch.FILES:
        f_ = 'TEX3D/' + b_; open(os.path.join(FILES, f_), 'wb').write(tex_signs_patch.build(ex(f_))); patches[f_] = f_
    import equip_labels_patch   # EQUIP screen stat labels + Auto / Off
    for f_ in equip_labels_patch.COPIES:
        p_ = os.path.join(FILES, f_); src_ = open(p_, 'rb').read() if os.path.exists(p_) else ex(f_)
        open(p_, 'wb').write(equip_labels_patch.build(f_, src_)); patches[f_] = f_
    import fmv_subs_patch   # intro TV-news movie subtitles
    f_ = fmv_subs_patch.FILE; os.makedirs(os.path.join(FILES, 'BGDATA'), exist_ok=True)
    open(os.path.join(FILES, f_), 'wb').write(fmv_subs_patch.build(ex(f_))); patches[f_] = f_
    args = [f'{k}={os.path.join(FILES, v)}' for k, v in patches.items()]
    t1 = os.path.join(OUT, f'{NAME} (Track 1).bin')
    run('tools/patch_disc.py', os.path.join(SRC_DIR, f'{SRC} (Track 1).bin'), t1, 'files.tsv', *args)
    t2 = os.path.join(OUT, f'{NAME} (Track 2).bin')
    if os.path.exists(t2): os.remove(t2)
    os.link(os.path.join(SRC_DIR, f'{SRC} (Track 2).bin'), t2)
    cue = open(os.path.join(SRC_DIR, f'{SRC}.cue')).read().replace(f'{SRC} (Track', f'{NAME} (Track')
    open(os.path.join(OUT, f'{NAME}.cue'), 'w').write(cue)
    print('built', os.path.join(OUT, f'{NAME}.cue'))
if __name__ == '__main__': main()
