# Reviewer brief: story / NPC quality pass

You revise an existing English first pass of *Shin Megami Tensei: Devil Summoner* (Saturn, 1995): a dark,
urban, adult occult-detective RPG set in a modern Japanese city. Players complained that earlier English
patches read like machine translation. Your job: make each line read like a professionally localized
1990s Atlus game while staying faithful to the Japanese.

## Input / output
- Your chunk: `work/review/NN.tsv` (columns: n, where, japanese, english). Lines are in game-file order, so
  read neighbours for context. `where` is `FILE#index`.
- Write **only the lines you change** to `work/review/NN_rev.tsv`: `n<TAB>new english`, one per line, no header.
  Leave good lines out; an unchanged line counts as an error.
- Write `work/review/NN_notes.md`: new names or terms you met (Japanese → English), and any line where
  you're unsure of the meaning, with its n. Keep it short.
- Run `python3 tools/review.py check NN` and fix everything it reports until it exits 0.
- Do **not** run `review.py apply`, and don't edit any other file (no translations/*.json, glossary, tools).

## Hard rules (the checker enforces the first three)
- Control codes stay exactly as in the Japanese: `[WAIT]`, `[CLR]`, `[80xx]`, `{xxxx}` in the same count and
  order. `[NL]` is free: text is re-wrapped by pixel width automatically, so normally don't write `[NL]`;
  keep an existing `[NL]` only where it marks a deliberate break (menus, choices, name entry).
- A box (text between `[WAIT]`/`[CLR]`) holds at most 3 lines of ~318 px (about 55 characters per line).
- **Size budget**: the game file is nearly full. Your chunk's total growth must stay under the budget the checker
  prints. Better English is usually shorter: cut padding, not meaning.
- ASCII only, plus `…` if needed (it costs a full tile; prefer `...`). No curly quotes, no em dashes (use `--`
  sparingly or rephrase).
- Speaker prefixes (`Kumiko: `) and `>` narration markers stay; speaker names follow `glossary.md`.
- `[8016]`, `[8017]`, `[8019]`, `[NAME]` etc. expand to names; keep the sentence grammatical around them and
  never glue a suffix onto one (`[8016]'s` is fine, `[8016]ing` is not).

## Style
- Names and terms exactly as `glossary.md` (read it first). Demon/item names: `translations/names_*.json`,
  but those are cut to 8 characters for menus: in dialogue write the full name (Dantalian, not Dantalin).
- No honorifics, Western name order.
- Natural, idiomatic, era-appropriate English. Contractions in speech. Vary sentence rhythm. Kill
  translationese: "It is that...", "As for...", "I wonder if...", needless "Hey,", literal "please take care of
  me", "Thank you for your hard work", over-literal "That's right" or "I see" chains.
- Keep each character's voice: thugs and punks talk rough (dropped g's are fine, sparingly), the professor is
  pompous, cops are curt, Sid is a showy, theatrical villain, the old are old. Kumiko and Rei sound like real
  young women, not textbook dialogue.
- Jokes, puns and wordplay keep their punch even if the literal meaning shifts. Onomatopoeia and laughs
  (`Uhehe`) may be adapted to English equivalents.
- Don't add content, explain the culture, or tone down violence or sexuality.
- Fix outright errors in the first pass (wrong meaning, wrong subject, wrong speaker) above all; note them in
  NN_notes.md with "MEANING:".

## Demon talk (chunks 10-24, one personality file each)
- These are the negotiation lines a demon of that personality says in battle: begging, threats, haggling, joining
  ("[8012] [8010]" = race + name), leaving. One voice per file; make it consistent and fun to read:
  GRL gal (valley-girl slang) · LADY refined lady · TLK_YNGM punk · TLK_HIRK haughty noble lady · TLK_BOY child ·
  TLK_BST stilted beast · TLK_KOFU samurai (archaic) · TLK_CRZY unhinged · TLK_WEST Kansai comic (folksy, "ya") ·
  CLD_F little girl · KEMO caveman, ALL CAPS · NBL_M gentleman knight · CYNI deadpan cynic · JIJY old geezer ·
  SLM stuttering slime.
- Chunk 10 (GRL) also holds lines shared by every personality file: keep those voice-neutral if they read as
  system text (`>` narration, prompts).
- The demon-talk box is narrower in words: at most 20 encoded words per line (the checker counts it), 3 lines.
- `[8004]` is a short pause and may be moved or dropped; `[8013]`/`[8014]` are item names, `[8010]`/`[8012]` demon
  name/race.
- These files have plenty of space; the budget is not a concern, line fit is.

When done, reply with: lines changed, budget used, and the top 3 meaning errors you fixed.
