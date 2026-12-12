# Tatsunoko Fight (PS1, Japan, SLPS-02939) - technical notes

## The dump (read-only, never modified)
- `Tatsunoko Fight (Japan) (Track 1).bin` 508,678,800 bytes, md5 69577b0318ab9b61c6a1954b1300b095 (data, MODE2/2352)
- `Tatsunoko Fight (Japan) (Track 2).bin` 32,104,800 bytes, md5 65aea234c174ee35fb574d981fe3fc4f (CD audio)
- To do: confirm against Redump before release.

## Disc files (tools/disc.py list, 2026-12-09)
- `SLPS_029.39` (852 KB) - the program. SYSTEM.CNF: stack $80200000.
- `FGT0.BIN` (39.9 MB) + `FGT0.IDX` (3 KB) - the data archive. IDX = 384 x (start sector, byte size), sectors of
  2048 bytes, offsets from the start of FGT0.BIN. Split with `tools/fgt.py split` -> work/fgt/NNN.bin + index.tsv.
- `PK0.XA` (28 MB), `PK1.XA` (34 MB) - streamed audio (XA), probably character voices: to survey.
- `TK/0/TK00-07.XA`, `TK/1/TK08-13.XA` - streamed audio, growing sizes (0.3-7 MB): to survey (talk? music?).
- `STR/MOV0`: CAS_OP/ED, GAT_OP/ED, POY_OP/ED, TATU_OP; `STR/MOV1`: MA01-04, TEK_OP/ED, VOL_OP/ED;
  `STR/MOV2`: AI_CAS/GAT/POY/TEK/VOL. 20 movies with sound. Guess: per-character opening/ending movies
  (CAS = Casshan, GAT = Gatchaman, POY = Polimar, TEK = Tekkaman, VOL = ?), TATU_OP = game opening; MA*, AI_*
  unknown. To check on screen.
- Disc directory has no XA flags (as VF-X): work from raw sectors for .XA/.STR.

## Text = pictures (no Shift-JIS text, 2026-12-09)
- No Shift-JIS strings in the program or any archive piece (tools/sjisscan.py; the only hits are picture/sound
  bytes). The program holds kana/kanji range tables ($7663D, $7675D): a font may exist somewhere (name entry?).
- No standard TIM pictures anywhere (tools/timscan.py: 0). Pictures are raw: e.g. piece 381 = offset table
  [8, $15908], 320x276 8-bit pixels, then a 256-colour palette (last 512 bytes) = the "CONGRATULATIONS" ending
  picture (captures/p381_320.png).
- Archive piece types (first word): 37 `pBAV` sound banks (VAB), 3 `pQES` music (SEQ), ~180 offset-table packs
  (first word 8/12/20 = header size), the rest raw.

## Disc rebuild (2026-12-09)
- tools/build_disc.py --all: rebuilt disc = original md5 (both tracks). Same-size edits inside FGT0.BIN are safe;
  growing a piece needs FGT0.IDX (and any fixed sectors in the program) updated - not checked yet.

## Game flow (PCSX-Redux --bios us, captures/boot, nav*, st*)
- Boot: memory-card check (Japanese messages from the word atlas, piece 285), TAKARA / Tatsunoko logos, opening
  movie (TATU_OP, song), title (タツノコファイト logo, ©タツノコプロ line). START -> MAIN MENU (English labels):
  STORY / VS / FREE BATTLE / TEAM BATTLE / TRAINING / GALLERY / CONFIG / ?. CIRCLE confirms, START skips movies.
- Story: prologue movie MA01 (narrated) -> team select (5 series: Gatchaman, Casshan, Polimar, Tekkaman, Volter
  (電光石火ヴォルター, new series made for this game); each shows its Japanese series logo) -> that series' anime
  opening (song, Japanese title burned into the video) -> story scene (portrait + dialogue box, voiced, text =
  pictures) -> VS screen (katakana name logos) -> fight (HUD English; "<name> WIN" with katakana name) -> ...
- States: captures/nav1/title.sstate, nav3/menu.sstate, csel/csel.sstate (team select), st2/b7.sstate (Volter
  opening), dlg/dlg.sstate (first dialogue), st3/c3.sstate (first fight).

