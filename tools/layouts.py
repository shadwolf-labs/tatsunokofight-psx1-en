"""Every picture described by the layout tables (32-byte entries, see tools/story.py) rendered with its palette.
  python tools/layouts.py  -> work/lay/T_G_PIECE_K.png + work/lay/index.tsv + contact sheets work/lay/sheetNN.png
A group (one table run starting at data offset 0) belongs to every piece whose picture-data and palette sizes
equal the group's end."""
import os, struct, sys
from collections import defaultdict
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
import story

OUT = os.path.join(paths.ROOT, "work", "layout")


def pieces_by_size():
    by = defaultdict(list)
    for f in sorted(os.listdir(story.FGT)):
        if not f.endswith(".bin"):
            continue
        d = open(os.path.join(story.FGT, f), "rb").read()
        if len(d) < 8:
            continue
        sp = story.split(d)
        if sp:
            by[(sp[1] - sp[0], sp[2] - sp[1])].append(int(f[:3]))
    return by


def pal(tail, poff, n):
    out = []
    for i in range(n):
        c = struct.unpack_from("<H", tail, poff + 2 * i)[0] if poff + 2 * i + 2 <= len(tail) else 0
        out.append(((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3))
    return out


def render(d, a, b, e):
    tail = d[b:]
    raw = d[a + e["off"]: a + e["off"] + e["w"] * e["h"] * 2]
    p = pal(tail, e["poff"], e["ncol"])
    if e["ncol"] == 16:
        W = e["w"] * 4
        im = Image.new("RGB", (W, e["h"]))
        px = im.load()
        for y in range(e["h"]):
            for x in range(e["w"] * 2):
                c = raw[y * e["w"] * 2 + x] if y * e["w"] * 2 + x < len(raw) else 0
                px[2 * x, y] = p[c & 15]
                px[2 * x + 1, y] = p[c >> 4]
    else:
        W = e["w"] * 2
        im = Image.frombytes("P", (W, e["h"]), raw.ljust(W * e["h"], b"\0"))
        im.putpalette([v for c in p for v in c])
        im = im.convert("RGB")
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    by = pieces_by_size()
    gs = story.groups()
    best, _ = story.match()          # dialogue pieces: the one group that fits text pages exactly
    rows, thumbs = [], []
    for gi, g in enumerate(gs):
        last = g[-1]
        key = (last["off"] + last["w"] * last["h"] * 2, last["poff"] + last["ncol"] * 2)
        for n in by.get(key, []):
            if n in best and gi not in best[n][:1]:
                continue
            d = open(os.path.join(story.FGT, "%03d.bin" % n), "rb").read()
            a, b, _ = story.split(d)
            for k, e in enumerate(g):
                if e["w"] * e["h"] < 64:
                    continue
                im = render(d, a, b, e)
                name = "%d_%02d_%03d_%02d" % (e["t"], gi, n, k)
                im.save(os.path.join(OUT, name + ".png"))
                rows.append("\t".join(map(str, (name, n, e["t"], hex(e["o"]), e["x"], e["y"], e["w"], e["h"], e["ncol"], e["off"], e["poff"]))))
                thumbs.append((name, im))
    open(os.path.join(OUT, "index.tsv"), "w").write("\n".join(rows) + "\n")
    # sheets: thumbnails max 240x180
    per = 40
    for s in range(0, len(thumbs), per):
        sh = Image.new("RGB", (8 * 250, 5 * 200), (40, 40, 60))
        dr = ImageDraw.Draw(sh)
        for i, (name, im) in enumerate(thumbs[s:s + per]):
            t = im.copy(); t.thumbnail((240, 180))
            x, y = (i % 8) * 250, (i // 8) * 200
            sh.paste(t, (x + 5, y + 14)); dr.text((x + 5, y + 1), name, fill="white")
        sh.save(os.path.join(OUT, "sheet%02d.png" % (s // per)))
    print(len(thumbs), "pictures,", (len(thumbs) + per - 1) // per, "sheets")


if __name__ == "__main__":
    main()
