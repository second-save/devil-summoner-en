# Shin Megami Tensei: Devil Summoner (Saturn, JP Rev B, T-14403G): text and font research

## Quick start

```sh
python3 -m venv .venv && .venv/bin/pip install pillow numpy      # already done
python3 tools/extract_iso.py "<Track 1>.bin" extracted            # 1981 files + files.tsv
.venv/bin/python tools/build_table.py                             # table/font16.tbl, table/font12.tbl
.venv/bin/python tools/extract_all.py                             # csv/script.csv, database.csv, embedded.csv
# translate: fill the "english" column (leave blank = keep Japanese)
.venv/bin/python tools/insert_eve.py csv/script.csv extracted build   # rebuild .EVE files
.venv/bin/python tools/patch_disc.py "<Track 1>.bin" patched.bin files.tsv EVFILE_0.EVE=build/EVFILE_0.EVE ...
```

The original image is never modified. `patch_disc.py` writes into a copy and regenerates EDC/ECC; its
EDC/ECC output was checked against original sectors.

## Disc layout

- Track 1 is MODE1/2352 with ISO9660. Track 2 is CD audio.
- `A.BIN` is the main program, loaded at `0x06004000` (IP.BIN first-read address).
- Overlays are loaded at `0x06020000`: `EVENT.BIN` (field and events), `NORMCOM.BIN` (menus), `COMBAT.BIN`,
  `TITLE.BIN`, `MAZE.BIN`, `NAME.BIN`, `SAVE.BIN`/`LOAD.BIN`, and others. Each base was found by counting
  literals that land on function prologues.
- `*.CPK` files are Sega FILM/Cinepak videos, `*.ECD` files are event graphics bundles (BG, portrait, sprite
  `.EVC`), and `MAZEDATA/` holds map data. None of them contain script text.
  Only BGDATA/START2.CPK (TV news after NEW GAME) has speech: subtitled by tools/fmv_subs_patch.py (chunks padded to 4
  bytes or the Saturn player stalls).

## Fonts

| file | format | use |
|---|---|---|
| `FONT16.FON` | 1872 glyphs, 16×16, 1bpp, 32 B each | **all dialogue, menus and names**. The text encoding is simply the index into this file |
| `KANJI.FON` | 7806 glyphs, 16×16, JIS X 0208 order (`(ku-1)*94+(ten-1)`) | name entry, save/load. Its Greek slots (row 6) hold extra custom kanji (痺 踪 祠 國 彌 礒 拉) |
| `FONT12.FON` | 432 glyphs, 12×12 in 16×16 cells | Devil Analyzer-style UI. 0x00–0xBF match FONT16, but its kanji set is different (`table/font12.tbl`) |
| `FONT8.FON`, `FNT8X12.FON`, `FNT12X12.FON`, `FONT6.FON`, `ICON.FON` | small fonts | HUD and numbers (not analysed yet) |

`table/font16.tbl` was built automatically. 1806 glyphs matched `KANJI.FON` bitmaps exactly, giving their JIS
code. The Latin glyphs (0x01–0x3E: `0-9 A-Z a-z`), the `10/11/12` glyphs and the custom kanji were set by hand.
No tile used in any extracted string is unmapped.

FONT16 layout: `0000` space · `01-0A` digits · `0B-24` A–Z · `25-3E` a–z · `3F-75` hiragana ·
`76-AC` katakana · `AD-CC` punctuation and symbols · `CD-FF` voiced kana · `100-110` symbols ·
`111-5F9` kanji · `5FA-74E` empty (`＊`) · `74F` special.

**About 340 tiles (0x5FA–0x74E) are free**, and every kanji slot can be reused once the script is in English.

## Text encoding

Big-endian 16-bit words. Values below `0x0750` are FONT16 tile indices. Values from `0x8000` up are control codes:

| code | CSV tag | meaning (from usage and code) |
|---|---|---|
| 8000 | `[END]` | end of string |
| 8001 | `[NL]` | newline |
| 8002 | `[CLR]` | wait for a key, then clear the box |
| 8003 | `[WAIT]` | wait for a key (end of page) |
| 8004 | `[8004]` | short pause (used for stutters) |
| 8005 | `[8005]` | full-box pause (set by the renderer) |
| 8006 / 8007 | | player given name / family name |
| 801B / 801C | | ward / city name (from DDS-NET registration) |
| 8023 | `[NAME]` | DDS-NET handle |
| 8010–8019, 801F | | inserted demon, actor or item names (8019 demon name, 801F race, 8016 actor, 8017/8018 item) |
| 8022 | | number |
| 8020, 8024–8026 | | start or end of a highlighted span (likely colour) |

