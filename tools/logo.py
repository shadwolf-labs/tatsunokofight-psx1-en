"""Picture text replacement: read a layout picture (work/layout/index.tsv name), draw English in the style of the
Japanese it replaces, write it back with the picture's own palette.

Style copy: every pixel of the original's lettering gets a "depth" (distance in px from the background: 1 =
outer outline, 2 = inner outline, ...). For each depth and row the most common colour is noted. The English text
is drawn, thickened by the outline width, and each new pixel takes the colour noted for its depth and row. That
gives the same outline colours and the same top-to-bottom gradient.

  python -X utf8 tools/logo.py demo NAME "TEXT" [opts]   -> captures/logo_NAME.png (before/after, x3)
Options (also the 3rd column of script/en/logos.tsv), comma separated key=value:
  font=cabin|dejavu|roboto|small (8 px pixel font; rings=N outlines, dy=row) (default dejavu)  track=px between letters (default = outline)  maxol=2   size=px (default: fit)   box=x;y;w;h (part of the picture to redo; default all)
  align=l|c|r   ol=outline width (default: measured)   sq=1 (squeeze to box width)   lines split by |
  fill=index (one fill colour)  c1=/c2= outline colour indexes (c2=- none)
  inpaint=i;j;.. (paint these colours over from around, then draw on top)
  clear=i;j;.. (clear only these colours in the box)  keep=1 (do not clear the box first; draw over)     bg=index (background colour index; default auto)
"""
import os, struct, sys, collections
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, story

LAY = os.path.join(paths.ROOT, "work", "layout", "index.tsv")
FONTS = {"cabin": "CabinCondensed-Bold.ttf", "dejavu": "DejaVuSans-Bold.ttf", "roboto": "Roboto-Regular.ttf"}
FDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")


EXTRA = {   # pictures without a layout table entry
    "title": dict(name="title", piece=213, w=160, h=240, ncol=256, off=0, poff=0),   # title screen 320x240
}


def index():
    out = dict(EXTRA)
    for ln in open(LAY, encoding="utf8"):
        f = ln.rstrip("\n").split("\t")
        if len(f) >= 11 and f[1].isdigit():
            out[f[0]] = dict(name=f[0], piece=int(f[1]), w=int(f[6]), h=int(f[7]), ncol=int(f[8]),
                             off=int(f[9]), poff=int(f[10]))
    return out


