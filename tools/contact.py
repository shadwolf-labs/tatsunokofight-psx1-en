"""Contact sheet of screenshots: python -X utf8 tools/contact.py DIR [PATTERN] [COLS] -> DIR/sheet.png"""
import glob, os, sys
from PIL import Image, ImageDraw
d = sys.argv[1]; pat = sys.argv[2] if len(sys.argv) > 2 else "s*.png"; cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6
fs = sorted(f for f in glob.glob(os.path.join(d, pat)) if not f.endswith("sheet.png"))
W, H = 320, 240
sheet = Image.new("RGB", (W * cols, (H + 12) * ((len(fs) + cols - 1) // cols)))
for i, f in enumerate(fs):
    im = Image.open(f).convert("RGB").resize((W, H))
    x, y = (i % cols) * W, (i // cols) * (H + 12)
    sheet.paste(im, (x, y + 12)); ImageDraw.Draw(sheet).text((x + 2, y), os.path.basename(f)[:-4], fill="white")
sheet.save(os.path.join(d, "sheet.png"))
