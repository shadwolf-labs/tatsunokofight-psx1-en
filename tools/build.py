"""Build a test disc with everything translated so far.

  python -X utf8 tools/build.py NAME        -> test_NAME/TF_NAME.cue (original disc only read)
  ... NAME --credits                        test only: choosing STORY shows the staff roll
  ... NAME --movie N                         test only: every movie (boot opening, STORY ...) is movie N (table: NOTES.md) for checks

Edits are made to copies of the FGT0.BIN pieces (work/fgt, never changed) and FGT0.BIN is put together again
with every piece at its old position and size (FGT0.IDX unchanged), then written into a copy of the disc.

Sources:
  script/en/pages.tsv   PIECE  PAGE  English (lines separated by |)   - 192x48 grey text pages (dialogue, quotes)
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths
import story
import textpage
import fgt


def read_tsv(name):
    p = os.path.join(paths.ROOT, "script", "en", name)
    out = []
    if not os.path.exists(p):
        return out
    for ln in open(p, encoding="utf8"):
        ln = ln.rstrip("\n")
        if not ln.strip() or ln.startswith("#"):
            continue
        out.append(ln.split("\t"))
    return out


def page_slots():
    """(piece, page number) -> (byte offset in the piece, w px, h px, palette) for every grey text picture."""
    slots = {k: (v["off"], v["w"], v["h"], v["pal"]) for k, v in story.all_text_slots().items()}
    import pages_extra
    slots.update(pages_extra.slots())
    return slots


def apply_pages(pieces, log):
    slots = page_slots()
    n = 0
    for row in read_tsv("pages.tsv"):
        piece, pg, text = int(row[0]), int(row[1]), row[2]
        off, w, h, pal = slots[(piece, pg)]
        lines = text.split("|")
        if len(lines) > h // 16:
            raise SystemExit(f"{piece} p{pg}: too many lines")
        for t in lines:
            if textpage.width(t) > w - 2:
                raise SystemExit(f"{piece} p{pg}: line too wide ({textpage.width(t)} px): {t}")
        data = textpage.page(lines, w, h, pal)
        b = pieces[piece]
        b[off:off + len(data)] = data
        n += 1
    log(f"{n} text pages")


def apply_logos(pieces, log):
    """script/en/logos.tsv: layout picture name, English (| = new line), logo.py options"""
    import logo
    idx = logo.index()
    n = 0
    for row in read_tsv("logos.tsv"):
        name, text = row[0], row[1]
        if name.startswith("SPR:"):
            continue
        opts = row[2] if len(row) > 2 else ""
        e = idx[name]
        p = logo.Pic(pieces[e["piece"]], e)
        logo.restyle(p, text, opts)
        p.store()
        n += 1
    log(f"{n} logos")


def apply_program(log, pieces=None):
    """the program file: fight name sprites (logos.tsv rows SPR:frame); memory-card messages (+ atlas piece 285)"""
    import spr
    e = bytearray(spr.exe())
    rows = [(int(r[0][4:]), r[1], r[2] if len(r) > 2 else "") for r in read_tsv("logos.tsv") if r[0].startswith("SPR:")]
    if rows:
        spr.replace_names(e, rows, log)
    if pieces is not None:
        import memcard
        memcard.build(e, pieces[285])
        log("memory-card messages")
        import moviesubs
        log("movie subtitles: %d bytes" % moviesubs.build(e, pieces[221]))
        import voicesubs
        log("voice subtitles: %d bytes, %d lines" % voicesubs.build(e))
    return bytes(e)


def assemble(pieces):
    data = bytearray(open(os.path.join(paths.DISCDIR, "FGT0.BIN"), "rb").read())
    for n, (sec, size) in enumerate(fgt.entries()):
        if n in pieces:
            assert len(pieces[n]) == size, n
            data[sec * 2048: sec * 2048 + size] = pieces[n]
    return bytes(data)


class Pieces(dict):
    """piece number -> bytearray, loaded on first use"""
    def __missing__(self, n):
        self[n] = bytearray(open(os.path.join(story.FGT, "%03d.bin" % n), "rb").read())
        return self[n]


def main():
    name = sys.argv[1]
    import build_disc
    pieces = Pieces()
    apply_pages(pieces, print)
    apply_logos(pieces, print)
    import credits
    if "--jacredits" not in sys.argv:       # --jacredits: TEST ONLY, keep the Japanese staff roll (to compare)
        credits.apply(pieces, print)
    import title
    title.apply(pieces, print)
    import trainfont
    trainfont.apply(pieces, print)
    exe = apply_program(print, pieces)
    if "--movie" in sys.argv:       # TEST ONLY: every movie played is movie N (0-20): the opening at boot too
        n = int(sys.argv[sys.argv.index("--movie") + 1])
        o = 0x800C86C4 - 0x800C7DF0                     # lhu v0, 0xb8(s4) (requested movie) -> addiu v0, zero, N
        assert pieces[221][o:o + 4] == bytes.fromhex("b8008296")
        pieces[221][o:o + 4] = struct.pack("<I", 0x24020000 | n)
        print("TEST ONLY: every movie is movie", n)
    if "--credits" in sys.argv:     # TEST ONLY: STORY starts with the staff roll (scene list $80084CFC: MA01 ->
        e = bytearray(exe)          # staff roll starter $80062470, as after MA04 at $80084DC0)
        o = 0x80084CFC - 0x80010000 + 0x800
        assert struct.unpack_from("<I", e, o)[0] == 0x80061B4C
        struct.pack_into("<I", e, o, 0x80062470)
        exe = bytes(e)
        print("TEST ONLY: STORY starts with the staff roll")
    files = {"FGT0.BIN": assemble(pieces), "SLPS_029.39": exe}
    print(build_disc.build(name, files, log=print))


if __name__ == "__main__":
    main()
