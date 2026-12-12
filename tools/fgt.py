"""FGT0.BIN archive (index FGT0.IDX: 384 x (sector, bytes), 2048-byte sectors).

Usage: python -X utf8 -I tools/fgt.py split   -> work/fgt/NNN.bin + work/fgt/index.tsv
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

OUT = os.path.join(paths.ROOT, "work", "fgt")


def entries():
    d = open(os.path.join(paths.DISCDIR, "FGT0.IDX"), "rb").read()
    w = struct.unpack("<%dI" % (len(d) // 4), d)
    return [(w[i], w[i + 1]) for i in range(0, len(w), 2)]


def split():
    os.makedirs(OUT, exist_ok=True)
    data = open(os.path.join(paths.DISCDIR, "FGT0.BIN"), "rb").read()
    with open(os.path.join(OUT, "index.tsv"), "w") as idx:
        for n, (sec, size) in enumerate(entries()):
            if size == 0 and sec == 0 and n:
                continue
            blob = data[sec * 2048: sec * 2048 + size]
            open(os.path.join(OUT, "%03d.bin" % n), "wb").write(blob)
            idx.write("%03d\t%d\t%d\t%s\n" % (n, sec, size, blob[:8].hex()))


if __name__ == "__main__":
    {"split": split}[sys.argv[1]]()
