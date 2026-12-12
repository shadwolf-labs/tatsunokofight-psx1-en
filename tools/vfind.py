"""Find where a block of video memory comes from: take rows of a VRAM area and search disc files for them.
  python -X utf8 -I tools/vfind.py DUMP.vram X Y W H   (16-bit units) -> files + offsets that hold the first row
  that isn't flat."""
import glob, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
v = open(sys.argv[1], "rb").read()
x, y, w, h = map(int, sys.argv[2:6])
rows = [v[((y + j) * 1024 + x) * 2:((y + j) * 1024 + x + w) * 2] for j in range(h)]
files = glob.glob(os.path.join(paths.ROOT, "work", "fgt", "*.bin")) + [os.path.join(paths.DISCDIR, "SLPS_029.39")]
datas = {f: open(f, "rb").read() for f in files}
done = 0
for j, r in enumerate(rows):
    if len(set(r)) < 6:
        continue
    for f, d in datas.items():
        i = d.find(r)
        while i >= 0:
            # row stride guess: find next row
            nxt = rows[j + 1] if j + 1 < len(rows) else None
            st = d.find(nxt, i) - i if nxt and len(set(nxt)) > 3 else -1
            print(f"row {y + j}: {os.path.basename(f)} +{i:#x} (next row at +{st:#x})" if st > 0 else f"row {y + j}: {os.path.basename(f)} +{i:#x}")
            i = d.find(r, i + 1)
    done += 1
    if done >= 3:
        break
