"""Show a part of a video-memory dump (.vram, 1024x512 16-bit) as 4- or 8-bit pixels (grey levels, or a palette
taken from VRAM at CLUT_X,CLUT_Y).
  python -X utf8 tools/vrmview.py DUMP.vram X Y W H BPP OUT.png [CLUT_X CLUT_Y] [--scale N]
X and W in 16-bit VRAM units (a 4-bit area of W units is 4*W pixels wide)."""
import struct, sys
from PIL import Image
a = sys.argv[1:]
scale = 1
if "--scale" in a:
    i = a.index("--scale"); scale = int(a[i + 1]); del a[i:i + 2]
v = open(a[0], "rb").read()
x, y, w, h, bpp = map(int, a[1:6]); out = a[6]
word = lambda X, Y: struct.unpack_from("<H", v, (Y * 1024 + X) * 2)[0]
pal = None
if len(a) > 8:
    cx, cy = int(a[7]), int(a[8])
    pal = []
    for i in range(16 if bpp == 4 else 256):
        c = word(cx + i, cy)
        pal.append(((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3))
per = 4 if bpp == 4 else 2
im = Image.new("RGB", (w * per, h))
px = im.load()
for j in range(h):
    for i in range(w):
        c = word(x + i, y + j)
        for k in range(per):
            n = (c >> (k * bpp)) & ((1 << bpp) - 1)
            px[i * per + k, j] = pal[n] if pal else ((n * 17,) * 3 if bpp == 4 else (n,) * 3)
if scale > 1:
    im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
im.save(out)
