# Decisions taken without the user

Decisions made while working unattended, each with how to reverse it. Decisions the user made are in docs/PLAN.md.

| Date | Decision | Why | How to reverse |
|---|---|---|---|
| 2026-12-09 | Emulators, BIOS, ffmpeg, Whisper used from ../Space Griffon/tools/ext and ../SubtitleEdit, not copied | as in Macross VF-X / Yamato | tools/paths.py |

## 2026-12-10 - Names not covered by an official English source (proposed, user to confirm)
Jaraizer Empire (ジャレイザー帝国), Colonel Karochi (カローチ大佐), Operation Dark Inferno (ダークインフェルノ作戦),
Dokusaiber (ドクサイバー), Rose Leisen (ロースライセン), Neon (ネオン), Volter (ヴォルター), Asham (アッシャム国),
Chief Kuruma (車探偵長), Blue Earth (ブルーアース号), Hurricane Fist style (破裏拳流), Tech Set (テックセット),
Waldaster (ワルダスター), Dobrai (ドブライ), Andro Umeda (アンドロー梅田), Joji (城二), Braiking Boss, Friender,
Luna Kozuki, Teru, Astral Chameleon, Andro Army (アンドロ軍団). Reverse: edit script/en/*.tsv and rebuild.
Dialogue style: "..." for ……; the ♡ of Teru's quote dropped (no such letter in the font).

## 2026-12-10 - Staff roll (piece 380)
English in the same white-on-black style (script/en/credits.txt, tools/credits.py), each strip starting at the
same section as the Japanese. Japanese names in Western order (given name first). Readings I could not confirm
(user to check, or leave): Hiroshi Kitazawa (北沢洋), Takushi Matsumoto (松本匠史), Satoshi Uetake (上武理志),
Takaya Ibira (イビラタカヤ), Brain (ブレーン), Ad Cosmo (アドコスモ), Chiharu Nakamura (中村智陽), Hirotomi
Karasawa (唐沢大富), Raitaro Furuki (古鬼雷太郎), Gotaro Osa (大佐剛太郎), Tomoharu Nakao (中尾友治).
"Typhoon Horamar" for タイフーンホラマー. Reverse: edit credits.txt / remove the credits.apply line in build.py.

## 2026-12-10 - Logos
Japanese logo text redrawn in English in the original colours (tools/logo.py): names in capitals, series
logos with an English subtitle (SCIENCE NINJA TEAM / NEO-HUMAN / HURRICANE / SPACE KNIGHT); Volter's logo keeps
its graphic, only the katakana is replaced. Gallery thumbnails (title cards): title painted over and redrawn.
Reverse: delete rows from script/en/logos.tsv.

## 2026-12-10 - Title screen, memory-card messages, movies
- Title screen (tools/title.py): katakana logo painted out and redrawn as "TATSUNOKO FIGHT" in red/white; the
  bottom line is "© TATSUNOKO PRO / © TAKARA CO., LTD. 2000"; "Translation by shadwolf-labs" in the top black
  bar. A little red on the shield at top right was lost by the paint-out. Reverse: remove title.apply in build.py.
- Memory-card messages (tools/memcard.py): all 36 messages in plain English ("Checking...", "No save data found.").
- Story movies MA01-MA04 subtitled in English on a black box (script/movies.json, tools/moviesubs.py). Not
  subtitled: songs, the AI_* name shouts, the move call "Dimension Diving!" in MA02.
- Japanese series logos burned into the song movies and the AI_* logo clips, and the TATU_OP katakana logo: an
  English caption box under them while they show ("Science Ninja Team Gatchaman", "Neo-Human Casshan",
  "Hurricane Polimar", "Tekkaman: The Space Knight", "Lightning-Fast Volter", "TATSUNOKO FIGHT"). The pictures
  themselves stay (can't be redrawn in a video). Reverse: delete those entries from script/movies.json.
- Company logos left as they are: the Tatsunoko Production logo (タツノコプロ, a trademark) at boot.
- "Salvation System" for サルバシオンシステム, "Four Kings of Evil" for 悪の四天王, "Demon King Dokusaiber" for
  魔王ドクサイバー, "Lightning-Fast Volter" for 電光石火ヴォルター. Reverse: edit script/movies.json.

## 2026-12-11 - Voice subtitles: name calls kept
Voice clips with name calls / transformation calls outside fights (team select, title calls: "Gatchaman!",
"Bird, Go!", "Dimension Diving!" ...) keep their subtitles, as the AI_* movie name shouts and MA02's "Dimension
Diving!" (user, 2026-12-11, script/movies.json). Shouts inside fights are sound effects, not XA clips, so they
get none (decision 3). Reverse: delete those ids from script/voices.json (list: DECISIONS history, ids 44-50,
72-77, 95-98, 107-110, 125-136, 146-147, 160-170, 209, 244-248).

## 2026-12-12 - Artwork lettering left in Japanese; "Volter (Battering)" kept (user)
- Gallery heroine name captions (pictures 297/306/315/324/334) and the katakana in the GALLERY menu card
  background stay as drawn: names/decoration, English already on screen. To reverse: redraw (tools/galcap.py
  is an unfinished start).
- Staff roll "Volter (Battering)" for ヴォルター（バッテリング） stays.
