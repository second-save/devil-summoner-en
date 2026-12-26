# Status

## v1.1 (2026-12-26, not published): intro movie subtitles (GitHub issue #1)
- The news voice-over after NEW GAME is BGDATA/START2.CPK (Sega FILM, Cinepak 320x224 12 fps, 33 s; OPENING.CPK,
  the attract movie, has no speech). tools/fmv_subs_patch.py (run by build_disc.py, needs ffmpeg + Pillow):
  transcript by whisper large-v3 (no text on disc; どうやら起こった read as 同夜 "same night", unconfirmed by a
  listener), 7 subtitles in Pixel Operator 16 with an outline, re-encoded per original GOP with ffmpeg's cinepak,
  rewritten to Sega's layout and spliced into the original file (audio/header untouched, cumulative bytes never
  ahead of the original, 9,010,857 <= 9,134,032).
- Saturn player gotcha: every cvid chunk must be padded to 4 bytes. Unpadded (ffmpeg's raw output) played ~4x slow
  with broken blocks in Ymir; padded plays at full speed with clean frames.
- Verified headless (cold boot -> NEW GAME, no presses during the movie, build/qa/fmv/emu/shot_136..183): all
  7 subtitles at normal speed, then DDS-NET as before. Decoded frames from the disc: build/qa/fmv/sub_*.png.
- build/release/Devil Summoner EN v1.1 (Track 1).xdelta (6.9 MB; re-applied, SHA-1 ac6dddcb...). Not on real hardware.

## Done
- First-pass script for everything (see README), VWF in all main renderers.

## Done 2026-11-24: story + NPC quality pass
- 264 of 1,025 lines revised by 5 reviewer agents (~40 meaning errors fixed, honorifics removed, demon names
  full in dialogue); EVE space after: EVFILE_0 2,080 B free, EVFILE_1 4,058, MESFILE 4,396.
- Not built: the original Track 1 .bin is missing from the disc folder, so build_disc.py fails; not emulator-tested.
- Open doubts (in work/review/*_notes.md, gitignored): Inaruna 06#20, soldier 05#22, 09#64 baby/expecting.

## Done 2026-11-24: demon-talk quality pass
- 15 reviewer agents, one per personality: 1,320 of 6,652 lines revised; every COMBDATA file keeps >=14 KB free.
- review.py now rejects dropping an [NL] that followed [WAIT] (the game keeps the cursor after [WAIT];
  vwf_wrap.wrap restarts the line there, so only the old break is known safe).
- Polish list: CLD_F いちごタンメン mishearing pun (chunks 10/11, also CYNI/SLM replies) still weak in English;
  sword name [NAME]ようおうはけん = "Kingslay" unverified (NBL_M 15#247).

## Still Japanese (audit 2026-11-24)
script.csv and database.csv are fully translated except 4/6 CHARNAME default names (and BTL_MES.MD8, which is
developer English, not Japanese). Everything else is in program files (`csv/embedded.csv`, 296 unique strings,
none inserted yet: build_disc.py never reads that CSV). Real text, by visibility:
- DONE races (43 x 5 tables) + resistances (66 x 3 tables), tools/insert_analyze.py. DA_3D and EVENT sprite
  strings now VWF (FONT16 tiles 0x720/0x728). Resist format: Wk/Res/Nul/Rpl/Drn, 2 lines x 16 chars,
  reader = base + idx*34 with idx >= 32 (EVENT 0x06055DE4). Records 66-95 (リザーブ) left alone. Not seen in game.
- Races (45) + resistance lines (65): copies in NORMCOM, EVENT, COMBAT (races only), DA_3D.
  Races: 3-word slots (NORMCOM `0603F974`/DA_3D `06064386`, stride 6, drawn by count 3, no 8000 needed;
  COMBAT `060743C0`/EVENT `06062640`, stride 8 with 8000). So 6 Latin chars max everywhere.
  Users: NORMCOM `06035D5C` -> 060391E4 (VWF, pairs ok); COMBAT `06051E64` = [8012] in demon talk (pairs ok);
  EVENT `0602CA88` (dialogue interpreter, pairs ok); DA_3D `0602D19A` -> `0602B50C`, an UNPATCHED copy of the
  texture-string routine (needs the NORMCOM stub before English goes there).
  Resistances: 0x22-byte records (leading 0000, 16 chars, 8000) at NORMCOM `0603FA74`, 96 records; no direct
  pointer, so the reader is still unknown. Correction: records start at `0603FA76` (17 words, no leading
  space); the 0000 before it is the last race slot's padding (DA_3D `0602D3DA` mov #34 is a lead).
- DONE battle quips (116 incl. debug lines): translations/battle_quips.json -> tools/insert_embedded.py
  (generic in-place inserter for csv/embedded.csv; room = slot up to next data). Tables: 7 states x 16
  personalities x 44 bytes from COMBAT `0607455C`, read via the demon-talk pointer `06073FD8` (grid renderer,
  20 words/line). Column order: bst kemo kofu nbl_m hirk yngm grl boy cld_f lady crzy jijy cyni west slm debug.
- (was) COMBAT demon quips under status effects (charm/happy/confuse/anger/ban/full moon, ~90 lines + 6 debug
  "仮MES"/"バグ" lines): fixed slots, 21 words room each (8000 + zero padding). Reader not traced yet.
- EVENT fusion lines (合体させてよいか？ etc., 3), HOSI.BIN magic-circle scene (8), MAP2D city map
  (7 place names + "Someone's here. Talk?"), LEVEL_UP "learned a spell", COMBAT 現金/マグネタイト/アイテム/何も渡さない.
- NAME.BIN: the name-entry screen (kana grids, "Code name?", job choice) = the step-2 item.
- Noise from the heuristic scan (ignore): ダゾヂ, 肉肉V, the long "0“”““働深" runs, もね, サゾ, 肉サ, 好前, etc.

## 2026-12-02: beginning of the game (menus, name entry, save/load, location window)
- In-game QA now works headless-ish: `python3 tools/smoke.py CUE NAME --keys "4:f3,7:j" --shots "6,9"` (Ymir,
  private profile build/ymir-profile; window grabbed with ScreenCaptureKit, tools/wingrab.swift; Ymir needs focus
  for keys). Profile has the user's backup RAM (MEGAMIDS_00 save at home): title -> Start -> C = Load screen ->
  C = field. Savestates are per disc hash and keep old overlays/FONT16 in RAM: cold boot after code changes.
  Cold boot to the name screen ~100-120 s (F at 14..104 s every 6 s).
- RE: `.venv/bin/python -I tools/gh.py FILE dec|refs|func|callargs ADDR` (pyghidra; pools folded).
  `callargs` lists every call of a routine with constant args = (string pointer, count, colour, X, Y...).
  `tools/scan_runs.py FILE` finds Japanese runs whatever the terminator (count-drawn labels).
- DONE NAME.BIN (tools/name_vwf_patch.py): VWF wrapper for its 19x14 cell grid (FONT16 tiles 0x730/0x738),
  English prompts, tabs (Kanji/Hiragana/Katakana), YES/NO, jobs. Verified in game (cold boot).
  NOT done: Latin name entry. Grids = KANJI.FON indices in table 0x060402F8 (0x13 words/row); a pick copies
  the KANJI.FON glyph into FONT16 slot 0x750+ (0x06030738), which name fields, dialogue and saves show.
  Options: put full-width A-Z (KANJI.FON row 3) in the table (wide letters), or that + width detection.
  Field length: family 3 + given 4 slots.
- DONE MAZE.BIN (tools/maze_vwf_patch.py): 3D location window, VWF cell drawer (tile 0x740) + pixel blitter,
  10-char names (translations/locations.json, <= 64 px), floors 1F / B1F; same name loop + floors in the
  window copies in NORMCOM and COMBAT. Emulator-tested (SH-2), not yet seen in game.
- DONE MAP2D.BIN (tools/map2d_vwf_patch.py): city-map labels VWF (tile 0x5FA), 8 names, "Someone's here. Talk?".
  SH-2 test only, not yet seen in game.
- DONE SAVE/LOAD/AUTOMAPC (tools/save_vwf_patch.py): tex-string VWF (tiles 0x677/0x67F/0x687), English messages
  in place (translations/save_screen.json), place names (SAVE/LOAD: 8-char short names, see the shortcut note).
  LOAD and SAVE verified in game; automap not reachable yet. tools/test_save_vwf.py: all three Japanese-identical
  to the original, English identical to NORMCOM, widest automap title 61 px (Japanese 64).
- Still Japanese at the start: title logo (graphic; FIXED 2026-12-06), 本体 button on the Load screen (graphic; FIXED 2026-12-06), DDS-NET page body
  (graphic), address screen 平崎市/区 tiles, typed names (kana/kanji only), field menus not yet checked in game.
- In-game route (cold boot, room-menu savestate slot 0 in the private profile, then city savestate): room menu
  -> Save (right, C) verified English; Leave the room (down, C) -> hallway -> Go out (down, C) -> 3D city.
  smoke.py: W/A/S presses were swallowed by Ymir (D worked); the private profile now also binds the arrows to
  pad 1 (keys "up/down/left/right"). Use arrows for the D-pad.
- City banner "平崎市 朝日区" (bottom left) = the player's typed address: MAP2D 0x06030D4A copies *0x0603DB30
  (ward) into name slot 0 and *0x0603DB2C (city) into slot 6, then appends 区 (0x0603E6DE) / 市 (0x0603E6E2).
  The words are KANJI.FON glyph slots 0x758+, so it follows the Latin-name-entry decision. Slot 0's "Asahi" is
  always overwritten by the typed ward.
- City controls (headless): the D-pad walks to the next road node (direction relative to the view; dead ends
  ignore it), L/R rotate the view, "Someone's here. Talk?" stops the walk (C on NO declines). No field menu yet
  in the prologue (city or 3D interior: A/B/C/X/Y/Z/L/R/Start, held 0.3 s and 1 s): automap not reachable yet.
- Verified headless: MAP2D full map (ward list "Asahi / Rinkai"; banner was "Hirasaki  Full Map" overflowing
  its label with a wrapped "p" at the left, now "Map"), Rinkai Park, NPC talk, the Museum 3D interior: location
  window "Museum 1F", examine text ">"Closed" Hirasaki City Museum".
  Route to the Museum (backup RAM build/qa/bup-home-latin.bin, a copy: --bup-rw writes; save at home, LOAD slot 2 at 113/116.5/118 s C, Start every
  6 s 14..104), Museum by ~262 s:
  128:down*0.15,129.5:c*0.3,136:down*0.15,137.5:c*0.3,160:down*3,167:up*0.15,168.5:c*0.3,171:c*0.3,173:c*0.3,
  175:c*0.3,181:down*3,188:down*3,195:right*3,207:c*0.3,210:l*0.3,213:r*0.3,216:up*3,223:down*0.15,225:c*0.3,
  242:right*2,250:up*2,258:left*2
- Story verified headless after Rinkai: Cafe Afro scene (Master, TV news, Kumiko, choices) all English and
  fitting; Library interior, location window "Library 1F". Route to the Library (same save and Load presses as
  the Museum route; café = up*1 then left from the park entrance; C every 2 s 246..316 for the scene):
  128:down*0.15,129.5:c*0.3,136:down*0.15,137.5:c*0.3,160:down*3,167:up*0.15,168.5:c*0.3,171:c*0.3,173:c*0.3,
  175:c*0.3,181:down*3,188:down*3,195:right*3,207:c*0.3,210:l*0.3,213:r*0.3,216:up*3,223:down*0.15,225:c*0.3,
  236:up*1.0,239:left*1,246:c*0.3,248:c*0.3,250:c*0.3,252:c*0.3,254:c*0.3,256:c*0.3,258:c*0.3,260:c*0.3,262:c*0.3,
  264:c*0.3,266:c*0.3,268:c*0.3,270:c*0.3,272:c*0.3,274:c*0.3,276:c*0.3,278:c*0.3,280:c*0.3,282:c*0.3,284:c*0.3,
  286:c*0.3,288:c*0.3,290:c*0.3,292:c*0.3,294:c*0.3,296:c*0.3,298:c*0.3,300:c*0.3,302:c*0.3,304:c*0.3,306:c*0.3,
  308:c*0.3,310:c*0.3,312:c*0.3,314:c*0.3,316:c*0.3,320:right*1,323:right*2,328:up+right*1
  Inside (3D: up = step, left/right = turn 90°, down = turn round): 336..343.5 up*0.4 every 1.5 s, 346 right,
  348 up*0.3, 351 left, 353 up*0.3 (door), 357 right, 359/361.5 up*0.3, 364 up -> "Someone's here. Talk?",
  365.5 up (YES), C -> "Librarian: Welcome to Hirasaki Central Library. How may I help you?" (one line, as in
  the script). Fixed on the way: MAZE has its own copy of the Talk prompt (0x060450E4, drawn by count through
  the location-window VWF cell) and it was still Japanese; maze_vwf_patch now writes map2d.json's English.
- Verified headless (Library, story): 3 patrons' lines, Kumiko's book scene at cell (6,3) ("On Ancient Japanese
  Civilization", 4-way and 2-way choice menus), then the counter scene at (2,0) (library card choices, librarian,
  ">Kumiko borrowed the book under BBC's name", "Will you come with me?"). All English, all fitting.
  Route after the Library entrance (prompts: B = cancel): 336..343.5 up*0.4 every 1.5 s, 346 right, 348 up*0.3,
  351 left, 353 up*0.3, 357 right, 359/361.5 up*0.3 (counter prompt), 364 down, 365.5 C (NO), 368 right,
  370/372 up*0.3, 375 down, 376.5 C (patron 1), 379..389 up*0.3 every 2 s, 392 up, 393.5/396 C (patron 2),
  399..407 up*0.3 every 2 s, 409 left, 411..417 up*0.3 every 2 s, 419 left, 421 up -> book scene, C every 2.5 s
  423..453, 456 left, 458 up, 460 right, 462..468 up every 2 s, 470 right, 472 up, 474 B, 476 up, 478 B,
  480/482 up -> counter scene, C every 2.5 s from 487 (ends ~525).
- Savestate after the Library scenes (Kumiko waiting to go to school, hero at the counter facing E):
  build/qa/library-done.state (ymir-headless --state, made from bup-home-latin.bin + the route above, test disc
  of 5da1bc6; rebuild it if the disc layout changes).
- Verified headless (Kitayama U, story): front gate (HOUT, ">University main gate. The gate is closed.", Kumiko
  "...go around back."), back gate (HOUTR, Kumiko's ticket errand: Yato Building, Yarai Ward, café in Rinkai Park;
  choice "Do as Kumiko asks / Wait here"). All English, all fitting; Kasagi now on the full map. Route from
  library-done.state (chained states, times per segment): 1 down, 3 up*.3, 5 left, 7/9/11 up*.3, 13 right,
  15 up*.3, 19 left, 21/24 up*.3 (out, 34 s) | 1 down+left*1, 6 left*2 (11) | 1 down*1 (6) | 1/5/9 down*1 (13) |
  1 right*1, 5 right*1, 9 down*1 = full map (14) | 1 down, 2.5 C = Kasagi (18) | 1 right*1 = front gate, then up,
  C x4, leave (down, up*.3 x3) | city: 1 down*1, 6/11 up*1 (16) | 1 down*1 = back gate, 7 up*.3, C every 4 s.
  State after the scene: build/qa/kitayama-done.state (next: Yato Building in Yarai).
- Verified headless (Yato Bldg., story, from kitayama-done.state through Kasagi/Yarai streets): ZATU1F cell
  (3,3) scene (Masked man), first battle, results, level-up. City streets connect across wards without the full
  map; scratch tools probe.py/bfs.py walk the road graph by the hero's map coords (0x0603EF14/16 words).
- DONE battle results window: COMBAT 0x0604EB14 built "ませき"/"ほうぎょく" from immediates -> "Stone"/"Jewel"
  (combat_vwf_patch.reward_labels; label 1 loop 3 -> 5 chars, label 2 moved to buffer+13). Verified in game.
- DONE COMBAT's own kana item-name table (268 x 20 bytes at 0x06072AC0, older item order): translated by kana
  from database.csv item names in insert_names.py (16 names only in this list: COMBAT_ONLY).
- DONE status / level-up stat graphics (raw RGB sprites, same block in NORMCOM/EVENT/LEVEL_UP/DA_3D): icons
  ST IN MA VI AG LU, labels SWD ATK / SWD HIT / GUN ATK / GUN HIT / DEFENSE / EVASION / MAG ATK / MAG DEF /
  ATTACK / HIT RATE in the 8x8 HUD font (tools/stat_labels_patch.py; preview: run it with an output .png).
  Level-up screen verified in game. Battle HUD "OFFENSE / ATTACK / Damage_156" is the original's English.
- DONE stair/elevator location records: MAZEDATA *KAI* / *ELV* files (107) hold their own name fields (4 words
  + zero), shown during floor changes ("矢東ビル 2F" seen in game) -> maze_vwf_patch.build_mazedata. Verified.
- DONE battle log BTL_MES.MD8 (resident at 0x002FA000, loaded at boot; it IS used: "Maha-AGION", "Damage_N"):
  31 entries drawn with FNT12X12 kanji (攻撃力, 会心, 回避, 無効果, 攻撃範囲外, ...) -> English, '_' / '-' as word
  joins (FNT8X12 has no space). tools/btl_mes_patch.py rebuilds the offsets, sharing identical strings and
  suffixes to stay within the original 5082 bytes. Verified ("ATTACK / Dodged"). Old savestates keep the old
  copy: scratch refresh.py pokes the new file in (runner REPL `poke`).
- Verified headless (story, from yato-done): Yarai pocket -> Ginza arcade (3D) -> Yarai streets -> full map
  (node (3,11) right) -> Rinkai; Cafe Afro (TV news: Kyoji found dead; Hatano's message), Work Site (Sid Davis,
  the chase, the shooting), River Sanzu (Charon), hospital (Rei), agency (hidden room items, office menu, SAVE,
  CONFIG). All English. States: build/qa/cafe-hatano.state, build/qa/charon-done.state.
  City walking notes: ward changes go through the full map, which keeps the hero's city coords (detect it by the
  missing compass); taps stop at every node, long holds run past them; d-pad is camera-relative.
- DONE CONFIG labels: Latin descenders (row 15) spilled into the next label's texture as stray dashes; the 16-px
  glyph routine now reads FONT16 one row lower (cfg_vwf_patch FONT_LIT). Verified.
- DONE name punctuation in the 8x8 menu lists (ITEM / EQUIP / demon lists draw names with FONT8, same codes
  below 0xC0): space / '-' / '.' / "'" moved from 0xC1 / 0xC2 / 0xC3 / 0xB1 (円 / 10 / 11 / _ in FONT8: "D11Eagle",
  "SA#Chain") to 0xAE / 0xAD / 0xB0 / 0xB2 (・ blanked in FONT8.FON / ー / ． / ’). Verified "D.Eagle", "SA Chain".
- DONE EQUIP screen (field menu): stat column built at runtime from an 18-glyph 1bpp table + label table (4 glyph
  words, length, X offset per label), same data in NORMCOM and EVENT -> 5x7 capital cells: ST IN MA VI AG LU /
  SWD ATK, SWD HIT, GUN ATK, GUN HIT, DEF, EVA, MAG ATK, MAG DEF; おすすめ / はずす -> Auto / Off
  (tools/equip_labels_patch.py, preview: run it with a .png). Verified in game.
- Verified headless (story, after Victor): Asahi (Casa Inui lobby resident, hero's home: father at the door,
  YES / NO, name choices), agency in the Ginza arcade (Yarai 3D, cell (11,6) facing 0xC0): Marie's library job.
  All English. State: build/qa/marie-library-job.state.
- Verified headless: Library (normal map HTOS1F) after Marie's job: librarian and 4 patrons, all English.
- DONE MAZE.BIN's own 3D-mode messages (were Japanese, found on an Otherworld ambush): encounter banners
  ("The demons ambushed you!", "Demons got behind you!", "A chance to strike first!"), search results, item
  "<name> obtained." / " is full." / " found." (suffix appended to the item name in the 14-word buffer
  0x060451C0), "You can't move.", "Auto Recover ON", "It had no effect." -> translations/maze.json via
  maze_vwf_patch (MSGS). Verified in game through the same box (0x060450DC descriptor, 0x06040BC4).
- Verified headless (story): Otherworld Library (ITOS1F-4F, B1F) after the DDS-NET mail: floors / stairs, the
  locked-in patron on 2F, item pickups ("LukInc. found.", "Chinshin found."), elevator floor menu (4F..B1F),
  random battles (Medicine drop), boss Fuguruma (intro "Voice: Hohohoh... Welcome to my abode, now an
  Otherworld.", defeat line), back to the Rinkai map. All English. The hero alone at this level loses to the
  boss headless; QA kept HP topped up (hero HP word 0x00205006). State: build/qa/otherworld-library-done.state.
- Verified headless (story, after the library): House of Fortunes = Ginza arcade (8,5) from (9,5) facing west
  (Marie's pay, "No jobs right now."), Goofy's clothes shop (12,10) (talk, BUY list, amount prompt), agency:
  Rei's visit (Professor Azuma in Asahi Ward, "god descent" on Mt. Kasagi). All English. Route Rinkai -> agency:
  (1,33,9) up = city map (Yarai) -> (3,17,28) up = Ginza arcade -> (11,6) facing east.
- Verified headless (story): Asahi after Rei's visit: most entrances lead into the "Otherworld" (KYOZ, map 15);
  at its edge Rei: "This place is... an Otherworld!... We'd better go to Mt. Kasagi first." Mt. Kasagi (Kasagi
  (29,14) up, cell (0,1)): god descent (choice Amaterasu / Gabriel / Ishtar, YES/NO, Amaterasu scene), Rei
  joins the party. Also Asahi: hero's home door (father), the Hikawa Shrine path, Kasagi: Kitayama U gates,
  "There's an empty lot". All English. State: build/qa/rei-god-descent.state.
- DONE level-up "魔法を習得" banner (LEVEL_UP.BIN 0x06028F2C, seen when Rei learned Dormina): the code copies
  exactly 5 tiles + 8000 and draws fixed 16-px cells, so "Spell learned" is set proportionally into 5 tiles
  stored in free FONT16 slots 0x663-0x667 (tools/levelup_spell_patch.py). Verified in game.
- Verified headless (story): Professor's Otherworld (KYOZ): items (Renchi, Mumei, Jewel), Professor Azuma's
  house (0,8): Takashi's scene, battle (Yakou / Tenaga / Ashinaga), "He's going to blow himself up!", the
  explosion; level-up screens (hero, Rei: "LEVEL UP! N pts. LEFT", "OK? YES NO"). All English. QA cheats for
  headless battles (scratch mazenav.fight): HP / Rei's MP to 999 (0x00205004, 0x00205058, 0x00205060) and the
  hero's derived attack words 0x0020501C (x8) to 500; poking the base stats 0x00205030 to 99 blocks the
  level-up screen (no point can be placed).
- Verified headless (story): after Azuma's house: Inspector Momochi arrests Kyoji (Asahi street, Detective
  Isono, Rei), cell (Momochi, Isono: Kitayama University), Kyoji's voice, release, police lobby gossip, Marie
  bails him out and gives the Casa Inui job (YES/NO), Rei (Kitayama U in an uproar), free roam in Chuo.
  All English. State: build/qa/casa-inui-job.state.
- Verified headless (story): Casa Inui (Asahi, IMAN1F-4F): resident labels, elevator floor menu (to leave the
  elevator, confirm the current floor again), stairs, the Inui room (4F (7,4), entered from (7,5) facing N; reach it
  via 1F back stairs (0,3) -> 3F back section -> second elevator (6,3) -> 4F (5,4)), "Vengeful voice", Inui and
  the Inui Platoon battle, Inui's lament, level-ups. All English. State: build/qa/casa-inui-done.state.
- DONE healing spot target list "メンバーすべて" (whole party) -> "Party" (EVENT.BIN 0x06036860 draws it as 7
  FONT8 chars, 8 px apart, from mov.w literals and mov #imm; tools/heal_label_patch.py). Seen at the Kitayama U
  Main Hall healing spot; verified in game (RAM patch identical to the built bytes).
- Verified headless (story): Kitayama U: main gate (Officer, Momochi, Isono turn Kyoji away), back woods
  (DOUT0F, entered from Kasagi (2,17,18) down; door to Main Hall at (10,9) from (10,8)), Main Hall 1F (IDAI1F),
  healing spot (>A mysterious power fills the air...). English apart from the fixed label above.
- Verified headless (story): Kitayama U Main Hall (IDAI1F-4F): professor and student NPCs, stairs, Professor
  Azuma's office (4F (15,6)): Sid ("You are... Kyoji Kuzunoha"), battle, his spell ("Soul of 'Kyoji Kuzunoha'!"),
  withdrawal, Shikioji battle, Rei ("You're not the real Kyoji, are you?"), level-ups. All English.
  State: build/qa/sid-shikioji-done.state.
- Verified headless (story): after Sid: agency DDS-NET mail from Redman (Azuma often climbed Mt. Kasagi), Professor
  Azuma's mountain hut (not inside the Mt. Kasagi maze: leave IYA by its west exit (1,1) to Kasagi summit node
  (2,27,5), then left), his whole account (Hata clan kingdom, the princess, the seal, Kumiko Hatano in
  Hibarigaoka). All English. State: build/qa/azuma-hut-done.state.
  Note for headless travel: a ward's city-map exit opens when you step ONTO the edge node (e.g. Rinkai (1,32,9)
  -> (1,33,9)); pressing toward the edge while standing on it does nothing.
- Verified headless (story): Hibarigaoka ("Hibari" on the map, deliberate fit): Tendo mansion gate, Kumiko's house
  Otherworld (GIRL: warp cells; the boss scene is e02 at (0,4), reached via (7,3) -> (2,2), (0,2) -> (3,7)),
  Striges / Strigoii scene and battle, Kumiko's parents, Takashi brings her back, Rei goes after him, Momochi and
  Isono. All English. State: build/qa/hatano-house-done.state.
- Verified headless (story): back at the agency Rei's debrief (seals, the empty lot); Marie at the House of Fortunes
  pays the Casa Inui job (50,000 yen) and gives the Kasagi Manor job. This is the story trigger after Hatano: the
  empty lot only says "There's an empty lot." before it (moon phase does not matter; phase byte is 0x00204288,
  0-15, full = 8). Also seen: Kitayama U Main Hall 2F (assistant professor, "Professor Azuma's lab"), café TV
  (Ambassador Thorman). All English. State: build/qa/kasagi-manor-job.state.
- Verified headless (story): Kasagi Manor ("Kasagi Apt", IMA21F-IMA24F, a stair/warp puzzle): 1F east stairs
  (7,2) -> 3F east; 4F door (3,5) -> (3,3); the boss room is 4F (2,0), reached from 2F (2,4) -> 4F (2,3).
  Tenketsu chest, Kashiyama's intro ("My photographs are ART!!"), boss battle, his last words, level-ups. All English.
  State: build/qa/kasagi-manor-done.state.
  Not a bug: the level-up "Spell learned" banner shows "*****" in QA states booted before the banner patch (the
  FONT16 copy in RAM is from boot); build/files/FONT16.FON has the new tiles at 0x663.
  To compare with the original disc: the enemy-skill banner "PHOTO'N-SHOT" (uppercase banner text is not in our
  translations, so presumably original graphics like FIRE-BREATH / CRADLE-SONG).
- SOLVED (not a bug, our route): after Kasagi Manor no new job appears. The Hikawa Shrine job is Marie's
  visit to the agency (EVFILE_0 entry 210, msgs 0288-0294), dispatched only while story flag 0x41 is set (flags at
  0x00203010 + f/8, bit f%8). Rei's debrief sets it; collecting the late Casa Inui pay at Marie's shop clears
  0x3f-0x41 (the Japanese disc does the same). The intended order is debrief, then re-enter the agency. QA: set bit 1
  of 0x00203018, enter the agency: Marie's Hikawa job scene is all English; the shrine is then the Otherworld IGIN.
  The same clear of 0x3f blocks DDS-NET: the mail chain (EVFILE_0 entries 227-237) keeps showing Redman's Azuma
  mail until 0x3f is set. QA: set bit 7 of 0x00203017 (not 0x41: that replays the Hikawa job). Then NET shows
  Redman's museum mail and Rei's "Let's go to the museum." All English.
- Verified headless (story): Hikawa Shrine. Asahi nodes (0,29,18) / (0,30,27) lead into the Otherworld IGIN
  (map 50, a warp maze). Susano-o's scene is event 2 at (12,5), stepped into from (12,4) facing south; (12,4) is
  reached through the warps. Then Marie's pay at the House of Fortunes ("Who'd have thought it was Susano-o's
  curse?", 50,000 yen). Also a neighbor at (0,29,31). All English. State: build/qa/hikawa-done.state.
  To compare with the original disc: the enemy-skill banner "PALYZE-EYE" (like "PHOTO'N-SHOT" above).
- Verified headless (story): Museum lead-in. Museum = Rinkai node (1,13,26) up (normal map HHAK1F); the door
  event (0,1): ">"Closed" Hirasaki City Museum", "The security system is on. The entrance won't open." (sets
  flag 0x53). Back at the agency Rei: "The museum was closed, but a sinister aura was pouring out from inside.",
  then DDS-NET Redman's mail: he can disable the museum's security over the NET. All English.
  QA note: the office menu prompt finishes typing only on a key press; wait for the yellow highlight, not a time.
- Verified headless (story): Museum Otherworld (HAKU1F-4F, maps 57-60; warp/stair bytes are 0-based map indexes).
  1F: Rei at the shrine exhibit (4,2) ("Shrines like this are built to seal something..."), display cases
  (">A piece from the museum's collection, a Beautiful Painting, is on display."), chest at (7,5); stairs up (3,0).
  2F: Rei turned to bronze, Dantalian ("One more piece for the great Dantalian's collection."); the chest at (3,1)
  holds input until C; stairs up (4,6). 3F: (1,1)/(1,3)/(4,0)/(2,6) drop to 2F; stairs up (0,5) entered from (0,6).
  4F: statue Rei (3,5) ("Defeat Dantalian... and I'll be saved..."), Dantalian (3,0) speech, boss battle, last
  words, level-up; then (3,5) again: "Restore Rei from her bronze form?", "Used Petranon.", Rei's thanks ("from now
  on, we're partners."). All English. State: build/qa/museum-done.state.
  Fixed: item しちせいけん "Shichisi" (truncated romanization) -> "7-Star" (not yet seen in game: QA states keep the
  boot-time ITEMNAME in RAM).
- FIXED: Ginza bar (Yarai Ginza arcade door at (6,6), past the couple at (6,7)) drink menu showed the 16 drink names in kana: they are 8-byte 8-bit-tile strings in EVENT.BIN 0x47404 and MSGR.COF 0x15EB4 (16-byte records), not in script.csv. The TALK list (マスター / わかい おとこ / おくの フタリ / わかい おんな, plus ホワイトレディ / すみの オンナ) was kana too: 12-byte records (u32 + 8-byte name, 0x00 = space) at EVENT.BIN 0x4759C / MSGR.COF 0x1604C. tools/bar_menu_patch.py (wired into build_disc.py) encodes English names with encode_name and asserts the original kana. Verified in game by poking RAM 0x06067404 (menu reads the EVENT.BIN copy): drinks, talk names and the Master / Couple / Woman / Young Man lines all English; descriptions (SHOPSMP.EVE 790-805) were already English. Also on this floor: boxing gym (2,5, Sanpei) and Club Ezekiel (6,4) entrances, English.
- VERIFIED: Madame Ginko's job. Her club is the Yarai Ginza arcade (ARCA1F) door at (2,11), not the bar: the informant ("The Madame says she really wants to see you", new-moon line) sends you to the back room, where Madame Ginko asks you to clear the demons out of Toa TV. No new-moon wait needed at this point (moon was 2/8). All lines English. Also checked on the same floor: Club Ezekiel at (2,5) (members-only "Cretaceous" hints; the striped-shirt man is a disguised Jack Frost, "Hee-ho", "bring Lantern"), Sanpei's clinic (6,4), the antique shop (8,12), the curio owner (12,12), Gouma-den (6,14), the street NPCs. QA state build/qa/madame-done.state.
- FIXED: Toa TV stairway/elevator location window showed "東亜TV" (kanji) instead of "Toa TV": maze_vwf_patch.build_mazedata searched for the Japanese name with encode_text's VWF mode, which packs ASCII ("TV") into one word, while the MAZEDATA records store font tiles (0x001E 0x0020). Searching with vwf=False patches 115 *KAI*/*ELV* files instead of 107; the 8 new ones are ITVKAI0-5 and ITVELV0-1 (every name holding Latin letters). Verified on ITV1F stairs (0,7).
- VERIFIED: Toa TV Otherworld (Madame Ginko's job). The floors are linked by one-way stair animations (ITVKAI) that run corner to corner 1F<->4F and 4F<->8F, plus elevators on 2F-7F; for QA I poked RAM to turn a stair script into a warp (MAZEDATA at 0x240000; opcode 0100 0000 MM 02 XX YY, MM = 0x3e + floor-1, e.g. 0x42 = 5F, 0x45 = 8F). 5F boss scene (Yuria / Speedy / Mikiya, "Lord Orgone Ghost's energy") and battle English; 8F EXIT -> "Go to the TV Tower?" -> TV Tower 8F. Renamed the two "broadcast tower" lines (EVFILE_1 exit prompt, MESFILE walkway NPC) to "TV Tower" to match the location window (電波塔 everywhere). Level-up "*****" banner seen here is the known old-RAM case. QA state build/qa/toatv-5f-boss.state.
- VERIFIED: TV Tower (電波塔, IDEN*F, entered from Toa TV 8F EXIT). Walkway prompt "Go inside the TV station?", elevator floor list (15F/13F/8F/4F/1F), random-battle banners (SHUFFLE CARD, THUNDER-BREAK, VOLCANICKER) and the top-floor boss: Orgone Ghost's intro ("What happened to those three in the power room... The energy's not coming at all...", the line for having beaten the 5F trio) and battle all English; chest "IntInc. found." matches the incense naming. Reached the boss with the same QA warp poke (IDEN4F pitfall script at MAZEDATA 0x14E6 -> 0100 0000 4E 02 05 02 = IDEN8F (5,2)); after the fight the tower reverts to HDEN*. Madame Ginko's thank-you scene (EVFILE_1 326, via the (2,11) club after the tower; checked by copying the post-tower flag block 0x00203010 into a Ginza state) English. QA state build/qa/tvtower-done.state.
- VERIFIED: Marie's police job and Police HQ Otherworld (IST*, Chuo node (4,11,9) up). Marie's offer ("the request comes from the Hirasaki Police... Put the bad blood aside. Work is work."), Detective Isono at IST1F (3,4), the jailed suspect (ISTB1 (2,2), EVE 0x1a3), Inspector Momochi's rescue (ISTB1 (4,2), EVE 0x1a1), the police chief's office (IST3F (3,0), EVE 0x1a2) and the Kumbanda fight: all English. IST1F is a same-map teleport maze (0100 0002 58 ..); reached B1 and 3F with the QA warp poke (ISTB1 = map 0x57, IST3F = 0x5a; the poke must come after a scene's map reload settles). QA state build/qa/police-done.state.
- VERIFIED: Marie's police reward (50,000 yen) and the Chinatown/Guan Yu job offer: English.
- FIXED: HOSI.BIN magic-circle scene (Rei maps the five seals, 8 captions) was Japanese. translations/hosi.json via tools/insert_embedded.py; HOSI draws full-width font tiles, so it is encoded with vwf=False (20 tiles a slot). HOSI.BIN added to build_disc's patch list. Verified on the rebuilt disc.
- VERIFIED: Chinatown (Yarai (3,16,7) up). Rei's "go to Hibarigaoka" line, Otherworld Chinatown ICYU1F (teleport maze; QA reached the Guan Yu temple (10,14), EVE 0x1b0, by rewriting warp event 0x0c at 0x1576 to 5c 02 0a 0d), Guan Yu's lines and fight, then Chen Jianmin's reward (50,000 yen), Colonel Coopersmith and ">Obtained ID Card" at the Sichuan restaurant (CYU1F (3,6), EVE 0x1b1): all English. End of walkthrough chart 02. QA state build/qa/chinatown-done.state.
- VERIFIED: Tendo mansion (Hibari (5,17,7) up; Hibari ward map opens from Yarai (3,3,11) down). Takashi at the gate, the KUMI1F punk, Tenzan Tendo's lines (KUMI9F (1,5), EVE 0x1c1) and the fight: English. QA skipped KUMI2F-8F (1F stairs script 0x14c0 poked to warp 6c 02 01 04); the 1F NPC at (1,11) and the 3F message events (0x1c4/0x1c5) not seen. QA state build/qa/tendo-done.state.
- VERIFIED: Kumiko's parents' request at the agency (Hatano, ">Agree to rescue Kumiko?") and New City Hall (Chuo (4,23,23) right, SHI*): Mayor Fujiwara at 60F (SHI12F (3,0), EVE 0x1d0) incl. ">Obtained the chamber key.": English. QA warped 1F->60F (SHI1F stairs 0x14c6 -> 80 00 03 01). Ward-map edge direction is camera-relative (from Yarai (3,3,11) it was down once, right once).
- VERIFIED: City Hall 40F council chamber (SHI8F (3,12), EVE 0x1d1): Yamashiro and Sid's scene, Demiurge fight, Rei's ">Go to the Pseudo-Astral Plane?": English. QA state build/qa/astral-in.state (ASU1F).
- VERIFIED: Pseudo-Astral Plane (ASU1F, window label "Fake World" = 擬似異界, 10-char cap): Kyoji's soul (EVE 0x1d2, name substitution "BBC ABB" works), his gear stash (0x1e8), Sid with Kumiko (0x1e1) and the Sid fight; Avici Hell (MU1F): the Gaki (0x15 0x1e2), Charon on the River Sanzu (0x1e6; answer NO to "Do you care only about reclaiming your own body?", YES sends you back), waking up with Rei and back to the office: all English. Not seen on screen: Sid's post-fight lines (the QA fight helper clicks through them; every script.csv row has English). QA fight cheat now re-applies HP/status every 0.5 s (Demiurge's DEATH-RING otherwise game-overs). QA state build/qa/charon-done.state.
- VERIFIED: Yarai coin lockers (inside the Ginza arcade, ARCA1F (8,2), EVE 0x1f0): locker menu, empty locker, locker 0130 with "On Ancient Japanese Civilization" and ">Obtained the Professor's Memo.": English.
- VERIFIED: Sid's demand in Central Park (Chuo (4,22,19) left, appears after the memo: needs the real game state, the flag transplant alone did not open it) and the stone chamber lever (KOMIZ (1,3), EVE 0x1f2, ">There is a stone stopper. Turn it?"): English. City Hall is now a plain lobby ("Hirasaki City Hall clerk: May I help you?"); Chuo (4,23,23) left = Evil Woods (IYOZ). QA reached KOMIZ by poking the IYOZ exit (0x14b4) to warp 8c 02 01 02. QA state build/qa/lever-done.state.
- VERIFIED: Tomb (KOB*): B6F guardians Omagatsu (KOB6F (2,5), EVE 0x1f3) and Yasomaga ((14,5), 0x1f4) and their fights, the stone door (">The stone door looks like it can be opened." / "Go through the door?", (8,11)/(8,10)), and Sid's final speech on B8F ((2,7), 0x1f6, Princess Inaruna's revival, the Great Destruction): English. QA cheat sets the first enemy's HP (word at 0x00205682) to 1: Omagatsu has 3037 HP. QA state build/qa/sid-final.state.
- VERIFIED: Finale (KOB8F): Sid's defeat ("S-So... you did not come... this far for nothing..."), Princess Inaruna's revival and speech, her two forms (3 battle rounds with the QA cheat), her release ("...what... have I been doing?"), Kumiko's goodbye, Takashi borrowing the punk's body, Rei ("What do you want me to call you?" name prompt) and the closing narration ("And so, the Great Destruction that would have struck Hirasaki was averted." / "And a new Devil Summoner was born."): English. The credits roll and the game returns to the title. QA state build/qa/ending.state (credits about to load).
- DONE staff roll in English, Western order (user, 2026-12-06; tools/end_roll_patch.py): each name rendered with the
  dialogue Latin font into its 6/7-cell strip, tiles in a bank at END_ROLL file 0x4840 (zero run), the four FONT16
  base literals (0xcee4/0xceec/0xd138/0xd140) repointed. Readings from MobyGames' credits (macrons dropped; 河崎淳 is
  "Atsushi Kawasaki" there). UNCONFIRMED (no English source found): test players other than Kunihiko Kozai
  (Yasuhiro Kitahara 北原育大, Yoshihiro Sumitani, Takahiro Toda, Rei Otake 大竹麗, Takatoshi Akiyama 秋山隆利,
  Keiji Yoshimura, Natsuki Uryu, Kazuto Sekine, Takahiro Fujita 藤田崇洋) and special thanks (Etsuko Yoshida,
  Hiroaki Murai). Verified headless from build/qa/ending.state (C every 2 s, 360 s): every name English.
- SOLVED (not a bug): after Marie's library job the Library stays the normal map HTOS1F (index 0) until the
  agency's DDS-NET mail is read (office menu > NET access: Redman's "demons in Hirasaki" mail, all English).
  Then entering the Library loads the Otherworld ITOS1F (index 10). Moon phase / time passing does not matter
  (3/8 -> 7/8 tested). Same behaviour on the original disc. Route: agency > Go out > Ginza (0,8) west >
  Yarai (3,11) right = city map > Rinkai > (10,12) right, up. Mechanics, for later: the entry record
  0x00201000 (byte 1 = map index, 3/4 = start x/y) is written ~2 s after the step, MAZE loads it ~2 s later
  (MAZE 0x06030C78 -> 0x06036688, table 0x0604532C, 0x20 per map; ITOSB1/1F-4F = 9-13).
- FIXED: Load/Save memory buttons 本体 / カートリッジ -> SYSTEM / CARTRIDGE (tools/load_buttons_patch.py): raw RGB555
  104x24 sprites, lit + dim, same bytes in LOAD.BIN and SAVE.BIN (sprite tables LOAD 0x51680 / SAVE 0x50570).
  Kanji erased by colour (lit ink 0xFFFF + 0x8000 shadow, dim ink 0x8000 + 0xB166 highlight, at +1,+1), letters
  in the NEW GAME / LOAD serif. Verified headless: dim SYSTEM on the Load screen; the other three by poking the
  RAM sprite table's VRAM word 0x060716A0 (72A0 lit SYSTEM, 7780 lit CARTRIDGE, 79F0 dim CARTRIDGE): no cartridge
  in the runner, so the toggle is not reachable by keys. SAVE screen not looked at (same bytes, same patch).
- FIXED: DDS-NET page body (agency > NET access; tools/ddsnet_page_patch.py). The page is a raw 352x240 sprite in
  7 event files (EVN01B0 0x100; EVN0B01/0500/0501/0511/0993/1E63 0x23100); the Japanese body was shrunk to ~4 px a
  character (illegible on the original too), so it is replaced by a new in-world English front page in a 3x5 font.
  Verified headless from agency-first.state by poking the patched rows into the event file's RAM copy (0x283100,
  loaded before the state was saved); a fresh load of the file was not run.
- FIXED: TV news caption under Kyoji's photo (café, "Kyoji found dead"): N30.EVC in EVN0600.ECD (raw 128x100,
  file 0x29100) -> "KYOJI KUZUNOHA" in a 5x7 caps font (tools/kyoji_caption_patch.py). Checked in the preview
  only: cafe-hatano.state is past the scene and the route from yato-done to the café was not replayed.