## Archive pieces (FGT0, tools/fgt.py split)
- 8-87: 16 fighters x 5 (two VABs, two code/data blocks "id 0x22.." loaded at $800D.../$800E..., sprite pack).
- 89-206: stage backgrounds (8 x 32 KB + palettes + header, per stage). 207-212 music (SEQ/VAB).
- 213-287: menus and screens (picture packs). 288-338: 51 gallery pictures 640x480 8-bit (+1024 B palette).
- 339-378: story dialogue scenes. 380-382: staff roll / congratulations. 383: ?
- Picture pack = header [8, palette offset] (or [12, pal, extra]); picture data then palettes (16-bit colours).
  No sizes inside: LAYOUT TABLES (pieces 220, 222-226, 228, 379; loaded e.g. 220 at $800C7DF0) hold one 32-byte
  entry per picture: x y w h (VRAM, 16-bit units) clut_x clut_y ncolours(16/256) 1 pixw ph h data_off pal_off
  (offsets from the start of the picture data / palette block). The game uploads them in order (LoadImage
  $80078E8C). tools/story.py (dialogue), tools/layouts.py (every picture -> work/layout, sheets).

## Text inventory (pictures; nothing is encoded text)
- Dialogue text pages: 192x48 px 4-bit (48x48 units), 3 lines of 16 px, grey palette (story.GREY), entries
  with w=h=48 and 16 colours. Pieces 339-359 (table 220). Pieces 360-378: table not found yet.
- Win screens 253-268 (table 228 groups 41-56): portrait, name logo, 4 text pages (win quotes).
- VS name logos 236-251 (table 226), char-select name sheet 215 (_10/_11, table 224), series logos 217
  (_42-_46), gallery 229 (movie/gallery titles, name list, logo thumbnails), config help 230 (table 222),
  staff credits 380 (table 379), memory-card word atlas 285 (256x256 4-bit, at VRAM 960,256), gallery
  heroine captions (297 Jun, 306 Luna, 315 Teru, 324 Hiromi, 334 Neon).