Speakers are part of the text (`名前：…`), so they are translated in place.

Some 8-bit name fields (`DVLNAME.DAT`, item and spell names, `CHARNAME.DAT`) use **one byte per tile**,
so only tiles below 0x100 can appear there.

## File formats

### `.EVE` (21 files, 64 KiB each): all dialogue
- `EVFILE_0/1/2.EVE` story · `MESFILE.EVE` NPCs · `SHOPSMP.EVE` Gouma-den, shops and system ·
  `COMBDATA/TLK_*.EVE` and others: demon negotiation by personality · `BOSSTALK.EVE`.
- `0x0000` script entry table · `0x0800–0x47FF` event bytecode (scripts refer to messages by index)
- `0x4800` message pointer table: u16 offsets in **words**, relative to `0x5000`, ending with `0xFFFF`
- `0x5000–0xFFFF` message data (each message ends with `8000`). Several entries can share a pointer.
- Runtime: `msg = *(u32*)0x06062594 + ptr*2`, where `ptr` is read from `*(u32*)0x06062590 + index*2`.
  Pointers are u16 word offsets, so they can reach up to 128 KiB beyond the data base.

### Database
| file | layout |
|---|---|
| `DVLNAME.DAT` | 319 × 8 bytes, 8-bit tiles |
| `CHARNAME.DAT` | 6 × 8 bytes, 8-bit (default names) |
| `ITEMNAME.DAT` / `MAGNAME.DAT` | 0x60-byte records: u32 flags, 8-byte name (8-bit), 16-bit description |
| `NORMHELP.DAT` / `BTL_HELP.DAT` | fixed 84 / 44-byte records of 16-bit text (leading `0000` = centring spaces) |
| `BTL_SRF.MDT` / `BUTU_SRF.MDT` | u16 word-offset table (ends with `FFFF`) + 16-bit text at `0x400` |
| `BTL_MES.MD8` | developer English placeholders, 8-bit (`byte-1` = tile, `40` = space, `80` = end) |

### Strings embedded in program overlays (`csv/embedded.csv`)
Demon races, resistances, battle quips and similar text, found by a heuristic scan of `*.BIN`
(the same table is often duplicated in `EVENT`, `NORMCOM`, `COMBAT` and `DA_3D`). Translations can be
inserted in place up to `size_limit` words. Anything longer needs the referencing pointers mapped first.

## Renderer (in `EVENT.BIN`, base `0x06020000`)

- `0602BB38` **text interpreter**. It reads a word from `*0x060BF6E0`. `0000` (space) only advances the
  cursor. Values below `0x8000` go to `0602BC4C`, and control codes go to `0602BF4C`/`0602C0F8`.
- `0602BCC0` **glyph blitter**: `glyph = *0x06062598 + tile*32` (FONT16 in RAM). It draws 16 rows ×
  4 nibbles into a 4bpp linear bitmap (`*0x06067C90`), using the expand table `0602B9F4` and mask `0602BA14`.
  Blank pixels are transparent. It adds a 1-pixel drop shadow (right and down).
  Pixel X is addressed in **4-pixel units** (`x>>2`).
- `0602BE04` **cursor advance**: `X += *0x06076754` (advance). When `X >= *0x06076E24` it starts a new line
  (`Y += *0x0607675C`), and when `Y >= *0x06076E2C` the box is full (sets `8004`/`8005`).
- Box setup at `0602B2F4`: width `0x140` (320 px), height 48 (3 lines), advance **16**
  (`0602B2FE: E210 mov #16,r2`, file offset `0xB2FE`), line height 16. That gives **20 tiles per line, 3 lines
  per box**, matching the `01234567890123456789` ruler string left in `SHOPSMP.EVE`. Another mode at
  `0603B58A` uses a 12-px advance (FONT12).

## VWF (implemented, emulator-tested): `tools/vwf_patch.py`

- `0602BCC0` blitter rewritten (same ABI `r4=tile r5=X r6=Y`): plots at any pixel X and clips at the box
  width. **Pixel-identical to the original for Japanese**: `tools/test_vwf.py` runs both versions in an SH-2
  emulator (`tools/sh2emu.py`) on random glyphs and on a full box with auto-wrap, spaces and newlines.
