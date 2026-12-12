"""Release: build the translated disc (no test options), make an xdelta (VCDIFF) patch of Track 1 against the
Redump dump, check it by applying it to the original, and write work/release/.

  python -X utf8 tools/release.py VERSION

Track 1 (MODE2/2352 data) is the only track that changes; Track 2 (audio) is copied unchanged (checked here).
Every FGT0.BIN piece keeps its position and size, so the disc does not grow. Patch format: tools/vcdiff.py
(from Cosmowarrior Zero; xdelta3-compatible, so xdelta3 / Delta Patcher / Rom Patcher JS refuse a wrong source).
"""
import hashlib
import os
import shutil
import subprocess
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

SECTOR = 2352
WSEC = 16
NAME = "Tatsunoko Fight (Japan) (Track 1)"
# Redump PlayStation DAT (libretro-database, checked 2026-12-12): size, crc32, md5, sha1
REDUMP = (508678800, "935CAF67", "69577b0318ab9b61c6a1954b1300b095", "5a1ddffe9838d932e13fbb447db223c62a494d55")
TRACK2_SHA1 = "bd1fde88c2b79e3cf8821c969373460d51f3155a"


def sums(b):
    return len(b), "%08X" % zlib.crc32(b), hashlib.md5(b).hexdigest(), hashlib.sha1(b).hexdigest()


def make(src, tgt):
    import vcdiff
    out = bytearray(b"\xd6\xc3\xc4\x00\x00")
    nsec = len(tgt) // SECTOR
    for t0 in range(0, nsec, WSEC):
        n = min(WSEC, nsec - t0)
        out += vcdiff.window(src[t0 * SECTOR:(t0 + n) * SECTOR], tgt[t0 * SECTOR:(t0 + n) * SECTOR], t0 * SECTOR)
    return bytes(out)


def main():
    import vcdiff
    version = sys.argv[1]
    src = open(paths.BIN, "rb").read()
    assert sums(src) == REDUMP, "not the Redump dump"
    name = "release_" + version
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(paths.ROOT, "tools", "build.py"), name], check=True)
    d = os.path.join(paths.ROOT, "test_" + name)
    files = os.listdir(d)
    t1 = [f for f in files if f.endswith("(Track 1).bin")][0]
    t2 = [f for f in files if f.endswith("(Track 2).bin")][0]
    assert hashlib.sha1(open(os.path.join(d, t2), "rb").read()).hexdigest() == TRACK2_SHA1, "Track 2 changed"
    tgt = open(os.path.join(d, t1), "rb").read()
    assert len(tgt) == len(src)
    out = os.path.join(paths.ROOT, "work", "release")
    os.makedirs(out, exist_ok=True)
    print("translated Track 1: size %d, crc32 %s, md5 %s, sha1 %s" % sums(tgt))
    patch = make(src, tgt)
    assert vcdiff.apply(src, patch) == tgt, "patch does not reproduce the disc"
    pname = "Tatsunoko.Fight.Japan.Track.1.English.%s.xdelta" % version   # GitHub asset name
    open(os.path.join(out, pname), "wb").write(patch)
    print("patch %s: %.1f MB; applied to the Redump dump it gives the translated disc" % (pname, len(patch) / 1e6))
    shutil.copyfile(os.path.join(d, t1), os.path.join(out, "check_patched.bin"))   # for patcher tests
    shutil.rmtree(d)


if __name__ == "__main__":
    main()
