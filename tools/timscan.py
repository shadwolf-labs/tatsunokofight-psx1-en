"""Find every TIM picture in every disc file (nested packs included: raw scan at 4-byte steps, validated).

  python tools/timscan.py            -> work/tims/index.json + work/tims/sheet_NNN.png (contact sheets, labelled)
Skips movies/XA/CD audio. Each picture is drawn with its first palette row (8-bit/4-bit) or as is (16-bit).
"""
import json
import os
import struct
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

OUT = os.path.join(paths.ROOT, "work", "tims")


def tims(d):
    i = 0
    n = len(d)
    while True:
        i = d.find(b"\x10\x00\x00\x00", i)
        if i < 0 or i + 20 > n:
            return
        if i % 4 == 0:
            fl = struct.unpack_from("<I", d, i + 4)[0]
            if fl in (0, 1, 2, 3, 8, 9):
                q = i + 8
                ok = True
                clut = None
                if fl & 8:
                    cl, cx, cy, cw, ch = struct.unpack_from("<I4H", d, q)
                    if not (12 < cl < 0x20000 and cl == 12 + cw * ch * 2 and 0 < cw <= 256 and 0 < ch <= 512 and q + cl <= n):
                        ok = False
                    else:
                        clut = struct.unpack_from(f"<{cw * ch}H", d, q + 12)
                        q += cl
                if ok and q + 12 <= n:
                    bl, x, y, w, h = struct.unpack_from("<I4H", d, q)
                    if bl == 12 + w * h * 2 and 0 < w <= 1024 and 0 < h <= 512 and x < 1024 and y < 512 and q + bl <= n \
                            and w * h <= 300000:
                        yield i, fl, clut, (x, y, w, h), d[q + 12:q + bl], q + bl - i
                        i = q + bl
                        continue
        i += 4


def image(fl, clut, w, h, px):
    rgb = lambda c: ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8)
    bpp = fl & 3
    if bpp == 0:
        W = w * 4
        pal = [rgb(c) for c in clut[:16]] if clut else [(v * 17,) * 3 for v in range(16)]
        data = [pal[(px[r * w * 2 + k // 2] >> (4 * (k & 1))) & 15] for r in range(h) for k in range(W)]
    elif bpp == 1:
        W = w * 2
        pal = [rgb(c) for c in clut[:256]] if clut else [(v,) * 3 for v in range(256)]
        pal += [(0, 0, 0)] * (256 - len(pal))
        data = [pal[px[r * W + k]] for r in range(h) for k in range(W)]
    elif bpp == 2:
        W = w
        data = [rgb(struct.unpack_from("<H", px, 2 * (r * w + k))[0]) for r in range(h) for k in range(W)]
    else:
        W = w * 2 // 3
        data = [tuple(px[(r * w * 2) + 3 * k:(r * w * 2) + 3 * k + 3]) for r in range(h) for k in range(W)]
    im = Image.new("RGB", (W, h))
    im.putdata(data)
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    index = []
    for root, _, names in os.walk(paths.DISCDIR):
        for nm in sorted(names):
            if nm.upper().endswith((".STR", ".XA", ".DA")):
                continue
            p = os.path.join(root, nm)
            rel = os.path.relpath(p, paths.DISCDIR).replace(os.sep, "/")
            d = open(p, "rb").read()
            for off, fl, clut, (x, y, w, h), px, ln in tims(d):
                index.append({"file": rel, "off": off, "bpp": [4, 8, 16, 24][fl & 3], "vram": [x, y], "w": w, "h": h,
                              "px": px, "fl": fl, "clut": clut})
    print(len(index), "pictures")
    # contact sheets: 1600 px wide, each picture scaled to max 300x240, labelled
    sheet, x, y, rowh, k = None, 0, 0, 0, 0
    meta = []
    def flush():
        nonlocal sheet
        if sheet:
            sheet.save(os.path.join(OUT, f"sheet_{k:03d}.png"))
    for n, t in enumerate(index):
        im = image(t["fl"], t["clut"], t["w"], t["h"], t["px"])
        im.thumbnail((300, 240))
        lab = f"{n} {t['file']} {t['off']:x}"
        if sheet is None or x + im.width > 1600:
            x, y = 0, y + rowh + 14
            rowh = 0
        if sheet is None or y + im.height + 14 > 1200:
            flush()
            if sheet is not None:
                k += 1
            sheet = Image.new("RGB", (1600, 1200), (60, 0, 60))
            x, y, rowh = 0, 0, 0
        sheet.paste(im, (x, y + 12))
        ImageDraw.Draw(sheet).text((x + 1, y), lab, fill=(255, 255, 0))
        meta.append({k2: t[k2] for k2 in ("file", "off", "bpp", "vram", "w", "h")} | {"sheet": k, "n": n})
        x += max(im.width, len(lab) * 6) + 6
        rowh = max(rowh, im.height)
    flush()
    json.dump(meta, open(os.path.join(OUT, "index.json"), "w"), indent=0)
    print(k + 1, "sheets")


if __name__ == "__main__":
    main()
