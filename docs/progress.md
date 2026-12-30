# Progress

## 2026-12-09 - Start: survey
Finished:
- Read the Macross VF-X, Macross Plus, Gatchaman PS1 and Yamato PSX docs; project set up the same way
  (CLAUDE.md, NOTES.md, docs/). Copied disc.py, cdsector.py, build_disc.py, sjisscan.py, timscan.py, rawfile.py,
  xasplit.py from Macross VFX1; new paths.py and fgt.py (archive split).
- Extracted the disc (work/disc) and split FGT0.BIN into its 384 pieces (work/fgt).
Learned (NOTES.md): no Shift-JIS text anywhere; no standard TIM pictures; pictures are raw 8-bit with palettes
  (ending "CONGRATULATIONS" picture found). 20 movies, XA voice files PK0/PK1 and TK00-13.
- Identical rebuild: build_disc.py --all (every data file rewritten) gives the original md5 on both tracks
  (test disc deleted after the check). Its VF-X notes (ZZZDUMMY filler, rev1) still to clean up.
Not yet: whether the program finds FGT0.BIN pieces by the IDX or by fixed sectors (matters only if a piece grows;
  same-size picture edits are safe).
User decisions (recorded in docs/PLAN.md, CLAUDE.md, GLOSSARY.md): Tatsunoko vs. Capcom names; repo
  github.com/shadwolf-labs/tatsunokofight-psx1-en; fight shouts not subtitled; no git until finished.
Next: boot in the emulator and map the game flow; full picture survey; voice/movie survey.

## 2026-12-10 - Survey, layout tables, all text pages in English (unattended, user asleep)
Finished:
- Game flow mapped in PCSX-Redux (NOTES.md "Game flow"); save states for title, menu, team select, Volter story.
- FGT0 archive understood: picture packs + layout tables (NOTES.md). tools/story.py, tools/layouts.py
  (work/layout: every picture of the game rendered), tools/pagesheet.py (text pages for transcription).
- All 153 grey text pictures transcribed (script/ja/pages.tsv) and translated (script/en/pages.tsv):
  74 story dialogue pages (339-359), 64 win quotes (253-268), 15 config help lines (230).
- tools/textpage.py draws English into the 4-bit pages (Roboto 13 px, the page's own grey ramp);
  tools/build.py puts it all into FGT0.BIN (same sizes, in place) and makes test discs.
- Checked in PCSX-Redux: Volter story scene 1 (both pages, captures/tp1), CONFIG help (captures/cfg).
- Speech: three Whisper models running on all 254 audio files (work/audio/asr_*). TK*.XA = story voices.
Not yet: pieces 360-378 (vertical text, layout unknown), name logos, memory-card atlas, gallery captions,
  credits, title, voice and movie subtitles.
- (later, same night) Stage narration pages 360-378 found and translated (25 pages). Name logos: VS screen,
  character select, and the fight KO/win plate (compressed sprites in the program; tools/spr.py). All checked
  in PCSX-Redux (captures/gn4 narration, captures/fb character select + VS, captures/fn win plate).

## 2026-12-10 (later) - title screen, memory-card messages, movie subtitles
Finished (test disc test_tl6, older test discs deleted):
- Title screen in English: "TATSUNOKO FIGHT" logo, English copyright line, "Translation by shadwolf-labs"
  (tools/title.py). Checked from boot in PCSX-Redux and DuckStation (captures/boot4, captures/ds1).
- Memory-card messages in English (tools/memcard.py: new word atlas in piece 285 + message tables in the
  program). Checked from boot in both emulators (captures/mc4, captures/ds1).
- Movie subtitles (tools/moviesubs.py, script/movies.json): the four narrated story movies MA01-MA04, plus an
  English caption under every Japanese series logo burned into the song movies, the AI_* logo clips and the
  opening's katakana logo. Checked in PCSX-Redux: MA01 from a real boot (captures/ms2), MA02 via Volter's route
  (captures/ms5), opening caption from boot (captures/ms3); DuckStation: opening caption (captures/ds1).
- The fight-name sprite change (spr.py) now also runs from a real boot (it is in the same program file).
Learned: the movie player lives in archive piece 221 (not the program); program bytes $80043EA0-$800464A0
  and RAM above $801A0000 are unused everywhere (NOTES.md). Redux breakpoints need YM_REDUX_ARGS=-debugger.
Didn't work: loading the movie code into memory from a team-select save state crashes (another overlay is in
  that memory then); test movies from boot or with only the resident part memory-loaded.
