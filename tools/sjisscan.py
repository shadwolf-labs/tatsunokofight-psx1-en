"""Find runs of Shift-JIS text in files.

Usage: python -X utf8 -I tools/sjisscan.py [--min N] [--summary] FILE...
Prints offset and decoded text of every run of >= N (default 4) double-byte Shift-JIS characters
(ASCII letters/digits allowed inside a run).
"""
import sys


def is_lead(b):
    return 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xEF


def kana_ratio(raw):
    t = raw.decode("cp932", "replace")
    jp = [c for c in t if ord(c) > 0x7F]
    kana = [c for c in jp if 0x3041 <= ord(c) <= 0x30FF and c not in "\u30fb"]
    return len(kana) / max(1, len(jp))


def runs(data, minchars):
    i, n = 0, len(data)
    while i < n:
        j, k = i, 0
        while j < n:
            b = data[j]
            if is_lead(b) and j + 1 < n and 0x40 <= data[j + 1] <= 0xFC and data[j + 1] != 0x7F:
                j += 2
                k += 1
            elif 0x20 <= b < 0x7F and k > 0:
                j += 1
            else:
                break
        if k >= minchars and kana_ratio(data[i:j]) >= 0.4:
            try:
                yield i, data[i:j].decode("cp932")
            except UnicodeDecodeError:
                yield i, data[i:j].decode("cp932", "replace")
            i = j
        else:
            i += 1


def main():
    args = sys.argv[1:]
    minc, summary = 4, False
    if "--min" in args:
        k = args.index("--min")
        minc = int(args[k + 1])
        del args[k:k + 2]
    if "--summary" in args:
        args.remove("--summary")
        summary = True
    for path in args:
        data = open(path, "rb").read()
        found = list(runs(data, minc))
        if summary:
            if found:
                print(f"{len(found):6d} runs {sum(len(t) for _, t in found):7d} chars  {path}")
            continue
        for off, t in found:
            print(f"{path}\t{off:06X}\t{t}")


if __name__ == "__main__":
    main()
