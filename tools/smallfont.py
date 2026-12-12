"""Small proportional font for battle voice subtitles: DejaVu Sans Bold at 8 px, letters ' '..'~', one-bit.

Each glyph: ROWS bytes (one per row, bit 7 = leftmost pixel, up to 8 px wide) + 1 byte advance (pixels to the
next letter). Cap tops on row 1, baseline under row BASE, descenders to the last row. The outline is not stored:
tools/voicesubs.py draws it around the ink at run time.

  python tools/smallfont.py [OUT.png]     re-render tools/fonts/small8.bin (+ preview; needs Pillow, no -I)
  data() -> bytes (95 x (ROWS + 1)); width(text) -> pixels; wrap(text, w) -> lines
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TTF = os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf")
BIN = os.path.join(HERE, "fonts", "small8.bin")
SIZE = 8
ROWS = 9           # rows 0..8: cap top on row 1, baseline below row 6, descenders on rows 7-8
TOP = 1
THR = 100          # ink threshold (same as the mockup the user chose)
SPACE = 3
GAP = 1            # empty columns after each letter's ink
CHARS = [chr(c) for c in range(0x20, 0x7F)]
# hand fixes (rows 0-8; the advance is kept): at 8 px "o" came out almost like "a" (Game 2 found it: "Andromeda"
# read "Andramada"); a round o, its right side one column further out
FIX = {"o": [".....", ".....", ".....", ".###.", "##.##", "##.##", ".###.", ".....", "....."]}


def render():
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(TTF, SIZE)
    cap = f.getbbox("H")[1]
    out = bytearray()
    for c in CHARS:
        rows, adv = [0] * ROWS, SPACE
        if c != " ":
            im = Image.new("L", (16, 16), 0)
            ImageDraw.Draw(im).text((2, TOP - cap), c, font=f, fill=255)
            m = im.point(lambda v: 255 if v >= THR else 0)
            box = m.getbbox()
            if box:
                x0, x1 = box[0], min(box[2], box[0] + 8)
                for y in range(ROWS):
                    rows[y] = sum(1 << (7 - (x - x0)) for x in range(x0, x1) if m.getpixel((x, y)))
                adv = x1 - x0 + GAP
        if c in FIX:
            rows = [sum(1 << (7 - i) for i, ch in enumerate(r) if ch == "#") for r in FIX[c]]
        out += bytes(rows) + bytes([adv])
    return bytes(out)


def data():
    return open(BIN, "rb").read()


def width(text, d=None):
    d = d or data()
    return sum(d[(ord(c) - 32) * (ROWS + 1) + ROWS] for c in text) - GAP if text else 0


def wrap(text, w):
    d = data()
    out = []
    for para in text.split("\n"):
        cur = ""
        for wd in para.split():
            t = (cur + " " + wd).strip()
            if cur and width(t, d) > w:
                out.append(cur)
                cur = wd
            else:
                cur = t
        out.append(cur)
    return out


if __name__ == "__main__":
    b = render()
    open(BIN, "wb").write(b)
    print(len(b), "bytes ->", BIN)
    if len(sys.argv) > 1:
        from PIL import Image
        lines = ["Earth won't be yours!", "Charge! All hands, battle", "stations! Output at 120%.",
                 "The quick brown fox jumps over", "the lazy dog. 0123456789 ?!,.;:'"]
        im = Image.new("RGB", (160, 12 * len(lines)), (20, 30, 60))
        for k, ln in enumerate(lines):
            x = 1
            for c in ln:
                o = (ord(c) - 32) * (ROWS + 1)
                for y in range(ROWS):
                    for i in range(8):
                        if b[o + y] >> (7 - i) & 1:
                            im.putpixel((x + i, 12 * k + 1 + y), (255, 255, 255))
                x += b[o + ROWS]
        im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(sys.argv[1])
