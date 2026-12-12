"""Staff roll: script/en/credits.txt drawn into the 16 strip pictures of piece 380 (379_74_380_10 .. _25,
white text on black, 4-bit, palette 1..9 = grey ramp light to dark). Lines are packed into the strips in order;
a line never crosses a strip; a heading or role is not left as the last line of a strip.

  python -X utf8 tools/credits.py preview OUT.png
"""
import os, sys, struct
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, logo

STRIPS = ["379_74_380_%02d" % n for n in range(10, 26)]
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Roboto-Regular.ttf")
SIZE, PITCH, INDENT, SS = 11, 12, 20, 4


def read():
    if os.environ.get("TF_CRDIAG"):        # TEST ONLY: label every line with its strip (to see the roll order)
        out = []
        for k, n in enumerate(STRIPS):
            h = logo.index()[n]["h"]
            out += ["S%d line %d" % (k, j) for j in range(h // PITCH)] + ["---"]
        return out
    out = []
    for ln in open(os.path.join(paths.ROOT, "script", "en", "credits.txt"), encoding="utf8"):
        ln = ln.rstrip("\n")
        if ln.startswith("#"):
            continue
        out.append(ln)
    while out and not out[0]:
        out.pop(0)
    return out


def width(t, f):
    return f.getlength(t) / SS


def layout(lines, sizes):
    """sizes: [(w, h)] -> list of line lists, one per strip"""
    f = ImageFont.truetype(FONT, SIZE * SS)
    strips, i = [], 0
    for w, h in sizes:
        n = h // 10                 # at most this many lines (pitch 10 when crowded, else PITCH)
        cur = []
        while i < len(lines) and len(cur) < n:
            t = lines[i]
            if t == "---":
                if cur:
                    break
                i += 1
                continue
            body = t[2:] if t[:2] in ("> ", "= ") else t
            if width(body, f) + (INDENT if t.startswith("> ") else 0) > w - 2:
                raise SystemExit("credits: line too wide for a %d px strip: %s" % (w, t))
            cur.append(t)
            i += 1
        if len(cur) >= n and i < len(lines) and lines[i] != "---":
            raise SystemExit("credits: strip %d (%dx%d) overflows at: %s" % (len(strips), w, h, lines[i]))
        while False:
            i -= 1
            cur.pop()
        while cur and not cur[0]:
            cur.pop(0)
        strips.append(cur)
    while i < len(lines) and lines[i] in ("---", ""):
        i += 1
    if i < len(lines):
        raise SystemExit("credits: %d lines do not fit" % (len(lines) - i))
    return strips


def render(lines, w, h):
    f = ImageFont.truetype(FONT, SIZE * SS)
    pitch = min(PITCH, h // max(1, len(lines)))
    big = Image.new("L", (w * SS, h * SS), 0)
    dr = ImageDraw.Draw(big)
    for k, t in enumerate(lines):
        y = (k * pitch + 1) * SS
        if t.startswith("= "):
            body = t[2:]
            x = (w * SS - f.getlength(body)) / 2
        elif t.startswith("> "):
            body, x = t[2:], INDENT * SS
        else:
            body, x = t, SS
        dr.text((x, y), body, font=f, fill=255)
    return big.resize((w, h), Image.LANCZOS)


def apply(pieces, log=print):
    idx = logo.index()
    pics = [logo.Pic(pieces[idx[n]["piece"]], idx[n]) for n in STRIPS]
    strips = layout(read(), [(p.W, p.H) for p in pics])
    for p, lines in zip(pics, strips):
        im = render(lines, p.W, p.H).load()
        # grey ramp: palette entries 1..9 (light to dark); 0 = transparent background
        ramp = sorted(((logo_lum(p.pal[i]), i) for i in range(1, 10)), reverse=True)
        lo = ramp[-1][0]
        for y in range(p.H):
            for x in range(p.W):
                v = im[x, y]
                if v < lo * 0.5:
                    p.px[y][x] = 0
                else:
                    p.px[y][x] = min(ramp, key=lambda t: abs(t[0] - v))[1]
        p.store()
    log("credits: %d lines in %d strips" % (sum(len(s) for s in strips), len(strips)))
    return pics


def logo_lum(c):
    r, g, b = c & 31, (c >> 5) & 31, (c >> 10) & 31
    return (r + g + b) * 255 // 93


if __name__ == "__main__":
    import build
    pieces = build.Pieces()
    pics = apply(pieces)
    ims = [p.image(1) for p in pics]
    W = sum(i.width + 6 for i in ims[:8])
    H = max(i.height for i in ims[:8]) + max(i.height for i in ims[8:]) + 6
    sh = Image.new("RGB", (W, H), (255, 255, 255))
    x = 0
    for k, im in enumerate(ims):
        if k == 8:
            x = 0
        sh.paste(im, (x, 0 if k < 8 else max(i.height for i in ims[:8]) + 6))
        x += im.width + 6
    sh.save(sys.argv[2])
