"""Redraw the story text pages (KANTYO2/T_01..T_03.TIM: prologue, planet page, "IN DEEP SPACE" caption) in English.

Each page is a 4-bit TIM (16 greys, index 0 = transparent black) shown 1:1 on the 640-wide screen. The rows that
are already English (AD.2047 ..., IN DEEP SPACE) are kept as they are; the rest is cleared and the English from
script/en/pictures.tsv is drawn in the same line pitch: white letters (anti-aliased with the page's own greys) with
a 1-pixel dark outline, like the original letters. Same file size, same palette, same place in VRAM.

    python -X utf8 tools/pictext.py preview OUTDIR     PNGs of the pages (2x) to look at
As a library: pages() -> {disc path: new TIM bytes}
"""
import os
import struct
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths  # noqa: E402

ROOT = os.path.dirname(HERE)
FONT = os.path.join(HERE, "fonts", "Roboto-Regular.ttf")   # Apache 2.0 (fonts/LICENSE_ROBOTO.txt)
SIZE = 14           # px: capitals ~10 px like the original Latin letters
PITCH = 13          # line pitch of the original pages
SS = 4              # supersampling for smooth letters
BOLDEN = 1          # stroke at SS scale: Roboto's thin strokes made a little heavier
FLOWPITCH = 15      # line pitch of wrapped paragraphs (more room than the original's 13: descenders)

# Layout per page: rows kept from the original (English already), then blocks: (top row, [script line numbers],
# wrap). A wrapped block flows its lines as one paragraph each, paragraphs separated by GAP rows.
GAP = 4
LAYOUT = {
    "KANTYO2/T_03.TIM": dict(keep=29, blocks=[(33, [3, 4, 5, 6], True)]),
    "KANTYO2/T_02.TIM": dict(keep=13, blocks=[(14, [2], False)]),
    "KANTYO2/T_01.TIM": dict(keep=0, blocks=[(1, [1, 2], False), (40, [3, 4, 5, 6], False), (104, [7], True)]),
}


