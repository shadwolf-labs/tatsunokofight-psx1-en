"""Gallery heroine pictures (pieces 297 Jun, 306 Luna, 315 Teru, 324 Hiromi, 334 Neon): the heroine's name is
written over the artwork as big outlined letters (1-2 px outline, black or white; inside the letters the art is
lightened or darkened a little). This tool takes the Japanese name off and writes the English one in the same style.

How the name is taken off (inside a box around it, per picture):
  outline = pixels near the outline colour that belong to a large connected stroke (stars/sparkles are small);
  the other pixels are split into regions; a region reached by crossing an odd number of outlines from the box
  edge is inside a letter. The letter tint is measured (inside vs outside pixels next to the same outline,
  per colour channel: inside = k * outside + m) and undone; the outline pixels are filled from their neighbours.
Then the English name is drawn (DejaVu Sans Bold, hollow: same outline colour and width, same tint inside) and
both halves (640x240 each, own 256-colour palette) are written back with their own palettes.

  python -X utf8 tools/galcap.py demo PIECE   -> captures/galcap_PIECE.png (before / cleaned / English)
Used by build.py (apply).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
import logo

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "DejaVuSans-Bold.ttf")

# piece: box (x0, y0, x1, y1) around the Japanese, outline colour, English lines [(text, x, y, size)], outline width
CAPS = {
    297: dict(box=(50, 100, 500, 405), ol="black", thin=True, text=[("JUN", 60, 150, 64), ("THE SWAN", 60, 222, 44)]),
    306: dict(box=(330, 0, 640, 140), ol2=(395, 150, 640, 240), ol="white",
              text=[("LUNA", 380, 70, 60), ("KOZUKI", 380, 138, 50)]),
    315: dict(box=(0, 0, 230, 300), ol="white", text=[("TERU", 20, 40, 60), ("NANBA", 20, 108, 46)]),
    324: dict(box=(0, 0, 640, 480), ol="white", text=[("HIROMI", 330, 300, 56), ("TENCHI", 330, 362, 56)]),
    334: dict(box=(360, 280, 640, 470), ol="white", text=[("NEON", 380, 360, 72)]),
}


def load(pieces, n):
    idx = logo.index()
    pics = [logo.Pic(pieces[n], idx["225_35_%d_%02d" % (n, h)]) for h in (0, 1)]
    rgb = np.zeros((480, 640, 3), np.float64)
    for h, p in enumerate(pics):
        pal = np.array([p.rgb(i) for i in range(256)], np.float64)
        rgb[h * 240:(h + 1) * 240] = pal[np.array(p.px)]
    return pics, rgb


def store(pics, rgb):
    for h, p in enumerate(pics):
        pal = np.array([p.rgb(i) for i in range(256)], np.float64)
        ok = np.array([i for i in range(256) if p.pal[i]])         # colour 0 = transparent: never use it
        part = rgb[h * 240:(h + 1) * 240].reshape(-1, 3)
        old = np.array(p.px).reshape(-1)
        same = np.all(np.abs(pal[old] - part) < 0.5, axis=1)
        out = old.copy()
        todo = np.where(~same)[0]
        for s in range(0, len(todo), 4096):
            t = todo[s:s + 4096]
            dist = ((part[t, None, :] - pal[None, ok, :]) ** 2).sum(2)
            out[t] = ok[dist.argmin(1)]
        p.px = out.reshape(240, 640).tolist()
        p.store()


def regions(free):
    """label 4-connected regions of True pixels"""
    H, W = free.shape
    lab = np.full((H, W), -1, np.int32)
    n = 0
    for y0 in range(H):
        for x0 in range(W):
            if free[y0, x0] and lab[y0, x0] < 0:
                st = [(y0, x0)]
                lab[y0, x0] = n
                while st:
                    y, x = st.pop()
                    for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                        if 0 <= yy < H and 0 <= xx < W and free[yy, xx] and lab[yy, xx] < 0:
                            lab[yy, xx] = n
                            st.append((yy, xx))
                n += 1
    return lab, n


def outline_mask(sub, col, thin=False):
    m = np.all(sub == (0 if col == "black" else 255), axis=2)       # the outlines are pure black / pure white
    if thin:    # 1-px outline: leave out the artwork's own thicker lines (pixels of a full 2x2 block, grown by 1)
        blk = m[:-1, :-1] & m[1:, :-1] & m[:-1, 1:] & m[1:, 1:]
        thick = np.zeros_like(m)
        for dy in (0, 1):
            for dx in (0, 1):
                thick[dy:dy + blk.shape[0], dx:dx + blk.shape[1]] |= blk
        g = thick.copy()
        g[1:] |= thick[:-1]; g[:-1] |= thick[1:]; g[:, 1:] |= thick[:, :-1]; g[:, :-1] |= thick[:, 1:]
        m &= ~g
    lab, n = regions(m)
    size = np.bincount(lab[lab >= 0], minlength=n)
    big = np.zeros(n + 1, bool)
    big[:n] = size >= 60
    return m & big[lab]


def clean(rgb, box, col, thin=False):
    """take the outlined letters off inside box; returns (cleaned rgb, tint (k, m), outline width)"""
    x0, y0, x1, y1 = box
    sub = rgb[y0:y1, x0:x1].copy()
    ol = outline_mask(sub, col, thin)
    # a little wider: the anti-aliased edge of the outline
    grow = ol.copy()
    grow[1:] |= ol[:-1]; grow[:-1] |= ol[1:]; grow[:, 1:] |= ol[:, :-1]; grow[:, :-1] |= ol[:, 1:]
    lab, n = regions(~grow)
    # depth of each region: breadth-first from regions on the box edge, across outline pixels
    H, W = lab.shape
    edge = set(lab[0].tolist()) | set(lab[-1].tolist()) | set(lab[:, 0].tolist()) | set(lab[:, -1].tolist())
    edge.discard(-1)
    adj = [set() for _ in range(n)]
    ys, xs = np.where(grow)
    for y, x in zip(ys, xs):
        near = set()
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and lab[yy, xx] >= 0:
                    near.add(lab[yy, xx])
        for a in near:
            adj[a] |= near
    depth = [-1] * n
    q = list(edge)
    for r in q:
        depth[r] = 0
    i = 0
    while i < len(q):
        r = q[i]; i += 1
        for s in adj[r]:
            if depth[s] < 0:
                depth[s] = depth[r] + 1
                q.append(s)
    dep = np.array(depth + [0])[lab]
    inside = (dep % 2 == 1) & (lab >= 0)
    # tint: pairs of inside / outside pixels near the same outline
    ins, outs = [], []
    for y, x in zip(ys[::3], xs[::3]):
        for dy, dx in ((0, 1), (1, 0)):
            a = b = None
            for s in range(1, 5):
                for sign in (1, -1):
                    yy, xx = y + sign * s * dy, x + sign * s * dx
                    if 0 <= yy < H and 0 <= xx < W and not grow[yy, xx]:
                        if inside[yy, xx] and a is None:
                            a = sub[yy, xx]
                        elif not inside[yy, xx] and lab[yy, xx] >= 0 and b is None:
                            b = sub[yy, xx]
            if a is not None and b is not None:
                ins.append(a); outs.append(b)
    ins, outs = np.array(ins), np.array(outs)
    k, m = np.ones(3), np.zeros(3)
    if len(ins) > 30:
        for c in range(3):
            A = np.vstack([outs[:, c], np.ones(len(outs))]).T
            kk, mm = np.linalg.lstsq(A, ins[:, c], rcond=None)[0]
            k[c], m[c] = max(0.3, min(1.5, kk)), mm
    out = sub.copy()
    out[inside] = np.clip((sub[inside] - m) / k, 0, 255)
    # fill the outline pixels from known neighbours (repeated averaging)
    known = ~grow
    for _ in range(40):
        if known.all():
            break
        acc = np.zeros_like(out); cnt = np.zeros(known.shape)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            sh_k = np.zeros_like(known); sh_v = np.zeros_like(out)
            sy0, sy1 = max(0, dy), H + min(0, dy)
            sx0, sx1 = max(0, dx), W + min(0, dx)
            sh_k[sy0:sy1, sx0:sx1] = known[sy0 - dy:sy1 - dy, sx0 - dx:sx1 - dx]
            sh_v[sy0:sy1, sx0:sx1] = out[sy0 - dy:sy1 - dy, sx0 - dx:sx1 - dx]
            acc += sh_v * sh_k[..., None]; cnt += sh_k
        new = (~known) & (cnt > 0)
        out[new] = acc[new] / cnt[new][:, None]
        known = known | new
    width = max(1, int(round(ol.sum() / max(1, (grow.sum() - ol.sum()) / 2))))
    res = rgb.copy()
    res[y0:y1, x0:x1] = out
    return res, (k, m), min(2, width)


def draw(rgb, lines, col, tint, width):
    k, m = tint
    H, W = rgb.shape[:2]
    fill = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(fill)
    for text, x, y, size in lines:
        d.text((x, y), text, font=ImageFont.truetype(FONT, size), fill=255, anchor="ls")
    f = np.array(fill) > 127
    grow = f.copy()
    for _ in range(width):
        g = grow.copy()
        g[1:] |= grow[:-1]; g[:-1] |= grow[1:]; g[:, 1:] |= grow[:, :-1]; g[:, :-1] |= grow[:, 1:]
        grow = g
    out = rgb.copy()
    out[f] = np.clip(rgb[f] * k + m, 0, 255)
    oc = np.array((16, 16, 16) if col == "black" else (248, 248, 248), np.float64)
    out[grow & ~f] = oc
    return out


def process(pieces, n):
    c = CAPS[n]
    pics, rgb = load(pieces, n)
    before = rgb.copy()
    cl, tint, width = clean(rgb, c["box"], c["ol"], c.get("thin", False))
    if "ol2" in c:
        cl, _, _ = clean(cl, c["ol2"], c["ol"])
    new = draw(cl, c["text"], c["ol"], tint, width)
    return pics, before, cl, new


def apply(pieces, log):
    for n in CAPS:
        pics, _, _, new = process(pieces, n)
        store(pics, new)
    log("gallery captions: %d pictures" % len(CAPS))


def demo(n):
    import build
    pieces = build.Pieces()
    pics, before, cl, new = process(pieces, n)
    store(pics, new)
    _, after = load(pieces, n)
    sheet = Image.new("RGB", (640 * 3, 480))
    for i, a in enumerate((before, cl, after)):
        sheet.paste(Image.fromarray(a.astype(np.uint8)), (640 * i, 0))
    out = os.path.join(paths.ROOT, "captures", "galcap_%d.png" % n)
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    if sys.argv[1] == "demo":
        demo(int(sys.argv[2]))
