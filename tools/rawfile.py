"""Copy files out of the disc image as whole raw 2352-byte sectors (for XA audio / STR movies, whose sectors
the ISO extract in tools/disc.py does not keep intact; this disc's directory has no XA flags).

  python -I tools/rawfile.py OUTDIR DISC_PATH...     e.g. X/C1.STR EM/BIO.STR   (VFX_VER=rev1: Rev 1 image)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
from disc import Disc, SECTOR


def main():
    out, names = sys.argv[1], sys.argv[2:]
    os.makedirs(out, exist_ok=True)
    d = Disc(paths.BIN)
    recs = {n.split(";")[0].lstrip("/").upper(): (lba, size) for n, lba, size, isdir, xa in d.walk() if not isdir}
    for n in names:
        lba, size = recs[n.replace("\\", "/").lstrip("/").upper()]
        d.f.seek(lba * SECTOR)
        dst = os.path.join(out, os.path.basename(n))
        with open(dst, "wb") as o:
            o.write(d.f.read(((size + 2047) // 2048) * SECTOR))
        print(dst, (size + 2047) // 2048, "sectors")


if __name__ == "__main__":
    main()
