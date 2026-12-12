"""Voice-subtitle drawing check in DuckStation (no controller input there yet): boot a test disc, wait until the
title screen, then make our code believe a voice clip just started (CUR = that clip's subtitle list, START = now)
and take window screenshots. Checks the drawing hook (DrawOTag + LoadImage into the frame) on DuckStation's GPU.

    python -X utf8 tools/ds_voicetest.py DISC.cue OUTDIR [ID] [WAIT_SECONDS]
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ds_gdb
import voicesubs
from mipsasm import assemble


def symbols():
    e = bytearray(open(os.path.join(voicesubs.paths.ROOT, "work", "disc", "SLPS_029.39"), "rb").read())
    voicesubs.build(e)
    ext = {k: 0 for k in ("GMAP", "FONT", "L0", "L1", "L2", "L3")}
    ext.update(NIDS=voicesubs.NIDS, PLAYER=voicesubs.PLAYER, DRAWOTAG=voicesubs.DRAWOTAG,
               LOADIMAGE=voicesubs.LOADIMAGE, VCOUNT=voicesubs.VCOUNT, BUFA=0, BUFB=0,
               BOTTOM=0, LH=voicesubs.LH)
    _, sym = assemble(voicesubs.ASM, voicesubs.BLOB, ext)
    return sym


def main():
    disc, out = sys.argv[1], sys.argv[2]
    vid = int(sys.argv[3]) if len(sys.argv) > 3 else 70
    wait = float(sys.argv[4]) if len(sys.argv) > 4 else 150
    sym = symbols()
    os.makedirs(out, exist_ok=True)
    with ds_gdb.Session(disc=disc) as g:
        g.cont(wait)
        g.shot(os.path.join(out, "before.png"))
        lst = struct.unpack("<I", g.read(sym["TABLE"] + 4 * vid, 4))[0]
        now = struct.unpack("<I", g.read(voicesubs.VCOUNT, 4))[0]
        print("id %d list %08x vsync %d" % (vid, lst, now))
        g.write(sym["CUR"], struct.pack("<I", lst))
        g.write(sym["START"], struct.pack("<I", now))
        g.write(sym["SEG"], struct.pack("<I", 0))
        for t in (1, 3, 3):
            g.cont(t)
            g.shot(os.path.join(out, "t%d.png" % int(t * 10)))
            g.shot(os.path.join(out, "after%s.png" % len(os.listdir(out))))
        print("shots in", out)


if __name__ == "__main__":
    main()