Still to do:
- Not yet checked in the game: MA03/MA04 (late story), the series openings' captions (GAT/CAS/POY/TEK_OP),
  credits, win screens, gallery lists, 2P logos.
- Voice subtitles for spoken lines with no text on screen (character intro speeches in TK*.XA): Whisper is
  finished (work/audio/asr_*), merging + a voice-subtitle hook still to do.
- Gallery picture captions (297/306/315/324/334), Volter thumbnail 229_16, pieces 214/216/219/233/234/383.
- Script xlsx; GLOSSARY full roster.
(work/lay: already gone, 2026-12-12);
  please confirm the staff-name readings and the new movie terms in docs/DECISIONS.md.

## 2026-12-11 - Voice subtitles, Training list, every movie and the staff roll checked (unattended)
Finished (test disc test_tv4 = everything so far):
- Voice subtitles (tools/voicesubs.py, script/voices.json) now show. The bug: the subtitle's address was read
  in a branch delay slot and used by the very next instruction (MIPS load delay: the old value 0 was seen, on a
  real PlayStation too). Fixed with a nop. Name calls kept, as the user decided for the movie name shouts.
- Checked: PCSX-Redux, team select (Volter's call, captures/vt6/a250.png); DuckStation, the two-part Volter
  speech (id 70) forced on the title screen, both lines switching on time (captures/dsv1/sheet.png,
  tools/ds_voicetest.py).
- Training mode's character list was Japanese (a small kana name strip, piece 216): now English
  (tools/trainfont.py). Checked in PCSX-Redux (captures/tr3/tr2.png).
- Every subtitled movie checked in the game (test-only disc option --movie N): MA03 and MA04 subtitles, the
  series-logo captions of the five openings and the four AI_* logo clips (captures/mvt*/sheet.png). The AI_*
  captions now end before the picture fades out (they sat on black for a moment) - rechecked for AI_POY in
  PCSX-Redux (captures/mvp).
- Review save states made from a clean boot (old states keep the old disc's pictures and program:
  dlg/dlg.sstate still shows Japanese dialogue!): captures/review_tv6/01_title .. 08_first_fight (test_tv6) (title, main
  menu, team select, Volter story movie MA02, Volter opening, first dialogue, VS screen, first fight). Checked
  the whole path: all English, MA02 subtitles on time, no voice subtitle doubling the dialogue pages.
- CRASH FOUND AND FIXED (2026-12-12): after ~6 minutes of the attract demo the game crashed (both tv4 and tv5).
  Cause: our voice-subtitle code sat at RAM $801A0000, inside the game's slot for the 2nd fighter's sprites;
  a big fighter (the demo's Berg Katse) overwrote it. Would have crashed a real PlayStation in many fights.
  Fix: moved to $801E0700-$801EE400, above the largest fighter's data and below the game's next buffer
  (NOTES.md). Checked on test_tv6 in PCSX-Redux: same demo runs past the crash point (frame 24600, captures/mem6);
  "Dimension Diving!" subtitle still shows (captures/vt7); DuckStation finds the subtitle list at the new address.
  Lesson: "unused RAM" must be checked against every scene, incl. the biggest fighters; emulator runs now use
  fast mode (-dynarec) and a time limit, because a crashed emulator hangs instead of quitting.
- Newest full test disc: test_tv6 (= tv4 + caption timing + crash fix). captures/review_tv5 is outdated (old code). test_mvp = test-only (every movie = AI_POY).
- Staff roll checked in the game (test-only option --credits: STORY starts with it): English, in order, no
  overlap (captures/cr1; labelled-strip test captures/cr2).
- Win screen checked once (WINNER DOBRAI + English quote, captures/win5). Main menu, CONFIG, FREE BATTLE /
  TEAM BATTLE character select, Gallery menu, ranking, continue / game over: all English.
- Script spreadsheet written: script/TatsunokoFight_script.xlsx (tools/export_script.py: pages, voices, movies,
  logos/names, credits, memory card). Glossary filled in (docs/GLOSSARY.md).
Learned: NOTES.md "Found 2026-12-11" (voice ids, scene list, test-only options, menu cards, training font).
Didn't work:
- Removing the gallery heroine name captions automatically (tools/galcap.py, not used): the outlines are soft
  and cross the artwork's own lines; results would be smeared.
- Winning a fight in tests (for save states further into each story): the health values found are only the
  health-bar copies; changing them does nothing; button-mashing loses.
Not yet / open:
- Where most voices.json lines play (not in story fights, free battle, team select except the calls, win or
  continue screens so far); ids 232-235 unclear audio, not subtitled.
- Save states / jumps into each story for the user's review (needs a way to win fights, see above).
User decided (2026-12-12): artwork lettering stays Japanese; "Volter (Battering)" stays; old test discs
deleted (only test_tv6 kept). Still open from before: names in DECISIONS.md, staff-name readings. Old test runs from 2026-12-11/12 deleted (user OK).
Next: review round 1 with the states in
captures/review_tv6 (cutscenes first: MA02 + Volter opening, then dialogue/VS/fight); a way to win fights in
tests to reach later scenes.

## 2026-12-12 - Version 1.0 released (user: "call it v1.0 and publish")
- Release disc = test_tv6 byte for byte (Track 1 sha1 8967e317...; Track 2 unchanged). Original Track 1 matches
  the Redump DAT (libretro-database; redump.org itself was unreachable).
- tools/release.py (from Cosmowarrior Zero) + tools/vcdiff.py: patch 1.5 MB, checked by applying it (own
  reader) and with the real Delta Patcher (patched copy identical; its window did not close by itself).
- Git started (user shadwolf-labs), pushed to github.com/shadwolf-labs/tatsunokofight-psx1-en (public, was
  empty); release v1.0 with the patch (downloaded back: identical). README with title screenshots (screenshots/).
- Kept out of git: disc files, work/, captures/, test discs, save states, script/ja/ and the script xlsx.
Next (only if the user wants): fixes from player reports -> v1.1 with tools/release.py.

## 2026-12-12 - Clean-up after 1.0 (user asked)
Deleted: captures/, test_tv6, the patched-disc check copy, work/raw (movie copies), work/audio (speech-to-text
runs), picture renders and memory dumps. Kept: original disc, work/disc + work/fgt + work/layout (the build needs
them; work/layout regenerated with tools/layouts.py - README now lists that step), work/release (the 1.0 patch),
work/xaids.txt + voice_todo.txt. Checked: a fresh build is byte-identical to 1.0 (Track 1 sha1 8967e317...).
tools/export_script.py needs work/audio/merged.tsv (deleted): the exported xlsx is up to date.

## 2026-12-12 - Playable 1.0 disc rebuilt (user asked)
- "Tatsunoko Fight (English v1.0)/" = original Track 1 + the released 1.0 patch (applied with tools/vcdiff.py),
  plus the unchanged Track 2 and .cue. Checked: Track 1 SHA-1 8967e317... / MD5 476d5ccd... = the 1.0 release
  values in README; Track 2 SHA-1 bd1fde88... unchanged. Not in git (.bin/.cue are ignored).