- `0602BC4C` (text-char entry) and the old advance routine are replaced by the VWF cursor. A negative X means
  start of line, and P (`0602BCBC`) is the advance of the previous glyph. Japanese tiles still advance by the
  game's own value (16, or 12 in the FONT12 mode). Auto-wrap and box-full (`8004`/`8005`) work as before.
- **Text words `0x2020-0x7E7E` hold two ASCII characters**, so English is about 1.05× the Japanese size.
  Character c is drawn from FONT16 tile `0x600 + c - 0x20`, and its width comes from the table at FONT16 offset `0xCC00`.
  Tiles 0x600–0x662 were unused.
- Latin font: `table/latin_font.*` = Pixel Operator (Jayvee Enaguas, CC0 1.0, `table/fonts/`) rendered 1-bit by
  `tools/make_latin_font.py table/fonts/PixelOperator.ttf 16 13 table/latin_font` (same rows as the old Geneva 12:
  caps 4-12, x-height 6-12, descenders to 14). Narrower than Geneva except `1 l j [ ] { } ^` (+1-2 px).
- `tools/vwf_wrap.py` wraps English to 318 px and at most 3 lines per box, counting name placeholders as 64 px.
  `tools/preview_vwf.py` renders text through the patched code to a PNG.
- `tools/build_disc.py` builds `build/Devil Summoner EN test.cue` (add `--with-cfg` for the fixed-width config labels).
- NORMCOM sprite-texture strings `0x060391E4` (CONFIG-style, `8000`-terminated, glyph `0x06038BA8`): replaced by a jump stub
  to VWF code in FONT16 tile 0x6B0 (pairs + widths). Japanese identical (tested). `0x06039108` draws ASCII byte strings
  (already Latin), and `0x06039394` draws numbers. Both are untouched.
- **Names (option A, done)**: 8-byte name fields keep one byte per character. FONT16 tiles 0x0B–0x3E (A–Z, a–z) are
  redrawn narrow, and the unused tiles `C1`/`C2`/`C3`/`B1` become name space / '-' / '.' / apostrophe
  (`font_build.encode_name`). Every renderer reads widths from a single **per-tile width table** (FONT16 offset
  `0xD800`, 2048 bytes, 0 = default advance). The dialogue and CONFIG renderers use it only in their 16-px mode, so the
  FONT12 modes are unchanged. `insert_names.py` writes DVLNAME, CHARNAME and the ITEMNAME/MAGNAME name fields.
  Limit: **8 characters**. Side effect: Latin letters inside Japanese text ("DDS−NET", "MAX") also become narrow.
  Equivalence tests build the font with `names=False`.
- Previously: Each name is 8 bytes; loops copy or draw it
  byte by byte (`extu.b` → tile), e.g. NORMCOM `0x06028E98`, which goes through `0x060298B4`. There are 11 references to
  DVLNAME and 11 to CHARNAME across NORMCOM, COMBAT and EVENT, plus the item and spell name loops.
- Battle messages: `0x0604DC8C` types one character of `BTL_SRF` (table `0x002FE000`, text `0x002FE400`) per call
  through the column wrapper (`r4` = row start, `r6` = column byte `0x0607099A`; `8001` = newline, `8010` = pause).
  The wrapper has **4 tracking slots**, so typewriter text interleaved with other menu drawing stays correct (tested).
  `insert_mdt.py` rebuilds BTL_SRF (176 px lines, ≤ 8192 bytes) and BUTU_SRF (320 px, ≤ 6144 bytes);
  `--roundtrip` reproduces the originals exactly.
- `patch_disc.py` now updates the ISO directory size when a file changes size.
- Encoders: only English is packed as ASCII pairs. Japanese text (which may contain Latin letters such as
  "DDS−NET" or "GO") is re-encoded with the original tiles, so all 10,146 untranslated EVE messages are identical.

## Field menus (`NORMCOM.BIN`) and the shared column wrapper
- NORMCOM loads at `0x06020000`. Low-RAM file map: FONT16 `0x0021A000`, ITEMNAME `0x00228C00`
  (code uses base `0x00228BA0` with a 1-based index), MAGNAME `0x0022F7A0`, NORMHELP `0x00204800`, BTL_HELP `0x00204400`,
  DVLNAME `0x0023F5D0`, CHARNAME `0x0023FFD0`.
