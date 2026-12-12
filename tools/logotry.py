"""Preview script/en/logos.tsv rows: every picture whose name starts with PREFIX, before and after (x3).
  python -X utf8 tools/logotry.py OUT.png [TSV] PREFIX [PREFIX...]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import logo, build

args = sys.argv[2:]
tsv = "logos.tsv"
if args and args[0].endswith(".tsv"):
    tsv = os.path.basename(args.pop(0))
pre = tuple(args) or ("",)
pieces = build.Pieces()
idx = logo.index()
order, before = [], {}
for r in build.read_tsv(tsv):
    if r[0].startswith("SPR:") or not r[0].startswith(pre):
        continue
    e = idx[r[0]]
    if r[0] not in before:
        before[r[0]] = logo.Pic(pieces[e["piece"]], e).image(3)
        order.append(r[0])
    p = logo.Pic(pieces[e["piece"]], e)
    logo.restyle(p, r[1], r[2] if len(r) > 2 else "")
    p.store()
ims = []
for n in order:
    e = idx[n]
    a, b = before[n], logo.Pic(pieces[e["piece"]], e).image(3)
    ims += [a, b]
W = max(i.width for i in ims)
s = Image.new("RGB", (W, sum(i.height + 4 for i in ims)), (255, 255, 255))
y = 0
for k, i in enumerate(ims):
    s.paste(i, (0, y))
    y += i.height + (4 if k % 2 == 0 else 12)
s.save(sys.argv[1])
print(len(order), "pictures")
