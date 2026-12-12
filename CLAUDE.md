# Tatsunoko Fight PSX translation - project guide

English fan translation of the Japanese PlayStation game *Tatsunoko Fight* (タツノコファイト, SLPS-02939, Takara /
Tatsunoko Production, 2000). Translation only, not a port: it stays a PlayStation game, released as an xdelta
patch. Done the same way as the finished projects `..\Macross VFX1\` and `..\Macross Plus PSX\` (closest models:
picture text, voice subtitles, movie subtitles), `..\Gatchaman\PS1\` (same studio, Science Ninja Team names)
and `..\Yamato PSX\` (the original method). Do NOT modify those projects; copy what we need.

## The user
- Not a programmer. Plain English, no jargon unless explained. Short reports; say clearly what you need from them.
- Decisions: give the options, what each means for the game, and a recommendation with reasons.
- Never claim something works without proof: check in the emulator (screenshots, recordings, memory checks),
  say how it was checked, and what is confirmed vs assumed. Check new drawing hooks in DuckStation too, not only
  PCSX-Redux (Macross Plus 1.0 lesson).
- Ask before deleting or discarding anything, except: once a new test disc is confirmed good, delete the older
  test discs (test_*/) it replaces.

## Ground rules
- Never modify the original .bin/.cue (in this folder). Every test disc is a new copy.
- Only translation-related changes to the game.
- Must work on a real PlayStation and at different CD speeds: no emulator-only tricks; respect timing and memory
  limits.
- Names: official English spellings from *Tatsunoko vs. Capcom*, and the Science Ninja Team names of Gatchaman
  PS1 (user, 2026-12-09). Every name and term in docs/GLOSSARY.md; ask about unclear ones.
- "Translation by shadwolf-labs" on the title screen.
- Subtitle all voiced speech (movies and in-game voice), not song lyrics, no title card for songs, not fight
  shouts or called-out move names (user, 2026-12-09). If our text
  overlaps the game's own text, put a black box behind ours rather than moving it. Staff credits: English on a
  black box, as in Yamato.
- Whole script in script/TatsunokoFight_script.xlsx (Japanese, English, where it's used) - not in git (holds
  game text).
- Git: NOT used until the translation is finished (user, 2026-12-09); then init, commit and push as user
  shadwolf-labs, email 344594856+shadwolf-labs@users.noreply.github.com. Disc files and anything extracted from them (work/,
  captures/, test discs, states) stay out of git.
- Release: xdelta patch against the Redump .bin, public repo github.com/shadwolf-labs/tatsunokofight-psx1-en, README
  with title-screen screenshots, v1.0 - only when the user says the game is done.
- Reviews: at most two scenes at a time; a whole group's pending changes reviewed together; jumps or save states
  (test builds only) for each scene; cutscenes first, then gameplay; log feedback in REVIEW_LOG.md.

## Every task
- At the end of every task, update docs/progress.md (finished, learned, didn't work, next step) without being asked.
- Working unattended: don't stop to ask. Take the option most consistent with docs/PLAN.md and the user's
  decisions, log it in docs/DECISIONS.md with how to reverse it, note anything only the user can decide in
  docs/progress.md, and move on.

## Folder layout
- `NOTES.md` - technical findings (formats, addresses, how things work). Read first.
- `docs/PLAN.md` phases and decisions; `docs/GLOSSARY.md`; `docs/progress.md`; `docs/DECISIONS.md`; `REVIEW_LOG.md`.
- `tools/` - our tools (Python 3), copied from Macross VFX1 and adapted. `tools/paths.py`: emulators etc. (shared
  from ..\Space Griffon\tools\ext) and the disc. `tools/disc.py` extract, `tools/fgt.py` the FGT0 archive,
  `tools/build_disc.py` test discs. Copied tools may still hold VF-X addresses: check.
- Not in git: `work/disc` (all disc files), `work/fgt` (archive pieces), `work/audio`, `captures/`, test discs.
- Run Python as `python -X utf8 -I tools/X.py`; tools that use Pillow run without -I. Redux needs `--bios us`.
