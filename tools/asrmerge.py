"""Line up the transcripts of the same audio from several Whisper models and pick a consensus.

  python -X utf8 -I tools/asrmerge.py OUT.tsv DIR_A DIR_B [DIR_C ...]   (each DIR holds NAME.srt for the same NAMEs)

Segments are grouped by time overlap (the first model's segments are the anchors; others that overlap one by
>= 40 % join it; leftover segments of other models become their own rows: speech only those models heard).
For each row: the text that agrees best with the others (medoid by character similarity), the agreement score
(0-1) and every model's text. Low agreement = check by ear / with more context. Columns:
NAME  START  END  AGREE  CONSENSUS  MODEL_A  MODEL_B ...
"""
import difflib
import glob
import os
import re
import sys


def srt(path):
    out = []
    if not os.path.exists(path):
        return out
    for b in open(path, encoding="utf8").read().strip().split("\n\n"):
        ln = b.splitlines()
        if len(ln) >= 3 and "-->" in ln[1]:
            a, z = ln[1].split(" --> ")
            t = lambda x: int(x[:2]) * 3600 + int(x[3:5]) * 60 + float(x[6:].replace(",", "."))
            out.append([t(a), t(z), " ".join(ln[2:]).strip()])
    return out


HALLU = re.compile(r"ご視聴|チャンネル登録|次の動画|おしまい|お会いしましょう|字幕|♪")


def norm(s):
    return re.sub(r"[\s、。！？!?…・「」『』,.\-ー〜~]", "", s)


def sim(a, b):
    a, b = norm(a), norm(b)
    if not a and not b:
        return 1.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def merge(name, dirs):
    tracks = [[s for s in srt(os.path.join(d, name + ".srt")) if not HALLU.search(s[2])] for d in dirs]
    rows = [{"s": s, "e": e, "t": [None] * len(dirs)} for s, e, _ in tracks[0]]
    for r, (s, e, t) in zip(rows, tracks[0]):
        r["t"][0] = t
    for m in range(1, len(dirs)):
        for s, e, t in tracks[m]:
            best, bo = None, 0
            for r in rows:
                ov = min(e, r["e"]) - max(s, r["s"])
                frac = ov / max(0.01, min(e - s, r["e"] - r["s"]))
                if frac > bo:
                    best, bo = r, frac
            if best is not None and bo >= 0.4:
                best["t"][m] = (best["t"][m] + " " + t) if best["t"][m] else t
                best["s"], best["e"] = min(best["s"], s), max(best["e"], e)
            else:
                r = {"s": s, "e": e, "t": [None] * len(dirs)}
                r["t"][m] = t
                rows.append(r)
    rows.sort(key=lambda r: r["s"])
    out = []
    for r in rows:
        texts = [t or "" for t in r["t"]]
        have = [t for t in texts if t]
        if len(have) == 1:
            agree, cons = 0.0, have[0]
        else:
            scores = [(sum(sim(a, b) for b in have if b is not a) / (len(have) - 1), a) for a in have]
            agree, cons = max(scores)
            agree *= len(have) / len(texts)       # a model that heard nothing lowers the agreement
        out.append((name, r["s"], r["e"], agree, cons, texts))
    return out


def main():
    outp, dirs = sys.argv[1], sys.argv[2:]
    names = sorted({os.path.basename(p)[:-4] for d in dirs for p in glob.glob(os.path.join(d, "*.srt"))})
    with open(outp, "w", encoding="utf8") as f:
        f.write("NAME\tSTART\tEND\tAGREE\tCONSENSUS\t" + "\t".join(os.path.basename(d.rstrip("/\\")) for d in dirs) + "\n")
        n = low = 0
        for nm in names:
            for name, s, e, agree, cons, texts in merge(nm, dirs):
                f.write(f"{name}\t{s:.2f}\t{e:.2f}\t{agree:.2f}\t{cons}\t" + "\t".join(texts) + "\n")
                n += 1
                low += agree < 0.6
    print(outp, n, "rows,", low, "with low agreement (< 0.6)")


if __name__ == "__main__":
    main()
