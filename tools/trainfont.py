"""Training mode's character list (1P / 2P columns of names): piece 216 = an 8x8 arrow (bytes 8-39) and a 56x128
4-bit strip (bytes 40-3623, 28 bytes a row) with the 16 fighter names in roster order, one per 8-px row; loaded to
VRAM (960,256). Its colours (CLUT at VRAM 368,372): 0 clear, 1-5 dark greys (shadow), 6-8 dark yellows (edge),
9-12 yellows (12 brightest). The list shows rows 0, 3, 6, 9, 12 (the five heroes).

The English names are drawn with Cabin Condensed Bold (rendered big, scaled to 7 rows + 1 descender row, squeezed
if wider than 56 px), coverage mapped to the yellow ramp, and a grey shadow one pixel down-right, as the Japanese.

  python -X utf8 tools/trainfont.py demo   -> captures/trainfont.png (old / new, x4)
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

PIECE, OFF, W, H, ROW = 216, 40, 56, 128, 8
NAMES = ["Ken the Eagle", "Jun the Swan", "Berg Katse", "Casshan", "Luna", "Braiking Boss", "Polimar", "Teru",
         "Astral Chameleon", "Tekkaman", "Andro Umeda", "Dobrai", "Volter", "Neon", "Karochi", "Rose Leisen"]
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "CabinCondensed-Bold.ttf")
S = 8                        # supersampling


def name_rows(text):
    """8 x 56 array of colour indexes"""
    f = ImageFont.truetype(FONT, 10 * S)
    top = f.getbbox("H")[1]
    base = f.getbbox("H")[3]
    w = int(f.getlength(text)) + S
    im = Image.new("L", (w, (ROW + 2) * S * 2), 0)
    ImageDraw.Draw(im).text((0, -top), text, font=f, fill=255)
    cap = base - top                                       # cap height -> 7 rows
    scale = 7 * S / cap
    h8 = int(round(im.height * scale))
    im = im.resize((max(1, int(w * scale)), h8), Image.LANCZOS)
    ink_w = (np.array(im).max(0) > 20).nonzero()[0]
    iw = (ink_w[-1] + 1) if len(ink_w) else 1
    target = min(W - 1, int(round(iw / S)))                # leave a column for the shadow
    im = im.crop((0, 0, iw, ROW * S)).resize((target, ROW), Image.BOX)
    cov = np.zeros((ROW, W))
    cov[:, :target] = np.array(im) / 255.0
    out = np.zeros((ROW, W), np.uint8)
    ink = cov > 0.12
    lv = np.select([cov > 0.8, cov > 0.6, cov > 0.42, cov > 0.3, cov > 0.2], [12, 11, 10, 8, 7], 6)
    out[ink] = lv[ink]
    sh = np.zeros_like(ink)
    sh[1:, 1:] = ink[:-1, :-1]
    out[sh & ~ink] = 2
    return out


def strip():
    return np.vstack([name_rows(n) for n in NAMES])


def apply(pieces, log):
    d = pieces[PIECE]
    px = strip()
    b = (px[:, 0::2] | (px[:, 1::2] << 4)).astype(np.uint8).tobytes()
    assert len(b) == W * H // 2
    d[OFF:OFF + len(b)] = b
    log("training name list: %d names" % len(NAMES))


def old():
    d = open(os.path.join(paths.ROOT, "work", "fgt", "%03d.bin" % PIECE), "rb").read()
    raw = np.frombuffer(d[OFF:OFF + W * H // 2], np.uint8)
    px = np.empty(W * H, np.uint8)
    px[0::2], px[1::2] = raw & 15, raw >> 4
    return px.reshape(H, W)


def demo():
    clut = [(0, 0, 0), (16, 16, 16), (40, 40, 40), (48, 48, 48), (56, 56, 56), (64, 64, 64), (104, 104, 8),
            (88, 88, 64), (96, 96, 64), (136, 136, 48), (192, 192, 0), (200, 200, 16), (240, 240, 0)] + [(0, 0, 0)] * 3
    pal = np.array(clut, np.uint8)
    a, b = pal[old()], pal[strip()]
    im = Image.fromarray(np.hstack([a, np.zeros((H, 8, 3), np.uint8), b])).resize((W * 8 + 32, H * 4), Image.NEAREST)
    out = os.path.join(paths.ROOT, "captures", "trainfont.png")
    im.save(out)
    print(out)


if __name__ == "__main__":
    demo()
