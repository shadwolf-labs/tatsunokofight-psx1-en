"""Story dialogue scenes: archive pieces 339-378 (each = pictures uploaded in order) and their layout tables in
piece 220 (32-byte entries: x y w h clut_x clut_y ncolours 1 pixw ph h data_off pal_off; offsets from the start
of the piece's picture data / palette block).

  python -X utf8 tools/story.py list            -> which layout group fits each piece, text pages
  python -X utf8 tools/story.py pages OUTDIR    -> every text page as PNG (NNN_pK.png) + sheets
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

FGT = os.path.join(paths.ROOT, "work", "fgt")
BASE220 = 0x800C7DF0          # load address of piece 220 (rev0, seen in RAM)
PIECES = range(339, 379)


def split(d):
    """picture pack: header of 2 or 3 offsets (picture data, palettes[, extra]) -> (a, b, end of palettes)"""
    h = struct.unpack_from("<I", d)[0]
    if h not in (8, 12) or len(d) < h:
        return None
    offs = list(struct.unpack_from("<%dI" % (h // 4), d)) + [len(d)]
    if offs[0] != h or not all(offs[i] <= offs[i + 1] for i in range(len(offs) - 1)):
        return None
    return offs[0], offs[1], offs[2]


def piece(n):
    d = open(os.path.join(FGT, "%03d.bin" % n), "rb").read()
    a, b, e = split(d)
    return d, a, b


TABLES = (220, 222, 223, 224, 225, 226, 228, 379)
GREY = struct.pack("<16H", 0, 0, 0xad6b, 0xb18d, 0xb5ad, 0xb9ce, 0xbdef, 0xbdf0, 0xc631, 0xca52, 0xd294, 0xdad6,
                   0xe318, 0xeb5a, 0xef7c, 0xffff)   # text palette


def entries(tn=None):
    out = []
    for t in ([tn] if tn else TABLES):
        out += _entries(t)
    return out


def _entries(tn):
    d = open(os.path.join(FGT, "%03d.bin" % tn), "rb").read()
    out = []
    for o in range(0, len(d) - 32, 4):
        x, y, w, h, cx, cy, ncol, rows, pw, ph1, ph, off, poff = struct.unpack_from("<6hHHHHIII", d, o)
        if (ncol, rows) in ((16, 1), (256, 1)) and 0 < w <= 512 and 0 < h <= 512 and off % 4 == 0 \
                and poff % 32 == 0 and poff < 4096 and off < 600000 and ph == h:
            out.append(dict(t=tn, o=o, x=x, y=y, w=w, h=h, cx=cx, cy=cy, ncol=ncol, off=off, poff=poff))
    return out


def groups():
    gs, cur = [], []
    for e in entries():
        if (e["off"] == 0 or (cur and e["t"] != cur[-1]["t"])) and cur:
            gs.append(cur)
            cur = []
        cur.append(e)
    gs.append(cur)
    return gs


def match():
    """piece -> layout group (by total picture size and palette size)"""
    res = {}
    gs = groups()
    for n in PIECES:
        d, a, b = piece(n)
        px, tail = b - a, split(d)[2] - b
        fits = []
        for gi, g in enumerate(gs):
            last = g[-1]
            end = last["off"] + last["w"] * last["h"] * 2
            pend = last["poff"] + last["ncol"] * 2
            if end == px and pend == tail:
                tp = text_pages(g)
                grey = [d[b + e["poff"]: b + e["poff"] + 32] == GREY for e in g]
                istext = [e in tp for e in g]
                if tp and grey == istext:
                    fits.append(gi)
        res[n] = fits
    return res, gs


def text_pages(g):
    return [e for e in g if e["w"] == 48 and e["h"] == 48 and e["ncol"] == 16]


def main():
    cmd = sys.argv[1]
    res, gs = match()
    if cmd == "list":
        for n, fits in res.items():
            if not fits:
                print(n, "NO LAYOUT")
                continue
            g = gs[fits[0]]
            print(n, "groups", fits, "table %d +%#x" % (g[0]["t"], g[0]["o"]), "text pages", len(text_pages(g)),
                  "offs", [e["off"] for e in text_pages(g)] if len(set(tuple(e["off"] for e in text_pages(gs[f])) for f in fits)) > 1 else "")
    elif cmd == "pages":
        from PIL import Image, ImageDraw
        out = sys.argv[2]
        os.makedirs(out, exist_ok=True)
        allp = []
        for n, fits in res.items():
            if not fits:
                continue
            d, a, b = piece(n)
            for k, e in enumerate(text_pages(gs[fits[0]])):
                raw = d[a + e["off"]: a + e["off"] + 4608]
                im = Image.new("L", (192, 48))
                p = im.load()
                for yy in range(48):
                    for xx in range(96):
                        c = raw[yy * 96 + xx]
                        p[2 * xx, yy] = (c & 15) * 17
                        p[2 * xx + 1, yy] = (c >> 4) * 17
                name = "%03d_p%d" % (n, k)
                im.save(os.path.join(out, name + ".png"))
                allp.append((name, im))
        # sheets: 4 columns x 12 rows, scaled x2
        per = 48
        for s in range(0, len(allp), per):
            chunk = allp[s:s + per]
            sh = Image.new("L", (4 * 400, 12 * 110), 40)
            dr = ImageDraw.Draw(sh)
            for i, (name, im) in enumerate(chunk):
                x, y = (i % 4) * 400, (i // 4) * 110
                dr.text((x + 2, y), name, fill=255)
                sh.paste(im.resize((384, 96)), (x + 2, y + 12))
            sh.save(os.path.join(out, "sheet%02d.png" % (s // per)))
        print(len(allp), "pages")


if __name__ == "__main__":
    main()


def is_text_pal(raw):
    """16-colour palette of a text picture: entry 0 (and 1) transparent black, the rest a rising grey ramp."""
    w = struct.unpack("<16H", raw)
    if w[0] != 0 or w[1] != 0 or w[15] & 0x7FFF != 0x7FFF:
        return False
    prev = 0
    for c in w[2:]:
        if c & 0x7FFF == 0:
            continue
        r, g, b = c & 31, (c >> 5) & 31, (c >> 10) & 31
        if max(r, g, b) - min(r, g, b) > 1 or r < prev:
            return False
        prev = r
    return True


def all_text_slots():
    """Every grey-palette 16-colour picture in every piece a layout group fits (dialogue pieces: only their own
    group). -> {(piece, k): dict(off=byte offset in piece, w=px, h=px, entry)} with k counting text pictures."""
    import collections
    by = collections.defaultdict(list)
    for f in sorted(os.listdir(FGT)):
        if f.endswith(".bin"):
            d = open(os.path.join(FGT, f), "rb").read()
            sp = split(d) if len(d) >= 8 else None
            if sp:
                by[(sp[1] - sp[0], sp[2] - sp[1])].append(int(f[:3]))
    res, gs = match()
    out = {}
    done = set()
    for gi, g in enumerate(gs):
        last = g[-1]
        key = (last["off"] + last["w"] * last["h"] * 2, last["poff"] + last["ncol"] * 2)
        for n in by.get(key, []):
            if n in res and gi not in res[n][:1]:
                continue
            if n in done:
                continue
            d = open(os.path.join(FGT, "%03d.bin" % n), "rb").read()
            a, b, _ = split(d)
            k = 0
            for e in g:
                pal = d[b + e["poff"]: b + e["poff"] + 32]
                if e["ncol"] == 16 and len(pal) == 32 and is_text_pal(pal):
                    out[(n, k)] = dict(off=a + e["off"], w=e["w"] * 4, h=e["h"], e=e, pal=pal)
                    k += 1
            if k:
                done.add(n)
    return out
