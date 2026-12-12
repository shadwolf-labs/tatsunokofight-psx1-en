"""English text pages for the 4-bit grey-palette text pictures (dialogue pages, win quotes ...).

A page is W x H pixels, 4-bit, using the game's grey text palette (story.GREY): index 0/1 = transparent,
2..15 = grey ramp up to white. Lines are LINE_H px apart (16, as the Japanese), text drawn white with
anti-aliasing mapped onto the ramp.

  python -X utf8 tools/textpage.py demo "line 1|line 2|line 3" OUT.png     (preview, x3)
As a library: page(lines, w=192, h=48) -> bytes (4-bit, rows of w/2 bytes); width(text) -> pixels; fits(...)
"""
import os
import struct
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

FONT = os.path.join(HERE, "fonts", "Roboto-Regular.ttf")   # Apache 2.0 (fonts/LICENSE_ROBOTO.txt)
SIZE = 13                  # px; cap height ~9 px, like the Japanese 12-px glyphs
SS = 4                     # supersampling
LINE_H = 16
TOP = 1                    # first line's top inside its 16-px row
X0 = 1

# grey ramp of the palette (index 2..15) as 8-bit luminance, for mapping anti-aliased pixels
RAMP = [0x6b, 0x8d, 0xad, 0xce, 0xef, 0xf0, 0x31, 0x52, 0x94, 0xd6, 0x18, 0x5a, 0x7c, 0xff]


def _lum(c):
    r, g, b = c & 31, (c >> 5) & 31, (c >> 10) & 31
    return (r + g + b) * 255 // 93


def ramp(pal=None):
    """[(luminance, index)] of the palette's visible entries (default: the dialogue palette)"""
    import story
    w = struct.unpack("<16H", pal or story.GREY)
    return sorted((_lum(w[i]), i) for i in range(16) if w[i] & 0x7FFF)


_font = None


def font():
    global _font
    if _font is None:
        _font = ImageFont.truetype(FONT, SIZE * SS)
    return _font


def width(text):
    return (font().getlength(text) + SS - 1) // SS


def render(lines, w=192, h=48):
    """-> PIL 'L' image w x h, white text on black"""
    big = Image.new("L", (w * SS, h * SS), 0)
    dr = ImageDraw.Draw(big)
    f = font()
    for i, t in enumerate(lines):
        dr.text((X0 * SS, (i * LINE_H + TOP) * SS), t, font=f, fill=255)
    return big.resize((w, h), Image.LANCZOS)


def page(lines, w=192, h=48, pal=None):
    im = render(lines, w, h)
    rp = ramp(pal)
    lo = rp[0][0]
    px = im.load()
    out = bytearray(w * h // 2)
    for y in range(h):
        for x in range(w):
            v = px[x, y]
            if v < lo * 0.55:
                idx = 0
            else:
                idx = min(rp, key=lambda t: abs(t[0] - v))[1]
            o = y * (w // 2) + x // 2
            out[o] |= idx << (4 * (x & 1))
    return bytes(out)


def preview(data, w=192, h=48, scale=3, pal=None):
    im = Image.new("L", (w, h))
    p = im.load()
    lum = {i: l for l, i in ramp(pal)}
    for y in range(h):
        for x in range(w):
            c = data[y * (w // 2) + x // 2] >> (4 * (x & 1)) & 15
            p[x, y] = lum.get(c, 0)
    return im.resize((w * scale, h * scale), Image.NEAREST)


if __name__ == "__main__":
    if sys.argv[1] == "demo":
        lines = sys.argv[2].split("|")
        for t in lines:
            print(width(t), t)
        preview(page(lines)).save(sys.argv[3])
