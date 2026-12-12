"""Check a test disc in DuckStation: power on, new game (same presses as tools/redux/plans/brief.lua), window
screenshots through the first briefing and the hangar (voice subtitles).

    python -X utf8 -I tools/ds_check.py DISC.cue OUTDIR [--every SECONDS] [--from FRAME] [--until FRAME] [--nopress]
(VFX_VER=rev1 for a Rev 1 disc.) Opens a DuckStation window for a few minutes.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ds_gdb

PRESSES = [(2700, "start"), (3060, "start"), (3420, "start"),
           (3780, "circle"), (4140, "circle"), (4500, "circle"), (4860, "circle")] + \
          [(7020 + f, b) for f, b in ((60, "circle"), (180, "circle"), (300, "circle"), (420, "start"), (660, "circle"),
                                      (900, "circle"), (1140, "circle"), (1380, "circle"), (1620, "circle"),
                                      (1860, "circle"))]
PAD_FRAMES = 8          # frames a press takes in pad() (4 held + 4 released)


def main():
    a = sys.argv[1:]
    disc, out = a[0], a[1]
    every = float(a[a.index("--every") + 1]) if "--every" in a else 3.0
    until = int(a[a.index("--until") + 1]) if "--until" in a else 15300
    shots_from = int(a[a.index("--from") + 1]) if "--from" in a else 10200
    os.makedirs(out, exist_ok=True)
    shots = list(range(shots_from, until, int(every * 60)))
    presses = [] if "--nopress" in a else PRESSES   # --nopress: just watch (e.g. the opening movie)
    events = sorted([(f, "press", b) for f, b in presses] + [(f, "shot", None) for f in shots])
    with ds_gdb.Session(disc=disc) as g:
        now = 0
        n = 0
        for f, kind, b in events:
            if f > now:
                g.cont((f - now) / 60)
                now = f
            if kind == "press":
                g.pad(b)
                now += PAD_FRAMES
                print("F%d %s" % (f, b), flush=True)
            else:
                g.shot(os.path.join(out, "d%05d.png" % f))
                n += 1
        print(n, "shots in", out)


if __name__ == "__main__":
    main()