- Voices: TK/0-1 TK00-13.XA (235 clips, 16 channels per file, grouped by length) = story dialogue, narration
  (stage intros, endings), character intro speeches. PK0/PK1.XA = music. Movies: MA01-04 narrated story,
  *_OP/*_ED anime songs (+ burned-in titles), AI_* short name calls, TATU_OP game opening.

## Text pictures found 2026-12-10
- Grey text pages: dialogue 339-359 (192x48, 3 lines), win quotes 253-268 (192x48, 4 per fighter), config help
  230 (192x32, 2 lines), stage narration 360-378 (288x64, 4 lines; layout = end of table 220 from $3450:
  4x 152x80, 2x8, 320x240 background, then pages at picture offset 101152 + 9216*k). Palette: any grey ramp
  (story.is_text_pal). tools/pagesheet.py renders them all; build.py writes script/en/pages.tsv.
- Name logos: VS 236-251 picture _01 (groups 38/39 share data); character select sheets 215_10 (2x8 cells of
  112x32) and 215_11 (2x8 cells of 96x24, opaque black). tools/logo.py redraws text in the original's style
  (outline colours + per-row fill gradient, original palette); script/en/logos.tsv.
- Fight KO/win name plate: NOT in the archive. Compressed sprite bank in the program: bank $8002A7D4, code
  table (128 bytes) at $8002A754, frame list $8002A4EC (frames 0-15 = names in roster order, 16 = HERE COMES).
  Format and encoder: tools/spr.py (decoder $8001503C). Colours read from a screenshot (spr.NAME_RGB).
  Names are repacked into the same space (16740 of 21816 bytes) and the frame list updated.
- Character select order / roster: Ken, Jun, Berg Katse, Casshan, Luna, Braiking Boss, Polimar, Teru, Astral
  Chameleon, Tekkaman, Andro Umeda, Dobrai, Volter, Neon, Karochi, Rose Leisen.
- Team select order: Volter, Polimar, Tekkaman, Gatchaman, Casshan (RIGHT steps from captures/csel/csel.sstate).
- Save states hold the program in RAM: to test program changes from a state, YM_MEMLOAD=FILE@ADDR (steps.lua).

## Movies, memory card, free memory (2026-12-10)
- Movie player = overlay piece 221 at $800C7DF0 (Sony sample STR player). Movie table $800C93BC (16 bytes:
  path, 1, frames, last frame), index halfword $800DA5B4: 0 TATU_OP, 1/3 GAT_ED, 2 GAT_OP, 4 CAS_OP, 5 CAS_ED,
  6 POY_OP, 7 POY_ED, 8 TEK_OP, 9 TEK_ED, 10 VOL_OP, 11 VOL_ED, 12-15 MA01-04, 16-20 AI_GAT/CAS/POY/TEK/VOL.
  All 320x240 24-bit, 15 fps. strNext $800C8D10 (frame number `lw v0,8(a1)` at $800C8D70); MDEC strip callback
  $800C8F6C (`jal LoadImage $80077970` at $800C9074; struct $800C9554, +$34 = last strip done, +$1C frame
  width). ffmpeg reads the .STR files directly (psxstr). tools/moviesubs.py.
- Memory-card messages: fragment table $800851D4, lists $80085254, 37 descriptors $800853D8 {x,y,flag,count,
  list}; atlas piece 285 (palette 0 grey). tools/memcard.py.
- Free: program $80043CA0-$800464A0 (zero on disc and in all snapshots; the block table $8008199C slot 8 points
  at its start, so we leave $200 bytes zero) = movie subtitle code. RAM $801A0000-$801FF000 unused in all
  snapshots (fights, menus, movies) = subtitle box pictures at $801C0000/$801C9000.

## Found 2026-12-11
- Voice subtitles: PlayXA $80015DE4 (a0 = id; id*12 + $8007FCAC = table entry). XA ids 0-29 = music (PK0/PK1),
  30-43 announcer (continue countdown ...), 213-231 stage narration (= pages 360-378), 232-235 unknown (TK11/TK12,
  8-11 s, Whisper cannot read them). Callers: program $80013794 (sound queue code $FE00|id: fights, only music
  ids seen), overlays 220 (story: script byte 5; narration $D5+stage), 223 (team select call), 228 (continue screen).
  MIPS load delay: a value loaded in a branch delay slot is NOT yet visible to the first instruction at the target
  (Redux emulates it; real hardware too) - the bug of the first voice-subtitle build.
- Scene list $80084CFC.. (one word per step, function that loads an overlay into $800C7DF0): story starts at
  $80084CFC (movie MA01), staff roll starters $80062470 (after MA04, $80084DC0) / $800624B0 (piece 379 overlay).
  Movie request: overlay 221 $800C86B0, requested movie = halfword 0xB8(s4), copied to $800DA5B4.
- Test-only build options (tools/build.py): --movie N (every movie is movie N, the boot opening too),
  --credits (STORY starts with the staff roll), --jacredits (keep the Japanese roll). TF_CRDIAG=1: label lines.
- Staff roll: the 16 strips (379_74_380_10.._25) scroll one after another in order, each strip uploaded to VRAM
  (832,0) in turn; no overlap.
- Training mode character list: piece 216 = 8x8 arrow (bytes 8-39) + 56x128 4-bit name strip (bytes 40-3623,
  16 names in roster order, 8 px rows), VRAM (960,256), CLUT (368,372): 1-5 greys, 6-8 dark yellow, 9-12 yellow.
  tools/trainfont.py.
- Main menu cards: piece 233 (header [8, $34148]): 4504 bytes of something, then 9 cards of 152x152 8-bit from
  byte $11A0 (order: STORY, VS, FREE BATTLE, TEAM BATTLE, TRAINING, GALLERY, CONFIG, ?, FINAL STORY), palettes
  at $34148 (card k uses palette ... GALLERY card = card 5 with palette 6). Only the GALLERY card has Japanese
  (big faint katakana タツノコファイト / ギャラリー in the background art).
- Gallery heroine pictures 297/306/315/324/334: name written over the art as outlined letters (anti-aliased
  1-2 px outline, black or white, letter inside lightened). tools/galcap.py = an unfinished attempt (not used).
- Fight health: health-BAR values $80097860 (1P) / $8009787C (2P), 32-bit, 160<<16 = full; sources
  $800B6C1C / $800B6C20 (bar code $80019560-$80019760). Writing all of them changes nothing. $8008FCC8 is
  NOT health (1P screen position). Real health still unknown.
- Other pieces: 214 = team select pictures (overlay 223), 219 = data table (program, copied to scratchpad),
  234 = title/movie overlay data (221), 383 = fight HUD graphics (scene $80062B78). None shows Japanese.
- RAM map in fights: each fighter's sprite pack (piece 8+5k+2) sits in a fixed 512 KB slot: 1P $800EE5C0,
  2P $8016E5C0 (largest pack 467152 bytes -> 2P data can reach $801E0690). Piece 231 uses $801EE5C0 up; stack at
  the top. Free in every scene dumped: $801E0700-$801EE400 = voice-subtitle code + 2 text buffers (voicesubs.py).
  Do NOT use $800C8000-$801E0690 for anything that must survive a fight.
- A crashed PCSX-Redux hangs (does not quit): run tests with `timeout` and YM_REDUX_ARGS=-dynarec (fast; use
  -interpreter -debugger only for breakpoints, slow).