class Pic:
    def __init__(self, data, e):
        """data: the piece's bytes (bytearray, edited in place by store())"""
        self.d, self.e = data, e
        a, b, _ = story.split(bytes(data))
        self.a, self.b = a, b
        self.bpp = 4 if e["ncol"] == 16 else 8
        self.W = e["w"] * (4 if self.bpp == 4 else 2)
        self.H = e["h"]
        self.o = a + e["off"]
        self.pal = list(struct.unpack_from("<%dH" % e["ncol"], data, b + e["poff"]))
        self.px = self._load()

    def _load(self):
        d, o, W, H = self.d, self.o, self.W, self.H
        if self.bpp == 4:
            return [[d[o + y * W // 2 + x // 2] >> (4 * (x & 1)) & 15 for x in range(W)] for y in range(H)]
        return [[d[o + y * W + x] for x in range(W)] for y in range(H)]

    def store(self):
        d, o, W = self.d, self.o, self.W
        for y, row in enumerate(self.px):
            if self.bpp == 4:
                for x in range(0, W, 2):
                    d[o + y * W // 2 + x // 2] = row[x] | row[x + 1] << 4
            else:
                d[o + y * W: o + y * W + W] = bytes(row)

    def rgb(self, i):
        c = self.pal[i]
        return ((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31)

    def image(self, scale=1):
        im = Image.new("RGB", (self.W, self.H))
        p = im.load()
        for y in range(self.H):
            for x in range(self.W):
                i = self.px[y][x]
                p[x, y] = self.rgb(i) if self.pal[i] else (60, 0, 60)
        return im.resize((self.W * scale, self.H * scale), Image.NEAREST)


def _depths(mask, W, H):
    """chessboard distance to the nearest non-mask pixel (outside the picture counts as non-mask)"""
    INF = 999
    d = [[INF if mask[y][x] else 0 for x in range(W)] for y in range(H)]
    q = collections.deque()
    for y in range(H):
        for x in range(W):
            if d[y][x] == 0:
                q.append((x, y))
            elif x in (0, W - 1) or y in (0, H - 1):
                d[y][x] = 1
                q.append((x, y))
    while q:
        x, y = q.popleft()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                X, Y = x + dx, y + dy
                if 0 <= X < W and 0 <= Y < H and d[Y][X] > d[y][x] + 1:
                    d[Y][X] = d[y][x] + 1
                    q.append((X, Y))
    return d


def _opts(s):
    o = {}
    for kv in (s or "").split(","):
        if "=" in kv:
            k, v = kv.split("=", 1)
            o[k.strip()] = v.strip()
    return o


def draw_text(lines, W, H, font="cabin", size=None, align="c", sq=False, pad=0, track=0):
    """L image W x H of the text, fitted inside the box with pad px kept free (for outlines); track = extra px
    between letters (at final size); sq = allowed horizontal squeeze factor (e.g. 0.6) or False"""
    fp = os.path.join(FDIR, FONTS.get(font, font))
    SS = 4

    def line_w(f, t):
        if not t:
            return 0
        return sum(f.getlength(ch) for ch in t) + track * SS * (len(t) - 1)

    def mk(sz):
        f = ImageFont.truetype(fp, sz * SS)
        boxes = [f.getbbox(t or " ") for t in lines]
        top = min(b[1] for b in boxes)
        bot = max(b[3] for b in boxes)
        lh = bot - top
        tw = max(int(line_w(f, t)) for t in lines) + 2 * SS
        gap = int(sz * SS * 0.12)
        th = lh * len(lines) + gap * (len(lines) - 1)
        return f, top, lh, tw, th, gap
    iw, ih = (W - 2 * pad) * SS, (H - 2 * pad) * SS
    sz = int(size) if size else max(4, H)
    while True:
        f, top, lh, tw, th, gap = mk(sz)
        if (th <= ih and (tw <= iw or (sq and tw * float(sq) <= iw))) or sz <= 4:
            break
        sz -= 1
    big = Image.new("L", (max(tw, 1), max(th, 1)), 0)
    dr = ImageDraw.Draw(big)
    for i, t in enumerate(lines):
        lw = line_w(f, t)
        x = {"l": 0, "r": tw - lw}.get(align, (tw - lw) / 2) + SS
        for ch in t:
            dr.text((x, i * (lh + gap) - top), ch, font=f, fill=255)
            x += f.getlength(ch) + track * SS
    nw = min(tw, iw)
    big = big.resize((max(1, nw // SS), max(1, th // SS)), Image.LANCZOS)
    out = Image.new("L", (W, H), 0)
    x = {"l": pad, "r": W - pad - big.width}.get(align, (W - big.width) // 2)
    out.paste(big, (x, (H - big.height) // 2))
    return out


def draw_small(lines, W, H, align="l", dy=0):
    """1-bit 8 px pixel font (tools/fonts/small8.bin); cap top on row dy+1"""
    import smallfont
    d = smallfont.data()
    R = smallfont.ROWS
    out = Image.new("L", (W, H), 0)
    p = out.load()
    for k, t in enumerate(lines):
        w = smallfont.width(t, d)
        x = {"l": 0, "r": W - w}.get(align, (W - w) // 2)
        y0 = dy + k * (R + 1)
        for c in t:
            o = (ord(c) - 32) * (R + 1)
            for y in range(R):
                for i in range(8):
                    if d[o + y] >> (7 - i) & 1 and 0 <= x + i < W and 0 <= y0 + y < H:
                        p[x + i, y0 + y] = 255
            x += d[o + R]
    return out


def restyle(pic, lines, opts):
    """replace the lettering in box with the English lines, styled like the original"""
    o = _opts(opts) if isinstance(opts, str) else opts
    bx, by, bw, bh = [int(v) for v in o["box"].split(";")] if "box" in o else (0, 0, pic.W, pic.H)
    px = pic.px
    # background: transparent colours, else the corner colour
    if "bg" in o:
        bgset = {int(o["bg"])}
    else:
        bgset = {i for i, c in enumerate(pic.pal) if c == 0}
        if not any(px[y][x] in bgset for y in (by, by + bh - 1) for x in (bx, bx + bw - 1)):
            bgset = {px[by][bx]}
    bgi = px[by][bx] if px[by][bx] in bgset else min(bgset)
    mask = [[px[by + y][bx + x] not in bgset for x in range(bw)] for y in range(bh)]
    dep = _depths(mask, bw, bh)
    D = collections.defaultdict(collections.Counter)      # depth -> colour counts
    rows = collections.defaultdict(collections.Counter)   # row -> colour counts
    for y in range(bh):
        for x in range(bw):
            if mask[y][x]:
                i = px[by + y][bx + x]
                D[min(dep[y][x], 4)][i] += 1
                rows[y][i] += 1
    if not D:
        raise SystemExit("%s: nothing to replace in box" % pic.e["name"])
    c1 = int(o["c1"]) if "c1" in o else D[1].most_common(1)[0][0]
    c2 = None
    if "c2" in o:
        c2 = int(o["c2"]) if o["c2"] != "-" else None
    elif D[2]:
        t = D[2].most_common(1)[0][0]
        if t != c1 and D[2][t] > 2 * D[4][t]:
            c2 = t
    outl = {c1, c2}
    ys = [y for y in range(bh) if any(mask[y])]
    y0, y1 = min(ys), max(ys) + 1
    fills = {}
    for y in range(bh):
        c = collections.Counter({k: v for k, v in rows[y].items() if k not in outl})
        if c:
            fills[y] = c.most_common(1)[0][0]
    if not fills:
        fills = {y0: c1}
    if "fill" in o:
        fills = {y0: int(o["fill"])}
    rings = [c2, c1] if c2 is not None else [c1]
    rings += [c1] * int(o.get("ol", 0))
    nr = len(rings)
    lines = lines if isinstance(lines, list) else lines.split("|")
    if o.get("font") == "small":
        y0, y1 = 0, bh
        rings = rings[:int(o.get("rings", 0))]
        nr = len(rings)
        tm = draw_small(lines, bw, y1 - y0, o.get("align", "l"), int(o.get("dy", -1)))
    else:
        tm = draw_text(lines, bw, y1 - y0, o.get("font", "dejavu"), o.get("size"), o.get("align", "c"),
                       o.get("sq", "0.6") if o.get("sq") != "0" else False, nr, int(o.get("track", nr)))
    tp = tm.load()
    glyph = [[tp[x, y - y0] >= int(o.get("thr", 110)) if y0 <= y < y1 else False for x in range(bw)]
             for y in range(bh)]
    tys = [y for y in range(bh) if any(glyph[y])]
    ty0, ty1 = (min(tys), max(tys) + 1) if tys else (y0, y1)

    def fill(y):
        yo = y0 + (y - ty0) * (y1 - y0) / max(1, ty1 - ty0)
        return fills[min(fills, key=lambda t: abs(t - yo))]
    clear = {int(v) for v in o["clear"].split(";")} if "clear" in o else set()
    if "inpaint" in o:      # paint these colours over with their surroundings (text over artwork)
        ip = {int(v) for v in o["inpaint"].split(";")}
        todo = {(x, y) for y in range(bh) for x in range(bw) if px[by + y][bx + x] in ip}
        while todo:
            nxt = set()
            for (x, y) in todo:
                c = collections.Counter()
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                    q = (x + dx, y + dy)
                    if 0 <= q[0] < bw and 0 <= q[1] < bh and q not in todo:
                        c[px[by + q[1]][bx + q[0]]] += 1
                if c:
                    px[by + y][bx + x] = c.most_common(1)[0][0]
                else:
                    nxt.add((x, y))
            if len(nxt) == len(todo):
                break
            todo = nxt
        o["keep"] = "1"
    sx, sy = [int(v) for v in o["shadow"].split(";")] if "shadow" in o else (0, 0)
    colour = {}
    for y in range(bh):
        for x in range(bw):
            if glyph[y][x]:
                colour[(x, y)] = fill(y)
    shape = set(colour)
    for c in rings:
        ring = set()
        for (x, y) in shape:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q not in shape and 0 <= q[0] < bw and 0 <= q[1] < bh:
                        ring.add(q)
        for q in ring:
            colour[q] = c
        shape |= ring
    if sx or sy:
        for (x, y) in list(shape):
            q = (x + sx, y + sy)
            if q not in colour and 0 <= q[0] < bw and 0 <= q[1] < bh:
                colour[q] = c1
    for y in range(bh):
        for x in range(bw):
            if (x, y) in colour:
                px[by + y][bx + x] = colour[(x, y)]
            elif "clear" in o:
                if px[by + y][bx + x] in clear:
                    px[by + y][bx + x] = bgi
            elif o.get("keep") != "1":
                px[by + y][bx + x] = bgi


def demo(name, text, opts=""):
    e = index()[name]
    data = bytearray(open(os.path.join(story.FGT, "%03d.bin" % e["piece"]), "rb").read())
    p = Pic(data, e)
    before = p.image(3)
    restyle(p, text, opts)
    after = p.image(3)
    im = Image.new("RGB", (before.width, before.height * 2 + 4), (255, 255, 255))
    im.paste(before, (0, 0))
    im.paste(after, (0, before.height + 4))
    out = os.path.join(paths.ROOT, "captures", "logo_%s.png" % name)
    im.save(out)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "demo":
        print(demo(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else ""))