- Event images: every ECD is a directory of named raw RGB555 images (16-byte entries: name, u32 offset from 0x100):
  BG_xx 320x224 / 352x240 backgrounds, MS_xx 64x96, UP_xx / N2x 128x100, DEVxxx.CHR demon art.
- FIXED: Japanese signs in 3D textures (tools/tex_signs_patch.py, TEX3D/*_CHR.BIN, 11 banks): 北山大学 (HOUT, DOUT)
  -> KITAYAMA, 閉館中 -> CLOSED, くずのは探偵事務所 -> KUZUNOHA DETECTIVES, 占いの館 -> HOUSE OF FORTUNES, 金王屋
  -> KINNO-YA, 不動産 / 丸瀬不動産 -> REALTY / MARUSE, 骨董 -> CURIO, 歯車堂本舗 -> HAGURUMA, 薬 -> DRUGS, 入室禁止 ->
  NO ENTRY, 研究室 (HDAI, IDAI) -> LAB, 動力室 -> POWER, 立入禁止 -> KEEP OUT, 消火器 -> FIRE, 市長室 -> MAYOR,
  市議会 -> COUNCIL. Checked in the preview; in game only that HOUT's texture sits in VDP1 VRAM at file+0xE080
  (kitayama-done.state), the signs themselves were not seen on screen. Left as is: Chinatown Chinese signs,
  calligraphy/decor, SHI 64's illegible tiny door plates, TAKASHI's DUM000 "Now Drawing" placeholder.
- 3D maps: extracted/MAZEDATA/*.BIN (Library = HTOS1F). Header longs are load addresses (base 0x00240000):
  +0x420 = 32x32 cells of 4 bytes (byte 0 walls/flags, byte 3 event id), so unvisited events can be read off
  the file. Player cell: 0x0604A100 = x (east +), 0x0604A104 = y (south +).
- RAM/data for navigation: 0x002028B8 = current map record (district, x, y, ?, facing; updated on entering a
  location); MAP2D table 0x0603DCC4 (8 bytes per node: district, x, y, 08, facing, 00, 09, type), e.g. Rinkai
  entry node 11 (09,21), Museum 26 (1C,0D), Library 24 (08,08). City view: screen-up = south (+x left, -y up).
  0x00202000 = arrival node when entering a district. MAZE's pad handler at 0x06031CF8 only runs with
  0x0020000C set (debug controls: next to it 0xF5/0xF6/0xF8/0xF9/0xFC commands); not the normal field menu.
- FIXED: title logo -> SHIN MEGAMI TENSEI / DEVIL SUMMONER (tools/title_logo_patch.py): the final screen is
  TESTLOGO.COF (VDP2 RGB888 352x240), its face behind the lettering restored from TAITLFIX.CPK's last frame
  (ffmpeg); the two intro sprites in TITLE.BIN (0x1ce64 120x28 red, 0x16644 288x53 gradient) redrawn. Font:
  macOS Trattatello, so the build needs macOS + ffmpeg. 悪魔召喚師 diamonds kept as a kanji subtitle. Verified
  headless (cold boot, Start at 30 s: sweep at 43-44 s, title at 46 s).
- FIXED (2026-12-06 leftover scan): last live program strings: demon-talk give menu Cash / Magnetite / Item /
  Give nothing, the [8016] / [8017] names (Kyoji Kuzunoha / Rei, COMBAT 0x0607451C / 0x0607452C) and the 4 EVENT
  fusion prompts (sprite strings, 4 x 20-word slots at 0x0607458E): translations/embedded_misc.json through
  insert_embedded (EXTRA rows). Bytes checked in the build; not seen on screen (needs demons to fuse / a demon demand).
  Scan left only noise, リザーブ records, quip tails after 8000, unreferenced (…名) placeholders.
- FIXED: name entry allowed only 3 Latin letters per name (one letter per 16-px slot, 3 slots a field). The Latin
  page now puts two letters in a slot (a pair, as the default address already used), so names and address fields
  take 6 letters: the first letter of a slot keeps the cursor there, the second completes it. B / <- deletes one
  letter (from the slot under the cursor first). Code: name_glyph_patch pick_copy (FONT16 tiles 0x745-0x74F) and
  bksp (tiles 0x668-0x66F); NAME pools 0x0603179C / 0x060318E4. Verified headless from a new game: "Tony" / "Yo",
  deletes, address "Toky" / "Ginza", job, confirmation, then DDS-NET ("Toky City", "Ginza Ward") and the mother's
  call ("Hello, Tony residence." / "Yo?"). Original quirk kept: END rejects a field whose 3 slots are equal
  (its "empty" test), e.g. "AAAAAA".
- FIXED: the Gouma-den fusion wrapper (gouma_vwf_patch WRAP) sat in FONT16 0xDE60-0xDF84, over the name-slot width
  entries 0xDF50-0xDF5F that fix_all / the name copy hooks write: moved to EVENT's zero block (0x06026200).
  Re-checked: fusion menu and Normal 3-way chart.
- DONE: text font Geneva (Apple) -> Pixel Operator (CC0), for a clean public release; title logo keeps Trattatello
  (user's choice). Build passes every fixed-slot width assert, all VWF tests pass; seen headless: CONFIG from the
  title, Load screen, room menu, DDS-NET dialogue. Dialogue is re-wrapped automatically from the new widths.
- FIXED: last Japanese signs in the Ginza arcade (ARCA, tools/tex_signs_patch.py): 占 lightbox -> FORTUNE TELLER,
  HOTEL 業魔殿 -> HOTEL GOUMA-DEN (HOTEL kept), 生体エナジー協会 -> BIO-ENERGY ASSOCIATION. Full ARCA sweep with real
  texture sizes read from the VDP1 command table (madame-done.state): every other text texture is English or
  already patched (INNOCENCE, CRETACEOUS, CLUB EZEKIEL, CLOVER GYM, SELF DEFFENSE [sic, original], BAR, HOTEL, GYM).
  HGIN / IGIN (the Ginza-named forest banks) have no text. Seen in game: BIO-ENERGY ASSOCIATION over its door
  (new textures poked into VDP1 VRAM); the other two checked in the preview only.
- FIXED: title -> OPTION hung (black screen; reported by the user on real play). name_glyph_patch pointed CFG_SET's
  FONT16 load at its reload wrapper ld_e934, which lives inside FONT16 in low RAM: in-game the font is resident,
  but from the title it is not, so the CPU ran zeros. CFG_SET now has its own trampoline at 0x06026000 (unreferenced
  zero block): original loader, then fix_all from the freshly loaded font. Verified headless: cold boot -> OPTION ->
  English CONFIG -> back to the title. In-game CONFIG not re-run (same loader + fix_all sequence as before).
- FIXED: Gouma-den fusion screens (tools/gouma_vwf_patch.py). They load FONT12 over FONT16's first 432 tiles and
  drew the {F12} SHOPSMP strings one 12-px tile per letter: FONT12 has m/n swapped and an s-like g, and English
  overflowed every box ("2-way fu" over the next row). Now {F12} strings are packed ASCII; the 5 EVENT loops that
  draw them with 0x0603B760 (menus, help, symbols legend, charts, search) go through a wrapper (code in unused
  width-table entries, FONT16 0xDE60) that draws pairs proportionally and fixes the loop's X; ASCII glyphs are
  raised 3 rows there and, in the 12-px dialogue mode, in Victor's header line (pre-blitter at 0x06026100).
  FONT12 m/n/g fixed for the 8-byte name drawer. Chart race names = races.json names, cut to <= 26 px
  ("Meg.", "Kish."; footnote explains). Verified headless (build/qa/gouma-fusion.state, new FONT16/SHOPSMP/EVENT
  sites poked): menu, Fusion symbols, Fusion search > Fusion rules > Normal 3-way chart + Reading charts, View
  status, Victor lines. Not seen: 2-way/3-way/sword fusion with demons (QA party has none), result screens.
- OPEN graphics: the status panel's second currency icon under
  "¥" (magnetite?) not checked against the original.
- Next: Latin name entry (user's call; also fixes the city banner), then a debug warp to reach 3D interiors.
- Headless QA (preferred over smoke.py, no window or focus): ~/develop/ymir-headless (README there), ~3.6x real
  time. Route to name entry, cold boot: Start every 6 s 14..104, 112 down, 114 C (NEW GAME), Start every 6 s
  120..204 (intro), name screen by ~213; first C moves the cursor into the grid.
- DONE Latin name entry (tools/name_glyph_patch.py), verified headless through to the city: typed names narrow in
  the fields, summary and dialogue ("Hello, ABB residence", "So, CC, where do you live?"); default address and city
  banner "Hirasaki  Asahi" (was "Hirasa": city/ward tile arrays hold 3 slots, so 3-letter string slots).
  Full route (presses 1.5 s apart; C/Start held 0.3 s, D-pad 0.15 s or it auto-repeats): name screen ~215 s;
  End refuses a name whose first 3 slots are equal ("AAA" = empty, original rule); Start = next field / End on the
  name page only; code-name and address pages: D-pad to End (first press only focuses the grid; left from column 1
  wraps to End); hallway "Go out" = down, C -> city ~355 s.
- DONE job page columns: a padded pair (odd tail) now ends its phrase, so "Student" no longer glues onto
  "Office worker". Left as is: job rows still visible behind the "Is this OK?" summary (nothing in that state
  clears the grid, so most likely original behaviour; not compared with the Japanese disc), cursor box is the
  3-kanji width, code name shows one letter per 16-px cell like the original A-Z names (joining those tiles would
  also pack the A-Z grid).
- Verified headless: save in the room (slot shows "ABB  BBC  Home"), cold boot + LOAD lists and loads it, city
  banner still "Hirasaki  Asahi" after the load (LOAD copy + width rebuild); Redman's line "...Asahi Ward in
  Hirasaki City, huh? Hirasaki is a nice place." (script codes [801B]/[801C]). Saves were written to a scratch
  copy of the backup RAM (runner --bup-rw), never the profile.

## How the pass works
- `python3 tools/review.py export` → `work/review/00..09.tsv` (00-03 EVFILE_0, 04-06 EVFILE_1, 07 EVFILE_2, 08-09 MESFILE).
- Reviewers write `NN_rev.tsv` + `NN_notes.md`; `review.py apply NN` merges into translations/; then `tr.py sync`,
  `build_disc.py`, fold new terms from the notes into `glossary.md`.
- Space: EVFILE_0 has ~2 KB free, so chunks there have small growth budgets.

## Next
1. Rebuild + in-game check once Track 1 .bin is back.
2. Gaps: hero default names (2/6), name-entry screen, `csv/embedded.csv`, NORMCOM fixed-width ASCII drawer.
