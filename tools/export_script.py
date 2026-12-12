"""Write script/TatsunokoFight_script.xlsx (not in git: holds the game's Japanese text).
  python -X utf8 tools/export_script.py          (needs openpyxl)

Sheets (each: where it is used, Japanese, English):
- Pages: the grey text pictures (story dialogue, stage narration, win quotes, CONFIG help): script/ja + en/pages.tsv.
- Voices: every voice clip (XA ids 30-248): Japanese (Whisper, work/xaids.txt), English subtitle (script/voices.json)
  or where its English is shown instead (dialogue page, narration page).
- Movies: script/movies.json with the Japanese heard (Whisper consensus, work/audio/merged.tsv).
- Logos and names: script/en/logos.tsv and the training name list (tools/trainfont.py).
- Credits: script/en/credits.txt.  - Memory card: tools/memcard.py messages.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

OUT = os.path.join(paths.ROOT, "script", "TatsunokoFight_script.xlsx")
ROSTER = ["Ken the Eagle", "Jun the Swan", "Berg Katse", "Casshan", "Luna", "Braiking Boss", "Polimar", "Teru",
          "Astral Chameleon", "Tekkaman", "Andro Umeda", "Dobrai", "Volter", "Neon", "Karochi", "Rose Leisen"]
MOVIES = {0: "TATU_OP game opening (song)", 1: "GAT_ED", 2: "GAT_OP Gatchaman opening (song)", 3: "GAT_ED",
          4: "CAS_OP Casshan opening (song)", 5: "CAS_ED", 6: "POY_OP Polimar opening (song)", 7: "POY_ED",
          8: "TEK_OP Tekkaman opening (song)", 9: "TEK_ED", 10: "VOL_OP Volter opening (song)", 11: "VOL_ED",
          12: "MA01 story prologue", 13: "MA02 Volter's story start", 14: "MA03 before the final battle",
          15: "MA04 ending", 16: "AI_GAT logo clip", 17: "AI_CAS logo clip", 18: "AI_POY logo clip",
          19: "AI_TEK logo clip", 20: "AI_VOL logo clip"}
MOVNAME = {0: "TATU_OP", 2: "GAT_OP", 4: "CAS_OP", 6: "POY_OP", 8: "TEK_OP", 10: "VOL_OP", 12: "MA01", 13: "MA02",
           14: "MA03", 15: "MA04", 16: "AI_GAT", 17: "AI_CAS", 18: "AI_POY", 19: "AI_TEK", 20: "AI_VOL"}


def tsv(path):
    out = []
    if not os.path.exists(path):
        return out
    for ln in open(path, encoding="utf8"):
        if ln.startswith("#") or not ln.strip():
            continue
        out.append(ln.rstrip("\n").split("\t"))
    return out


def page_where(piece):
    if piece == 230:
        return "CONFIG help line"
    if 253 <= piece <= 268:
        return "Win quote: %s" % ROSTER[piece - 253]
    if 339 <= piece <= 359:
        return "Story dialogue scene (piece %d)" % piece
    if 360 <= piece <= 378:
        return "Stage narration (piece %d)" % piece
    return "piece %d" % piece


def sheet(wb, title, head, widths):
    ws = wb.create_sheet(title)
    ws.append(head)
    for c, w in zip("ABCDEFGH", widths):
        ws.column_dimensions[c].width = w
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="DDDDDD")
    ws.freeze_panes = "A2"
    return ws


def wrap(ws):
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")


def main():
    wb = Workbook()
    wb.remove(wb.active)
    R = paths.ROOT

    ws = sheet(wb, "Pages", ["Piece", "Page", "Where", "Japanese", "English"], [7, 6, 30, 50, 50])
    ja = {(r[0], r[1]): r[2] for r in tsv(os.path.join(R, "script", "ja", "pages.tsv"))}
    for r in tsv(os.path.join(R, "script", "en", "pages.tsv")):
        ws.append([int(r[0]), int(r[1]), page_where(int(r[0])), ja.get((r[0], r[1]), "").replace("|", "\n"),
                   r[2].replace("|", "\n")])
    wrap(ws)

    ws = sheet(wb, "Voices", ["Id", "Clip", "Seconds", "Japanese (speech recognition)", "English subtitle", "Note"],
               [6, 14, 8, 55, 55, 30])
    subs = json.load(open(os.path.join(R, "script", "voices.json"), encoding="utf8"))
    for ln in open(os.path.join(R, "work", "xaids.txt"), encoding="utf8"):
        f = ln.rstrip("\n").split(" ", 3)
        if len(f) < 3 or not f[0].isdigit():
            continue
        i = int(f[0])
        jp = f[3] if len(f) > 3 else ""
        v = subs.get(str(i))
        if isinstance(v, list):
            en = "\n".join("[%.1f-%.1f] %s" % (a, b, t) for a, b, t in v)
        else:
            en = v or ""
        note = ""
        if not en:
            if 213 <= i <= 231:
                note = "stage narration: English on the narration page"
            elif i in (232, 233, 234, 235):
                note = "unclear audio, not placed yet"
            elif jp:
                note = "story line: English on the dialogue page (or a scream/laugh)"
        ws.append([i, f[1], f[2].rstrip("s"), jp, en.replace("\\n", "\n"), note])
    wrap(ws)

    ws = sheet(wb, "Movies", ["Movie", "Start", "End", "Japanese heard", "English on screen"], [30, 7, 7, 50, 50])
    mv = json.load(open(os.path.join(R, "script", "movies.json"), encoding="utf8"))
    heard = {}
    for r in tsv(os.path.join(R, "work", "audio", "merged.tsv")):
        if r[0] != "NAME" and len(r) > 4:
            heard.setdefault(r[0], []).append((float(r[1]), float(r[2]), r[4]))
    for k in sorted((int(k) for k in mv if not k.startswith("_"))):
        name = MOVNAME.get(k, "")
        for a, b, t in mv[str(k)]:
            jp = " ".join(x for s, e, x in heard.get(name, []) if s < b and e > a)
            ws.append([MOVIES.get(k, str(k)), a, b, jp, t])
    wrap(ws)

    ws = sheet(wb, "Logos and names", ["Picture", "English", "Note"], [22, 40, 40])
    for r in tsv(os.path.join(R, "script", "en", "logos.tsv")):
        ws.append([r[0], r[1].replace("|", "\n"), r[2] if len(r) > 2 else ""])
    import trainfont
    for i, n in enumerate(trainfont.NAMES):
        ws.append(["216 row %d" % i, n, "Training mode name list"])
    wrap(ws)

    ws = sheet(wb, "Credits", ["Line"], [70])
    for ln in open(os.path.join(R, "script", "en", "credits.txt"), encoding="utf8"):
        if not ln.startswith("#"):
            ws.append([ln.rstrip("\n")])

    ws = sheet(wb, "Memory card", ["Message", "English"], [10, 70])
    import memcard
    for k in sorted(memcard.MESSAGES):
        ws.append([k, " ".join(memcard.MESSAGES[k]) if isinstance(memcard.MESSAGES[k], (list, tuple))
                   else str(memcard.MESSAGES[k])])
    wrap(ws)
    wb.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
