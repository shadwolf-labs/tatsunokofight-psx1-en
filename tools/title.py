"""Title screen (piece 213, 320x240, 256 colours): English logo, English copyright line, translation credit.
- Logo: inside the logo area the red letters (and the white outline next to them) are painted over from their
  surroundings, then "TATSUNOKO FIGHT" is drawn in red with a white outline.
- Copyright line (bottom black bar, rows 216-239): redrawn in English at the same place.
- "Translation by shadwolf-labs": top black bar (rows 0-22), away from the TV's cropped edge.
  python -X utf8 tools/title.py OUT.png   -> preview (x2)
"""
import os, sys, collections
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import logo

LOGO_BOX = (20, 76, 296, 92)        # x, y, w, h of the Japanese logo
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
COPYRIGHT = "© TATSUNOKO PRO / © TAKARA CO., LTD. 2000"
CREDIT = "Translation by shadwolf-labs"


def isred(c):
    return c[0] > 140 and c[0] > c[1] + 70 and c[0] > c[2] + 40


def iswhite(c):
    return min(c) > 190


def nearest(p, rgb, cache={}):
    k = (id(p), rgb)
    if k not in cache:
        cache[k] = min(range(256), key=lambda i: sum((a - b) ** 2 for a, b in zip(p.rgb(i), rgb)))
    return cache[k]


def text_line(p, text, y0, h, size, colour=(230, 230, 230)):
    """draw grey text centred on black between rows y0 .. y0+h (whole width cleared to black)"""
    SS = 4
    f = ImageFont.truetype(os.path.join(FD, "Roboto-Regular.ttf"), size * SS)
    big = Image.new("L", (320 * SS, h * SS), 0)
    dr = ImageDraw.Draw(big)
    bb = f.getbbox(text)
    dr.text(((320 * SS - (bb[2] - bb[0])) / 2 - bb[0], (h * SS - (bb[3] - bb[1])) / 2 - bb[1]), text, font=f, fill=255)
    im = big.resize((320, h), Image.LANCZOS).load()
    black = p.px[y0 + h - 1][0] if p.pal[p.px[y0 + h - 1][0]] else 1    # the bar's own (opaque) black
    for y in range(h):
        for x in range(320):
            v = im[x, y] / 255
            p.px[y0 + y][x] = black if v < 0.12 else nearest(p, tuple(max(9, int(c * v)) for c in colour))


def apply(pieces, log=print):
    e = logo.index()["title"]
    p = logo.Pic(pieces[213], e)
    bx, by, bw, bh = LOGO_BOX
    rgb = {i: p.rgb(i) for i in range(256)}
    red = {(x, y) for y in range(by, by + bh) for x in range(bx, bx + bw) if isred(rgb[p.px[y][x]])}
    near = set()
    for (x, y) in red:
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                q = (x + dx, y + dy)
                if bx <= q[0] < bx + bw and by <= q[1] < by + bh and q not in red and iswhite(rgb[p.px[q[1]][q[0]]]):
                    near.add(q)
    todo = red | near
    while todo:
        nxt = set()
        for (x, y) in todo:
            c = collections.Counter()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q not in todo and 0 <= q[0] < 320 and 0 <= q[1] < 240:
                        c[p.px[q[1]][q[0]]] += 1
            if c:
                p.px[y][x] = c.most_common(1)[0][0]
            else:
                nxt.add((x, y))
        if len(nxt) == len(todo):
            break
        todo = nxt
    # English logo: red fill, white inner outline, dark red outer outline
    redi = nearest(p, (255, 8, 24))
    white = nearest(p, (255, 255, 255))
    dark = nearest(p, (120, 0, 16))
    logo.restyle(p, "TATSUNOKO|FIGHT", "box=%d;%d;%d;%d,fill=%d,c2=%d,c1=%d,keep=1,font=dejavu,sq=0.8,track=2,bg=-1"
                 % (bx, by, bw, bh, redi, white, dark))
    text_line(p, COPYRIGHT, 216, 24, 10)
    text_line(p, CREDIT, 4, 18, 11, (255, 255, 255))
    p.store()
    log("title screen")
    return p


if __name__ == "__main__":
    import build
    p = apply(build.Pieces())
    p.image(2).save(sys.argv[1])
