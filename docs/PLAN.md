# Plan

Each phase ends with something you can see in the emulator (a test disc plus jumps or save states).
Test discs are always new copies; the original .bin/.cue is never changed.

## Phases
1. **Survey + tooling**: rebuilt disc identical to the original (md5); boot in PCSX-Redux and DuckStation and map
   the game flow (title, modes, character select, story, win screens, endings); picture survey of the FGT0
   archive (raw pictures + palettes) and of video memory while playing; which XA/STR files hold speech.
2. **Script dump**: every Japanese picture cut into lines; voices (PK0/PK1, TK) and movie speech transcribed
   (three Whisper models, as VF-X) and checked; into script/TatsunokoFight_script.xlsx.
3. **Picture text**: menus, character select / name plates, story and win-quote screens, endings, memory card,
   anything else from the survey. Same sizes where possible (tools/pictext.py from VF-X).
4. **Jumps for review** (test discs only): open each character's story / ending directly.
5. **Movie subtitles** (opening/ending movies with speech; songs not subtitled).
6. **In-game voice subtitles** (story/intro/win lines without on-screen text, if any; fight shouts and move
   names are not subtitled: decision 3).
7. **Title credit** "Translation by shadwolf-labs", staff roll (black box).
8. **Whole-game checks**: memory, CD speed, real-hardware rules, play-through of every character.
9. **Release**: disc checked against Redump, xdelta patch, README with title-screen screenshots, public repo,
   v1.0 - when you say the game is done.

## Decisions made by the user (2026-12-09)
1. **Names**: official English spellings from *Tatsunoko vs. Capcom* (Ken the Eagle, Casshan, Tekkaman, Polimar,
   Yatterman-1, Doronjo ...), and the Science Ninja Team names already used in Gatchaman PS1.
2. **Release repository**: https://github.com/shadwolf-labs/tatsunokofight-psx1-en (publish only when told).
3. **Fight shouts / move names called out during fights: not subtitled.** Only real dialogue (story, intro, win
   lines, movies) gets subtitles.
4. **Git: not used until the translation is finished**; then init, commit and push to the repo above.