- The blitter `0x06027F30` is identical to COMBAT's `0x060470F8`, so it gets the same pixel-precise rewrite. The
  description window `0x0602EA40(index, mode)` (note the reversed argument order) handles mode 2 items, mode 1 spells,
  mode 3 via `0x0602EBE4`, and otherwise NORMHELP. It is rewritten with VWF.
- **Column wrapper** (`0x06027B80` in NORMCOM, `0x06046D48` in COMBAT; "draw word at column", r4 position, r6 column):
  replaced by a jump stub to VWF code stored in **FONT16.FON tiles 0x670 / 0x690** (resident at `0x0021A000`). It
  tracks the fixed-grid position `F = r4*2 + r6*16`. A call at F+16 continues the previous string and is shifted by the
  accumulated (width − 16), so every menu loop gets VWF and two-letter words unchanged. Japanese is identical (tested).
- `insert_db.py` also writes NORMHELP (41 words) and BTL_HELP (21 words).

## Battle (`COMBAT.BIN`, base `0x06020000`): `tools/combat_vwf_patch.py`
- **Demon talk**: the layout engine (`0x06051ECC`) stores words in a 3 × 20 grid at `0x06073FDC` (42 bytes per line,
  colour byte per cell at `0x0607405A`, column `0x06074099`, line `0x0607409A`; overflow overwrites column 19, with no
  wrap). `0x06051A08` redraws the grid into a 4bpp 320×48 buffer (`*0x060721DC`, font `*0x060721E0`) via
  `0x060518EC` (already pixel-precise). Both are rewritten: grid X advances by glyph width, and ASCII pairs are accepted.
  Lines are limited to **20 words** (40 Latin characters). `vwf_wrap.wrap(max_words=20)` handles this and `insert_eve`
  applies it to `COMBDATA/`.
- **Description window** `0x06047930(mode, index)`: mode 7 shows item descriptions (ITEMNAME at `0x00228BA0`,
  96-byte records), mode 8 spell descriptions (MAGNAME at `0x0022F740`), other modes battle help (BTL_HELP,
  `0x00204400` + 44·k). It draws into the VDP2 bitmap at `0x25E60000` (512 px wide, rows of `0x800` bytes per 8 lines).
  It was rewritten with VWF. The blitter `0x060470F8` (also used for numbers) was made pixel-precise and now returns the glyph width.
- Tests: `tools/test_combat_vwf.py` (Japanese identical to the original, plus English previews).
- `tools/insert_db.py` writes item and spell descriptions (41 words, 330 px per line).
  `build_disc.py --test-placeholders` fills untranslated demon talk and descriptions with tagged test text.

## CONFIG screen VWF (`CFG_SET.BIN`, base `0x06020000`): `tools/cfg_vwf_patch.py`, `tools/patch_cfg.py`
- FONT16 is loaded at `0x0021A000` (low RAM). Each label is its own VDP1 sprite texture (16-bit colour,
  records of 16 bytes at `0x060625C0`: +0 width, +12 VRAM offset / 8). `0x06027B64` / `0x06027C20` draw one
  16/12-px glyph into a texture (shadow `0x8000` at +1,+1). `0x06027E74` / `0x06027ED8` loop over a string,
  stepping X by 16 / 12.
- Both loops are replaced by one shared body that uses the width table for Latin tiles and accepts packed ASCII
  pairs. Japanese output is pixel-identical (`tools/test_cfg_vwf.py`).
- Strings: page 1 at `0x9E2A + 16*idx` (8 words, word count at `0x9E02 + 2*idx`, idx 1–18). Page 2:
  `0x9F6A` (9 words), `0x9F7C` and `0x9F8E` (4 words), magic order `0x9FA0 + 10*i` and item order `0x9FC8 + 10*i`
  (5 words each). Word counts on page 2 are code immediates, so pad with `0000` (blank tiles draw nothing).
- There is no runtime clipping. `patch_cfg.py` refuses English wider than the original texture (Japanese count × 16 px).

## Plan for English (original analysis)

Space budget per `.EVE` (45,056 bytes of text). The estimate assumes about 2.3 English letters per Japanese character:

