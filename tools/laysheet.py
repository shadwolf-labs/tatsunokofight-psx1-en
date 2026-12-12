"""Labelled sheet of rendered layout pictures (work/layout) for some pieces.
  python -X utf8 tools/laysheet.py OUT.png PIECE [PIECE...]   (PIECE may be a range 236-251)"""
import os, sys, glob
from PIL import Image, ImageDraw
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "work", "layout")
ps = []
for a in sys.argv[2:]:
    lo, hi = (a.split("-") + [a])[:2]
    ps += range(int(lo), int(hi) + 1)
ims = []
for p in ps:
    for f in sorted(glob.glob(os.path.join(L, "*_%03d_*.png" % p))):
        ims.append((os.path.basename(f)[:-4], Image.open(f).convert("RGB")))
W = 1400
x = y = rowh = 0
pos = []
for lab, im in ims:
    if x + im.width > W:
        x, y, rowh = 0, y + rowh + 14, 0
    pos.append((lab, im, x, y))
    x += im.width + 6
    rowh = max(rowh, im.height)
sh = Image.new("RGB", (W, y + rowh + 14), (60, 0, 60))
dr = ImageDraw.Draw(sh)
for lab, im, x, y in pos:
    dr.text((x, y), lab, fill=(255, 255, 0))
    sh.paste(im, (x, y + 12))
sh.save(sys.argv[1])
print(len(ims), sh.size)