class Tim:
    def __init__(self, data):
        self.data = bytearray(data)
        assert data[:4] == b"\x10\0\0\0" and data[4] == 8, "4-bit TIM with palette expected"
        self.pal = [struct.unpack_from("<H", data, 20 + 2 * i)[0] for i in range(16)]
        q = 8 + struct.unpack_from("<I", data, 8)[0]
        self.pix = q + 12
        _, self.x, self.y, w, self.h = struct.unpack_from("<I4H", data, q)
        self.w = w * 4

    def get(self, x, y):
        return (self.data[self.pix + y * self.w // 2 + x // 2] >> (4 * (x & 1))) & 15

    def set(self, x, y, v):
        i = self.pix + y * self.w // 2 + x // 2
        s = 4 * (x & 1)
        self.data[i] = (self.data[i] & ~(15 << s) & 0xFF) | (v << s)

    def lum(self, i):
        p = self.pal[i]
        return ((p & 31) + (p >> 5 & 31) + (p >> 10 & 31)) * 255 // 93

    def png(self, scale=2):
        im = Image.new("RGB", (self.w, self.h))
        for y in range(self.h):
            for x in range(self.w):
                p = self.pal[self.get(x, y)]
                im.putpixel((x, y), ((p & 31) * 255 // 31, (p >> 5 & 31) * 255 // 31, (p >> 10 & 31) * 255 // 31))
        return im.resize((self.w * scale, self.h * scale), Image.NEAREST)


def script():
    out = {}
    for ln in open(os.path.join(ROOT, "script", "en", "pictures.tsv"), encoding="utf8"):
        if ln.startswith("#") or not ln.strip():
            continue
        pic, n, _ja, en = ln.rstrip("\n").split("\t")
        out[(pic, int(n))] = en
    return out


def font():
    return ImageFont.truetype(FONT, SIZE * SS)


def width(f, s):
    return (f.getlength(s) + BOLDEN * 2) / SS


def wrap(f, text, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if cur and width(f, t) > maxw:
            lines.append(cur)
            cur = w
        else:
            cur = t
    return lines + [cur]


def draw(tim, top, lines, pitch=PITCH):
    """Draw text lines from row `top` (line boxes of PITCH rows), anti-aliased, with a dark outline."""
    f = font()
    asc = f.getmetrics()[0]
    cap = f.getbbox("H")[1]                 # top of capitals below the ascent line
    h = pitch * len(lines) + 4
    im = Image.new("L", (tim.w * SS, h * SS))
    d = ImageDraw.Draw(im)
    for i, s in enumerate(lines):
        # capitals start 1 row into the line box, as in the original
        d.text((BOLDEN + SS, (i * pitch + 1) * SS - cap), s, fill=255, font=f, stroke_width=BOLDEN, stroke_fill=255)
    a = im.resize((tim.w, h), Image.BOX)
    inks = sorted((tim.lum(i), i) for i in range(1, 16))
    dark = inks[0][1]
    for y in range(h):
        ty = top + y
        if ty >= tim.h:
            assert max(a.getpixel((x, y)) for x in range(tim.w)) < 40, "text runs off the page"
            continue
        for x in range(tim.w):
            v = a.getpixel((x, y))
            if v >= 24:
                tim.set(x, ty, min(inks, key=lambda t: abs(t[0] - v))[1])
            elif any(0 <= x + dx < tim.w and 0 <= y + dy < h and a.getpixel((x + dx, y + dy)) >= 96
                     for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                tim.set(x, ty, dark)
    return top + pitch * len(lines)


def page(name, text):
    tim = Tim(open(os.path.join(paths.DISCDIR, name.replace("/", os.sep)), "rb").read())
    lay = LAYOUT[name]
    for y in range(lay["keep"], tim.h):
        for x in range(tim.w):
            tim.set(x, y, 0)
    f = font()
    for top, nums, flow in lay["blocks"]:
        y = top
        for n in nums:
            lines = wrap(f, text[(name, n)], tim.w - 4) if flow else [text[(name, n)]]
            for s in lines:
                assert width(f, s) + 2 <= tim.w, "too wide: " + s
            if flow:
                y = draw(tim, y, lines, FLOWPITCH) + GAP
            else:
                y = draw(tim, y, lines)
        assert y - (GAP if flow else 0) <= tim.h + 1, "%s: text needs %d rows, page has %d" % (name, y, tim.h)
    return tim


# Hangar END prompt (KISYUSEL/KSY_0.TEX, sheet at +80 = VRAM 896,0, 256x256 4-bit): "Finish the mission ?" ->
# "Leave the mission?" (user, 2026-12-09: it quits to the title; "finish" sounded like carrying on). Made from
# the sheet's own letters: L = F upside down without its middle bar, e/a copied, v drawn in the same style,
# no space before "?" so the line stays inside the original's width (x 5..249).
KSY = "KISYUSEL/KSY_0.TEX"
KSY_SHEET = 80


def ksy_prompt(data):
    data = bytearray(data)
    q = KSY_SHEET + 8 + struct.unpack_from("<I", data, KSY_SHEET + 8)[0]
    size = q + 12 + 128 * 256 - KSY_SHEET
    t = Tim(bytes(data[KSY_SHEET:KSY_SHEET + size]))
    old = [[t.get(x, y) for x in range(256)] for y in range(14)]
    line3 = [[t.get(x, y) for x in range(256)] for y in range(29, 37)]
    for y in range(1, 14):
        for x in range(256):
            t.set(x, y, 0)
    put = lambda x, y, v: t.set(x, y, v) if v else None
    # L: rows 2..12 of F (x 5..16 + its soft bar end at x 20) flipped, middle bar removed
    for y in range(2, 13):
        for i, sx in enumerate(list(range(5, 17)) + [20]):
            v = old[14 - y][sx]
            if sx >= 9 and 5 <= 14 - y <= 9:
                v = 0
            put(5 + i, y, v)
    x = 19
    e = [row[110:125] for row in old[5:13]]
    a = [row[172:187] for row in line3]
    def blit(g, x):
        for dy, row in enumerate(g):
            for dx, v in enumerate(row):
                put(x + dx, 5 + dy, v)
        return x + len(g[0]) + 1
    x = blit(e, x)
    x = blit(a, x)
    # v: two 3-px strokes meeting at the bottom, x-height rows 5..12, anti-aliased with the sheet's greys
    vw = 14
    im = Image.new("L", (vw * SS, 8 * SS))
    ImageDraw.Draw(im).line([(1.6 * SS, 0), (vw * SS / 2, 7.4 * SS), ((vw - 1.6) * SS, 0)], fill=255, width=int(3.1 * SS),
                            joint="curve")
    im = im.resize((vw, 8), Image.BOX)
    inks = sorted((t.lum(i), i) for i in range(1, 16))
    vg = [[0 if im.getpixel((dx, dy)) < 24 else min(inks, key=lambda k: abs(k[0] - im.getpixel((dx, dy))))[1]
           for dx in range(vw)] for dy in range(8)]
    x = blit(vg, x)
    x = blit(e, x)
    # " the mission" (x 84..222 in the original) after a normal word space, then "?" (233..248) 3 px after
    shift = x - 1 + 11 - 84
    for y in range(1, 14):
        for sx in range(84, 223):
            put(sx + shift, y, old[y][sx])
    for y in range(1, 14):
        for sx in range(233, 250):
            put(222 + shift + 3 + (sx - 233), y, old[y][sx])
    assert 222 + shift + 3 + 17 <= 250, "line too wide"
    data[KSY_SHEET:KSY_SHEET + size] = t.data
    return bytes(data)


# Memory-card messages (hangar + title screen): one 256x256 sheet, same pixels in KISYUSEL/KSY_0.TEX +$32898 (VRAM
# 960,0) and GUI/GUI02.TEX +$4F918 (960,256). The programs cut each message as a strip 190 wide from a table of
# 12 (row, height) pairs (KISYUSEL.BIN +$3778, SLPS_003.86 +$35DD8): lines are 8 rows. The English is drawn with
# the 8-px font of the voice subtitles (tools/fonts/small8.bin): white (index 15) with a dark edge (index 14),
# like the original letters. Yes/No sit where はい / ／ / いいえ were (the choice is highlighted by position).
MEMSHEETS = (("KISYUSEL/KSY_0.TEX", 0x32898), ("GUI/GUI02.TEX", 0x4F918))
MEMW = 190
# (top row, script line) for every text line in the sheet; Yes/No rows separately
MEMLINES = [(0, 1), (8, 2), (17, 3), (25, 4), (34, 5), (42, 6), (51, 7), (68, 8), (85, 9), (93, 10), (102, 11),
            (119, 13), (128, 14), (136, 15), (154, 17), (162, 18), (180, 20), (188, 21), (199, 22), (207, 23)]
MEMYESNO = (111, 146, 171)
YESNO = ((1, 30, "Yes"), (32, 46, "/"), (48, 93, "No"))


def small_text(text):
    """-> (width, set of (x, y) ink pixels) in the small 8-px font (rows 0..8, cap top on row 1)."""
    import smallfont
    f = smallfont.data()
    ink, x = set(), 0
    for c in text:
        g = f[(ord(c) - 32) * 10:(ord(c) - 32) * 10 + 10]
        for y in range(9):
            for b in range(8):
                if g[y] & (0x80 >> b):
                    ink.add((x + b, y))
        x += g[9]
    return x, ink


def mem_sheet(t, text):
    for y in range(0, 216):
        for x in range(256):
            t.set(x, y, 0)
    ink = {}
    def put(x0, top, s, x1=None):
        w, pts = small_text(s)
        if x1 is not None:
            x0 = x0 + (x1 - x0 + 1 - w) // 2
        assert x0 + w <= MEMW, "too wide: " + s
        for (x, y) in pts:
            if y < 8:                              # a line is 8 rows: the lowest descender row is dropped
                ink[(x0 + x, top + y)] = top
    for top, n in MEMLINES:
        put(2, top, text[("MEMCARD", n)])
    for top in MEMYESNO:
        for a, b, s in YESNO:
            put(a, top, s, b)
    for (x, y), top in ink.items():
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (x + dx, y + dy)
                if q not in ink and 0 <= q[0] < 256 and top <= q[1] < top + 8:
                    t.set(q[0], q[1], 14)
    for (x, y) in ink:
        t.set(x, y, 15)


def mem_file(name, off, text):
    data = bytearray(open(os.path.join(paths.DISCDIR, name.replace("/", os.sep)), "rb").read())
    size = 8 + struct.unpack_from("<I", data, off + 8)[0] + 12 + 128 * 256
    t = Tim(bytes(data[off:off + size]))
    mem_sheet(t, text)
    data[off:off + size] = t.data
    return bytes(data), t


# Title screen LOAD/SAVE messages (GUI/FE_2.TEX +$1DC88, VRAM 704,256): 16-row strips, one colour (index 1,
# green), no shading. SLPS_003.86 +$35E54 holds per strip (width, x, y): each strip is drawn from u 0 with that
# width, centred on the screen; the English is centred inside it. Strips 4-5 (LOAD OK / SAVE OK) are English
# already. +$1D448 (VRAM 960,8, 256x16, red): "No save data" in the file list.
FE2 = "GUI/FE_2.TEX"
FE2_SHEET, FE2_EMPTY = 0x1DC88, 0x1D448
FE2_W = [184, 172, 232, 84, 84, 208, 208, 208, 184, 184]
FE2_LINES = {1: 0, 2: 1, 3: 2, 6: 5, 7: 6, 8: 7, 9: 8, 10: 9}      # script line -> strip
FE2_SHORT = {3: "Not enough free blocks on the card.", 8: "Memory card not formatted."}   # full lines too wide
FE2_FONT, FE2_SIZE = os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf"), 11


def flat_text(t, x0, y0, w, h, s, ink, center=True):
    """One-colour text (no anti-aliasing) in the box x0..x0+w, rows y0..y0+h; cleared first."""
    f = ImageFont.truetype(FE2_FONT, FE2_SIZE)
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            t.set(x, y, 0)
    tw = int(f.getlength(s)) + 2
    assert tw <= w, "too wide: %s (%d > %d)" % (s, tw, w)
    im = Image.new("L", (w, h))
    cap = f.getbbox("H")[1]
    capt = f.getbbox("H")[3] - cap
    ImageDraw.Draw(im).text(((w - tw) // 2 + 1 if center else 1, (h - capt) // 2 - cap), s, font=f, fill=255)
    for y in range(h):
        for x in range(w):
            if im.getpixel((x, y)) >= 110:
                t.set(x0 + x, y0 + y, ink)


def fe2_file(text):
    data = bytearray(open(os.path.join(paths.DISCDIR, FE2.replace("/", os.sep)), "rb").read())
    out = []
    for off in (FE2_SHEET, FE2_EMPTY):
        size = 8 + struct.unpack_from("<I", data, off + 8)[0] + struct.unpack_from("<I", data, off + 8 + struct.unpack_from("<I", data, off + 8)[0])[0]
        t = Tim(bytes(data[off:off + size]))
        if off == FE2_SHEET:
            for n, k in FE2_LINES.items():
                flat_text(t, 0, 16 * k, FE2_W[k], 16, FE2_SHORT.get(n, text[("FE2", n)]), 1)
        else:
            flat_text(t, 0, 0, 256, 16, text[("FE2", 11)], 1, center=False)
        data[off:off + size] = t.data
        out.append(t)
    return bytes(data), out


# Miho's message on the mission loading screen (CD/TAXING2.TIM, 8-bit 160x64, VRAM 320,0): text box columns
# 57..157, rows 1..45; letters pale green (index 151) with a dark green edge (index 2), on black (index 0).
TAX = "CD/TAXING2.TIM"
TAX_BOX = (57, 1, 158, 46)
TAX_INK, TAX_EDGE, TAX_BG = 151, 2, 0


def taxing2(text):
    data = bytearray(open(os.path.join(paths.DISCDIR, TAX.replace("/", os.sep)), "rb").read())
    q = 8 + struct.unpack_from("<I", data, 8)[0]
    W = 2 * struct.unpack_from("<H", data, q + 8)[0]
    pix = q + 12
    x0, y0, x1, y1 = TAX_BOX
    for y in range(y0, y1):
        for x in range(x0, x1):
            data[pix + y * W + x] = TAX_BG
    f = ImageFont.truetype(FE2_FONT, 10)
    lines = [text[(TAX, n)] for n in (1, 2, 3, 4)]
    im = Image.new("L", (x1 - x0, y1 - y0))
    d = ImageDraw.Draw(im)
    cap = f.getbbox("H")[1]
    for i, s_ in enumerate(lines):       # one letter at a time; where two letters touch ("ti" read as "k" at
        x = 3.0                           # 10 px) the second moves 1 px right
        line = Image.new("L", im.size)
        for c in s_:
            for push in (0, 1, 2):
                g = Image.new("L", im.size)
                ImageDraw.Draw(g).text((round(x) + push, 3 + i * 11 - cap), c, font=f, fill=255)
                gp = {(a, b) for a in range(g.width) for b in range(g.height) if g.getpixel((a, b)) >= 110}
                if c == " " or not any(line.getpixel((a + dx, b)) >= 110 for a, b in gp for dx in (-1, 0)
                                       if 0 <= a + dx < g.width):
                    break
            line.paste(255, mask=g.point(lambda v: 255 if v >= 110 else 0))
            x += f.getlength(c) + push
        assert x + 1 <= x1 - x0, "too wide: %s (%d)" % (s_, x)
        im.paste(255, mask=line)
    ink = {(x, y) for y in range(y1 - y0) for x in range(x1 - x0) if im.getpixel((x, y)) >= 110}
    for (x, y) in ink:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (x + dx, y + dy) not in ink and 0 <= x + dx < x1 - x0 and 0 <= y + dy < y1 - y0:
                    data[pix + (y0 + y + dy) * W + x0 + x + dx] = TAX_EDGE
    for (x, y) in ink:
        data[pix + (y0 + y) * W + x0 + x] = TAX_INK
    return bytes(data)


# Special-move names (CD/SPECIAL.TIM in missions, V/SPECIAL.TIM in the bonus viewer: same name area; V/WAZA.TIM
# is loaded by no program). 256x256 4-bit, names in two columns of strips 128 wide x 12 rows (left: script
# lines 1-13, right 14-25); drawn with the green/orange palettes: index 14 = brightest, 15 = black edge.
SPECIALS = ("CD/SPECIAL.TIM", "V/SPECIAL.TIM")
SP_FONT, SP_SIZE = os.path.join(HERE, "fonts", "CabinCondensed-Bold.ttf"), 12


def special(name, text):
    data = bytearray(open(os.path.join(paths.DISCDIR, name.replace("/", os.sep)), "rb").read())
    t = Tim(bytes(data))
    f = ImageFont.truetype(SP_FONT, SP_SIZE)
    cap = f.getbbox("H")[1]
    for n in range(1, 26):
        col, row = (0, n - 1) if n <= 13 else (128, n - 14)
        s_ = text[("SPECIAL", n)].split(" (")[0]
        y0 = 12 * row
        for y in range(y0, y0 + 12):
            for x in range(col, col + 128):
                t.set(x, y, 0)
        w = f.getlength(s_)
        assert w + 4 <= 128, "too wide: %s (%d)" % (s_, w)
        im = Image.new("L", (128, 12))
        ImageDraw.Draw(im).text((2, 2 - cap), s_, font=f, fill=255)
        ink = {(x, y) for y in range(12) for x in range(128) if im.getpixel((x, y)) >= 120}
        for (x, y) in ink:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if (x + dx, y + dy) not in ink and 0 <= x + dx < 128 and 0 <= y + dy < 12:
                        t.set(col + x + dx, y0 + y + dy, 15)
        for (x, y) in ink:
            t.set(col + x, y0 + y, 14)
    return t


# Key configuration labels (GUI/CNF.TEX +$3A590, VRAM 902,256 = u 24.., 216x120 4-bit, greys: 1 brightest,
# 15 = dark edge). Each label is cut from a 12-row cell (u, v, width: read from the screen's sprites, the rest from
# the gaps); the English is centred in its cell. (script line: sheet x, row, width)
CNF = "GUI/CNF.TEX"
CNF_SHEET = 0x3A590
CNF_CELLS = {1: (0, 0, 88), 9: (88, 0, 88), 2: (0, 12, 88), 10: (88, 12, 88), 3: (0, 24, 44), 5: (48, 24, 44),
             7: (96, 24, 64), 4: (0, 36, 44), 6: (48, 36, 44), 8: (96, 36, 64), 11: (0, 48, 108),
             12: (112, 48, 104), 13: (0, 60, 64), 14: (96, 60, 108), 15: (0, 72, 168), 16: (0, 84, 44),
             18: (48, 84, 64), 20: (112, 84, 64), 17: (0, 96, 44), 19: (48, 96, 64), 21: (112, 96, 44),
             22: (0, 108, 108)}
CNF_SHORT = {3: "Accel.", 4: "Decel."}          # 44-px cells
CNF_FONT, CNF_SIZE = SP_FONT, 13


def aa_cell(t, x0, y0, w, h, s_, size, font_path, edge, center=True):
    """Anti-aliased white text (the picture's own greys) with a dark edge, in a cleared cell."""
    f = ImageFont.truetype(font_path, size * SS)
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            t.set(x, y, 0)
    tw = f.getlength(s_) / SS
    assert tw + 2 <= w, "too wide: %s (%d > %d)" % (s_, tw + 2, w)
    cap = f.getbbox("H")[1]
    capt = (f.getbbox("H")[3] - cap) / SS
    im = Image.new("L", (w * SS, h * SS))
    x = ((w - tw) / 2 if center else 1) * SS
    ImageDraw.Draw(im).text((x, (h - capt) / 2 * SS - cap), s_, font=f, fill=255)
    a = im.resize((w, h), Image.BOX)
    inks = sorted((t.lum(i), i) for i in range(1, 16) if i != edge)
    for y in range(h):
        for x in range(w):
            v = a.getpixel((x, y))
            if v >= 40:
                t.set(x0 + x, y0 + y, min(inks, key=lambda k: abs(k[0] - v))[1])
            elif any(0 <= x + dx < w and 0 <= y + dy < h and a.getpixel((x + dx, y + dy)) >= 110
                     for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                t.set(x0 + x, y0 + y, edge)


def cnf_keys(data, text):
    data = bytearray(data)
    size = 8 + struct.unpack_from("<I", data, CNF_SHEET + 8)[0] + 12 + 108 * 120
    t = Tim(bytes(data[CNF_SHEET:CNF_SHEET + size]))
    for y in range(t.h):                     # the sheet holds only these labels
        for x in range(t.w):
            t.set(x, y, 0)
    for n, (x, y, w) in CNF_CELLS.items():
        aa_cell(t, x, y, w, 12, CNF_SHORT.get(n, text[("CNF", n)]), CNF_SIZE, CNF_FONT, 15)
    data[CNF_SHEET:CNF_SHEET + size] = t.data
    return bytes(data), t


# Analog-stick calibration (GUI/CNF.TEX +$44B10, 256x256 4-bit, CONFIG > CALIB with an analog joystick only).
# Each screen line is a row of 16-px strips cut from the sheet (u, v, width), read from the screen:
#   steps 1/2 line 1: (0,128,256) (0,144,64) + (0,16,256) step 1 / (0,32,256) step 2       at x 32
#   step 3 line 1:    (0,48,256) (0,64,96)                                                    at x 144
#   step 3 line 2:    (128,128,128) (0,144,64) (128,80,128) (192,64,64)                        at x 128
#   all, last line:   (0,96,256) (0,112,128)                                                  at x 128
# Shared pieces: so "Move all the sticks" sits right-aligned in (128..256,128)+(0..64,144) and the piece
# (0..128,128) stays empty; each other piece starts at its left edge.  White 15 with dark edge 8 as the original.
CAL = CNF
CAL_SHEET = 0x44B10
CAL_FONT, CAL_SIZE = FONT, 20      # drawn 32 rows tall, squashed to 16: the screen's pixels are tall (640x240)


def calib(data, text):
    data = bytearray(data)
    size = 8 + struct.unpack_from("<I", data, CAL_SHEET + 8)[0] + 12 + 128 * 256
    t = Tim(bytes(data[CAL_SHEET:CAL_SHEET + size]))
    cols = [any(t.get(x, 96 + y) for y in range(16)) for x in range(64)]
    c0 = cols.index(True)
    c1 = cols.index(False, c0)                          # the red circle = first run of inked columns
    circle = {(x - c0, y): t.get(x, 96 + y) for y in range(16) for x in range(c0, c1) if t.get(x, 96 + y)}
    cw = max(x for x, _ in circle) + 1
    for y in list(range(0, 160)) + list(range(240, 256)):
        for x in range(256):
            t.set(x, y, 0)
    f = ImageFont.truetype(CAL_FONT, CAL_SIZE * SS)
    cap = f.getbbox("H")
    top = (32 - (cap[3] - cap[1]) / SS) / 2 - 3        # cap line (in the 32-row drawing); room for descenders

    def put(pieces, s_, x=0, right=False, extra=None):
        """Draw s_ across a run of pieces [(u, v, w)] laid side by side; returns the run's image width."""
        W = sum(w for _, _, w in pieces)
        tw = f.getlength(s_) / SS + (extra[1] if extra else 0)
        assert tw + 2 <= W, "too wide: %s (%d > %d)" % (s_, tw + 2, W)
        x0 = W - tw - 1 if right else x
        im = Image.new("L", (W * SS, 32 * SS))
        d = ImageDraw.Draw(im)
        if extra:          # (split index, gap) - room for the red circle
            a, b = s_[:extra[0]], s_[extra[0]:]
            d.text((x0 * SS, top * SS - cap[1]), a, font=f, fill=255)
            cx = x0 + f.getlength(a) / SS + 1
            d.text(((cx + extra[1]) * SS, top * SS - cap[1]), b, font=f, fill=255)
        else:
            d.text((x0 * SS, top * SS - cap[1]), s_, font=f, fill=255)
        a = im.resize((W, 16), Image.BOX)              # half height
        ink = {(x, y) for y in range(16) for x in range(W) if a.getpixel((x, y)) >= 100}
        px = {}
        for (x, y) in ink:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if 0 <= x + dx < W and 0 <= y + dy < 16:
                        px[(x + dx, y + dy)] = 8
        for p in ink:
            px[p] = 15
        if extra:
            for (x, y), i in circle.items():
                px[(int(round(cx)) + x, y)] = i
        o = 0
        for (u, v, w) in pieces:
            for (x, y), i in px.items():
                if o <= x < o + w:
                    t.set(u + x - o, v + y, i)
            o += w
        return W

    tx = lambda n: text[("CALIB", n)]
    put([(128, 128, 128), (0, 144, 64)], tx(1).split(" to the")[0], right=True)       # "Move all the sticks"
    put([(0, 16, 256)], tx(1)[len("Move all the sticks "):], x=3)                      # "to the center, then"
    put([(0, 32, 256)], tx(2)[len("Move all the sticks "):], x=3)                      # "up, down, left and right, then"
    put([(0, 48, 256), (0, 64, 96)], tx(4), x=2)
    put([(128, 80, 128)], tx(5)[len("Move all the sticks "):], x=3)                    # "slightly, then"
    s3 = tx(3)                                                                          # "press the ○ button."
    put([(0, 96, 256), (0, 112, 128)], s3.replace("○ ", ""), x=2, extra=(s3.index("○"), cw + 4))
    put([(0, 0, 256)], tx(6), right=True)
    put([(0, 80, 128)], tx(7), x=2)
    put([(0, 240, 256)], tx(8), x=2)
    data[CAL_SHEET:CAL_SHEET + size] = t.data
    return bytes(data), t


def calib_screens(t):
    """Mock-ups of the three steps as the game puts the pieces together (for the preview)."""
    im = t.png(1).convert("RGB")
    L1 = [[(0, 128, 256), (0, 144, 64), (0, 16, 256)], [(0, 128, 256), (0, 144, 64), (0, 32, 256)]]
    out = Image.new("RGB", (640, 3 * 90), (40, 40, 60))
    last = [(0, 96, 256), (0, 112, 128)]
    steps = [[(32, 12, L1[0]), (128, 60, last)], [(32, 12, L1[1]), (128, 60, last)],
             [(144, 12, [(0, 48, 256), (0, 64, 96)]),
              (128, 36, [(128, 128, 128), (0, 144, 64), (128, 80, 128), (192, 64, 64)]), (128, 60, last)]]
    for k, lines in enumerate(steps):
        for (x, y, pieces) in lines:
            for (u, v, w) in pieces:
                piece = im.crop((u, v, u + w, v + 16))
                mask = Image.eval(t.png(1).crop((u, v, u + w, v + 16)).convert("L"), lambda q: 255 if q else 0)
                out.paste(piece, (x, k * 90 + y), mask)
                x += w
    return out


# Title screen (EXPO/TITLE2.TIM: 8-bit 640x240, the logo between black bars; loaded by SLPS_003.86): our credit
# in the bottom black bar, white with grey edges from the picture's own neutral greys; drawn twice as tall and
# squeezed to half height (640x240: tall pixels). Same file size.
TITLE = "EXPO/TITLE2.TIM"
CREDIT = "Translation by shadwolf-labs"
CREDIT_FONT, CREDIT_SIZE, CREDIT_Y = FONT, 15, 219      # CREDIT_Y = top row of the text area (12 rows)


def title_credit():
    data = bytearray(open(os.path.join(paths.DISCDIR, TITLE.replace("/", os.sep)), "rb").read())
    q = 8 + struct.unpack_from("<I", data, 8)[0]
    pal = struct.unpack_from("<256H", data, 20)
    W = 2 * struct.unpack_from("<H", data, q + 8)[0]
    pix = q + 12
    grey = {}
    for i, c in enumerate(pal):
        r, g, b = c & 31, (c >> 5) & 31, (c >> 10) & 31
        if i and r == g == b:
            grey.setdefault(r * 255 // 31, i)
    levels = sorted(grey.items())
    H = 12
    assert not any(data[pix + y * W:pix + (y + 1) * W].strip(b"\0") for y in range(CREDIT_Y - 1, CREDIT_Y + H + 1))
    f = ImageFont.truetype(CREDIT_FONT, CREDIT_SIZE * SS)
    tw = f.getlength(CREDIT) / SS
    im = Image.new("L", (W * SS, 2 * H * SS))
    cap = f.getbbox("H")
    ImageDraw.Draw(im).text(((W - tw) / 2 * SS, (2 * H * SS - (cap[3] - cap[1])) / 2 - cap[1] - 2 * SS), CREDIT,
                            font=f, fill=235)
    a = im.resize((W, H), Image.BOX)
    for y in range(H):
        for x in range(W):
            v = a.getpixel((x, y))
            if v >= 40:
                data[pix + (CREDIT_Y + y) * W + x] = min(levels, key=lambda k: abs(k[0] - v))[1]
    return bytes(data)


def title_png(data):
    q = 8 + struct.unpack_from("<I", data, 8)[0]
    pal = struct.unpack_from("<256H", data, 20)
    W = 2 * struct.unpack_from("<H", data, q + 8)[0]
    im = Image.new("RGB", (W, 240))
    px = data[q + 12:]
    im.putdata([((pal[i] & 31) << 3, ((pal[i] >> 5) & 31) << 3, ((pal[i] >> 10) & 31) << 3) for i in px[:W * 240]])
    return im.resize((W, 480))


def pages():
    text = script()
    out = {name: bytes(page(name, text).data) for name in LAYOUT}
    for name, off in MEMSHEETS:
        if name == KSY:
            continue
        out[name] = mem_file(name, off, text)[0]
    # KSY_0.TEX holds both the END prompt and a memory-card sheet
    k = bytearray(ksy_prompt(open(os.path.join(paths.DISCDIR, KSY.replace("/", os.sep)), "rb").read()))
    off = dict(MEMSHEETS)[KSY]
    size = 8 + struct.unpack_from("<I", k, off + 8)[0] + 12 + 128 * 256
    t = Tim(bytes(k[off:off + size]))
    mem_sheet(t, text)
    k[off:off + size] = t.data
    out[KSY] = bytes(k)
    out[FE2] = fe2_file(text)[0]
    out[TAX] = taxing2(text)
    for name in SPECIALS:
        out[name] = bytes(special(name, text).data)
    out[TITLE] = title_credit()
    out[CNF] = calib(cnf_keys(open(os.path.join(paths.DISCDIR, CNF.replace("/", os.sep)), "rb").read(), text)[0],
                     text)[0]
    return out


def main():
    a = sys.argv[1:]
    if a and a[0] == "preview":
        out = a[1]
        os.makedirs(out, exist_ok=True)
        text = script()
        for name in LAYOUT:
            t = page(name, text)
            assert len(t.data) == os.path.getsize(os.path.join(paths.DISCDIR, name.replace("/", os.sep)))
            t.png().save(os.path.join(out, name.replace("/", "_") + ".png"))
            print(name, "ok")
        k = ksy_prompt(open(os.path.join(paths.DISCDIR, KSY.replace("/", os.sep)), "rb").read())
        q = KSY_SHEET + 8 + struct.unpack_from("<I", k, KSY_SHEET + 8)[0]
        t = Tim(k[KSY_SHEET:q + 12 + 128 * 256])
        t.png(4).crop((0, 0, 1024, 60)).save(os.path.join(out, "KSY_prompt.png"))
        print(KSY, "ok")
        _, t = mem_file("GUI/GUI02.TEX", 0x4F918, text)
        t.png(3).crop((0, 0, 600, 650)).save(os.path.join(out, "MEMCARD.png"))
        print("memory-card sheet ok")
        _, (a, b) = fe2_file(text)
        a.png(2).crop((0, 0, 512, 400)).save(os.path.join(out, "FE2.png"))
        b.png(2).save(os.path.join(out, "FE2_empty.png"))
        print("title-screen sheets ok")
        d = taxing2(text)
        q = 8 + struct.unpack_from("<I", d, 8)[0]
        pal = [struct.unpack_from("<H", d, 20 + 2 * i)[0] for i in range(256)]
        im = Image.new("RGB", (160, 64))
        for y in range(64):
            for x in range(160):
                c = pal[d[q + 12 + y * 160 + x]]
                im.putpixel((x, y), ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8))
        im.resize((640, 256), Image.NEAREST).save(os.path.join(out, "TAXING2.png"))
        print("loading message ok")
        t = special("CD/SPECIAL.TIM", text)
        im = Image.new("RGB", (256, 160))
        for y in range(160):
            for x in range(256):
                c = struct.unpack_from("<H", t.data, 20 + 2 * (16 + t.get(x, y)))[0] if t.get(x, y) else 0
                im.putpixel((x, y), ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8))
        im.resize((768, 480), Image.NEAREST).save(os.path.join(out, "SPECIAL.png"))
        print("special moves ok")
        _, t = cnf_keys(open(os.path.join(paths.DISCDIR, CNF.replace("/", os.sep)), "rb").read(), text)
        t.png(3).save(os.path.join(out, "CNF.png"))
        print("key config ok")
        _, t = calib(open(os.path.join(paths.DISCDIR, CNF.replace("/", os.sep)), "rb").read(), text)
        t.png(3).save(os.path.join(out, "CALIB.png"))
        calib_screens(t).resize((1280, 540), Image.NEAREST).save(os.path.join(out, "CALIB_screens.png"))
        print("calibration ok")
        title_png(title_credit()).save(os.path.join(out, "TITLE2.png"))
        print("title credit ok")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
