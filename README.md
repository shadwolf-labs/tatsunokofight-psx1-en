# Tatsunoko Fight (PlayStation) — English Translation

An English fan translation of *Tatsunoko Fight* (タツノコファイト, Takara / Tatsunoko Production, 2000, SLPS-02939)
for the Sony PlayStation, by **shadwolf-labs**.

**Platform:** PlayStation (PS1 / PSX).

**Current version: 1.0** (12 December 2026). Download it from [Releases](../../releases/latest).

## Screenshots

![The original title screen](screenshots/title_jp.png)
![The translated title screen](screenshots/title_en.png)

![Story mode dialogue](screenshots/dialogue.png)
![A story movie, subtitled](screenshots/movie.png)

![Character select: the hero's call, subtitled](screenshots/team_select.png)

## Translated

- The title screen logo, menus, mode and option screens, configuration help and memory card messages
- Story mode: every dialogue page, the stage narration, win quotes, and the VS screen and win-screen name logos
- English subtitles for the narrated story movies, the series-name calls in the anime openings and logo clips,
  and the spoken lines outside fights (the original game shows no text for them); songs and fight shouts are
  not subtitled
- Training mode's character list, the gallery titles and name lists
- The ending staff roll
- A credit line on the title screen

Names use their official English spellings from *Tatsunoko vs. Capcom* where they exist, and the Science Ninja
Team names of the Gatchaman PlayStation game; the rest are our own romanization.

## Patching

The patch is for Track 1 of the Redump dump of *Tatsunoko Fight (Japan)*. Apply
`Tatsunoko.Fight.Japan.Track.1.English.v1.0.xdelta` to `Tatsunoko Fight (Japan) (Track 1).bin` with
[Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or xdelta3. Track 2 (audio) and the `.cue` stay
as they are; keep the patched file's name as it was (or edit the `.cue` to match). The patch refuses a file that
is not the right dump. Tested with Delta Patcher.

Checksums before patching (Redump):

| File | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| Tatsunoko Fight (Japan) (Track 1).bin | 508,678,800 | 935CAF67 | 69577b0318ab9b61c6a1954b1300b095 | 5a1ddffe9838d932e13fbb447db223c62a494d55 |
| Tatsunoko Fight (Japan) (Track 2).bin | 32,104,800 | 9B94EA54 | 65aea234c174ee35fb574d981fe3fc4f | bd1fde88c2b79e3cf8821c969373460d51f3155a |

After patching (English 1.0; Track 2 unchanged):

| File | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| Tatsunoko Fight (Japan) (Track 1).bin | 508,678,800 | 65B1CDC3 | 476d5ccdbcdd44a1c674fcd408463d99 | 8967e317258f78b76752a7e555e0b0609d01e08f |

The patched game is meant to run on a real PlayStation; it was tested in PCSX-Redux and DuckStation.

## Known limitations

- Names and words drawn into the artwork (the heroines' names on the gallery pictures, the background of the
  GALLERY menu card) and the Japanese titles burned into the anime opening videos are left as they are; the
  English names are shown elsewhere on the same screens.
- The voices were transcribed with speech recognition and checked by hand; a few clips were too unclear to
  subtitle. Fight shouts and called-out move names have no subtitles.
- Some staff-roll name readings are our best guesses.

Reports are welcome in [Issues](../../issues).

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the game (Python 3, Pillow, numpy).
No game data is included in this repository. Put the Redump `.bin`/`.cue` in the project folder, extract the disc
with `python -I tools/disc.py extract "Tatsunoko Fight (Japan) (Track 1).bin" work/disc` and its archive with
`python -X utf8 -I tools/fgt.py split`, index its pictures with `python -X utf8 tools/layouts.py`, then
`python -X utf8 tools/build.py NAME` writes `test_NAME/`, and
`python -X utf8 tools/release.py VERSION` makes the patch. The English script is in [`script/`](script/)
(English only: the Japanese is the game's own text). [`NOTES.md`](NOTES.md) describes the game's formats and the
techniques used.

## Credits

Translation and hacking: shadwolf-labs.
Fonts: Cabin Condensed (SIL Open Font License, `tools/fonts/LICENSE_CABIN_OFL.txt`), Roboto (Apache License 2.0,
`tools/fonts/LICENSE_ROBOTO.txt`) and DejaVu (`tools/fonts/LICENSE_DEJAVU`).
*Tatsunoko Fight* © Tatsunoko Production / © Takara Co., Ltd. 2000. This is an unofficial fan project, not
affiliated with the rights holders. Please own the original game.

## Version history

- **1.0** (2026-12-12): first release.