| approach | result |
|---|---|
| 1 letter per 16-px tile | ~2.2× the Japanese size. **Fits nowhere** in the large files, and only 20 letters per line |
| **2 letters per tile ("bigram font")** | ~1.15×. 18/21 files fit. `EVFILE_0` (~56 KB), `EVFILE_1` (~50 KB) and `MESFILE` (~49 KB) overflow |

Recommended approach:
1. **Bigram font with no code changes.** Redraw FONT16 kanji and free slots as pairs of 8-px letters
   (about 1,700 most frequent English bigrams plus single letters). Keep 0x00–0xFF kana and punctuation
   untouched until names are done. The encoder then greedily packs text into pair tiles. Because blank
   pixels are transparent and the shadow is automatic, glyphs can be drawn in any style.
2. **Alternative or upgrade: an 8-px advance.** Patch `0xB2FE` to `E208` (advance 8 = 40 columns),
   with a half-width glyph per tile. This doubles the line length but also doubles text size. A real
   VWF (4-px granular) would need a width table read inside `0602BE04`.
3. **Overflowing files:** confirm the RAM size of the `.EVE` buffer (find who sets `0x06062590/94`). If it is
   bigger than 64 KiB, extend the file (pointers reach 128 KiB). Otherwise move text into the unused
   bytecode pages (`EVFILE_0` 0x3800–0x47FF is empty) or into a second buffer.
4. **8-bit name fields** (demons, items, spells: 8 tiles max) need either an 8-bit bigram subset of tiles 0x01–0xFF
   or a routine patch in `NORMCOM.BIN`. This has not been analysed yet.

## Open questions / next steps
- Where `.EVE` files are loaded (`0x06062590/94` setters) and the buffer size.
- Menu, battle and analyzer renderers in `NORMCOM.BIN`/`COMBAT.BIN`: whether they use the same blitter,
  and how 8-bit names are drawn.
- Pointer tables for the strings in `embedded.csv`.
- Text baked into graphics (title, menus, `TAITLFIX`, `DEVILS.CG`, Cinepak videos) is not covered.
- `今拉の 月は` (COMBAT.BIN) is probably 今宵 in an unused string, or a bug in the original game.

## Translation workflow (2026-11-05)
- `tools/tr.py dump <csv> file=…|kind=… N` writes work/batch.json; write `work/batch_en.txt` (`id<TAB>english`); `tr.py apply <name>` merges into `translations/<name>.json` after checking control codes (except [NL] and [8004]), name length, and demon-talk box overflow (max 3 lines / 20 words per line); `tr.py sync` pushes all translations into the CSVs; `build_disc.py` rebuilds the test disc.
- Demon talk: one JSON per personality (demon_grl, lady, yngm, hirk, boy, bst, kofu, crzy, west, cld_f, kemo, nbl_m, cyni, jijy, slm). Voices: gal / refined lady / punk / haughty noble lady / child / stilted beast / samurai / crazy / Kansai comic ("ya") / little girl / caveman ALL CAPS / gentleman knight / deadpan cynic / old geezer / stuttering slime.
- Join line pattern `[8012] [8010]` = race + name ("I am Pixie ..."). [8013] requested item, [8014] given item, [8017] party member speaking (Rei/Kumiko), [8016]/[8015] hero names.
- Space after translation: every COMBDATA file still has ≥14 KB free; EVFILE_0 2 KB, EVFILE_1 3.9 KB, MESFILE 4.3 KB.

## First-person (3D) mode text: `MSGR.COF`
- Dialogue in first-person exploration is drawn by `MSGR.COF` (loaded at `0x06060000`), not EVENT.BIN. It holds a
  relocated copy of EVENT's renderer (EVENT address + `0x430AC`) with its own variables:
  X `06079AA8`, W `06079AA4`, Y `06079AB0`, BOXH `06079AAC`, ADV `06079594`, LINEH `06079598`, FONTP `06075E88`
  (statically `0x0021A000`), bitmap `06079568`, colour `0607A8C4`, pending `0607A8D0`, state `06079728`.
- `tools/msgr_vwf_patch.py` reuses vwf_patch's generators with these addresses. Part 2 (cursor code) is 4 bytes too
  big for MSGR's region C (the X/W/Y/BOXH fields are in a different order), so it runs from FONT16 tile 0x710. The
  name and menu loop helper is in tile 0x700. MSGR's leading zero block is runtime data (DA_3D uses it), so don't use it.
- `tools/test_msgr_vwf.py`: Japanese is identical to the original (blitter, dialogue line, menu loop), plus an English preview.
