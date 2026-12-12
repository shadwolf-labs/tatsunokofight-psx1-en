"""Every text picture (story.all_text_slots) as it is on the disc, on labelled sheets for transcription.
  python -X utf8 tools/pagesheet.py OUTDIR [FIRST_PIECE LAST_PIECE]"""
import os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import story, textpage, pages_extra
out = sys.argv[1]; lo, hi = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 999)
os.makedirs(out, exist_ok=True)
items = []
allp = dict(story.all_text_slots())
for key, (off, w, h, pal) in pages_extra.slots().items():
    allp[key] = dict(off=off, w=w, h=h, pal=pal)
for (n, k), v in sorted(allp.items()):
    if lo <= n <= hi:
        d = open(os.path.join(story.FGT, "%03d.bin" % n), "rb").read()
        raw = d[v["off"]: v["off"] + v["w"] * v["h"] // 2]
        items.append(("%d:%d" % (n, k), textpage.preview(raw, v["w"], v["h"], 2, v["pal"])))
cols = 3 if max(im.width for _, im in items) <= 400 else 2
cw, rh = (400, 112) if cols == 3 else (600, 144)
per = cols * 10
for s in range(0, len(items), per):
    sh = Image.new("L", (cols * cw, 10 * rh), 50)
    dr = ImageDraw.Draw(sh)
    for i, (lab, im) in enumerate(items[s:s + per]):
        x, y = (i % cols) * cw, (i // cols) * rh
        dr.text((x + 2, y), lab, fill=255)
        sh.paste(im, (x + 4, y + 12))
    sh.save(os.path.join(out, "pages%02d.png" % (s // per)))
print(len(items))
