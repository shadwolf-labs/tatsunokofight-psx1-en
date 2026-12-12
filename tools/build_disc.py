"""Build a test disc: a NEW copy of the original image with some files replaced. The original is only read.
(Copied from Macross Plus PSX and adapted to VF-X: two dumps, chosen with VFX_VER=rev1, tools/paths.py.)

  python -I tools/build_disc.py NAME [--put DISC_PATH=LOCAL_FILE ...] [--move DISC_PATH ...] [--all]
      (DISC_PATH like CD/SPECIAL.TIM)  -> test_NAME/VFX_NAME (Track 1).bin, (Track 2).bin, .cue
      (Rev 1: test_NAME_r1/VFX_NAME_r1 ...)
      --all rewrites every data file unchanged (a check: the result must equal the original)

As a library: build(name, files={"/H0/T05.BIN": bytes, ...}, move=set()) -> path of the .cue

- A replaced file that fits in its original sectors is written in place (rest of its last sector zeroed).
- A file that grows may take sectors freed just before it by files listed in move (it stays near its place),
  or the nearest gap left by a moved file (move a never-loaded file near it to make one).
- A file that grows otherwise (or is listed in move) goes into the unused sectors at the end of the data track (after
  the last file: 150 sectors on both dumps). The data track keeps its exact size, so the CD-audio track 2
  (TRACK_02.DA, whose directory entry gives its sector) stays where it is. Track 2 is copied unchanged.
- The directory records (start sector, size) are updated. VF-X opens every file by name (no position tables in
  its programs, checked 2026-12-08), so it finds them. ZZZDUMMY.STR (13,937 sectors before the free sectors) is
  never opened by the game: spare room if ever needed.
- Only Form 1 data files can be replaced (not the XA audio / STR movies). Every written sector gets a correct
  header, subheader (data; last sector = end of file) and EDC/ECC (tools/cdsector.py).
"""
import os
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
from cdsector import fix_form1

SECTOR = 2352
TRACK1_SECTORS = os.path.getsize(paths.BIN) // SECTOR    # length of the data track (276566 / Rev 1 276376)


def msf(lba):
    a = lba + 150
    bcd = lambda v: (v // 10) << 4 | v % 10
    return bytes((bcd(a // 4500), bcd(a // 75 % 60), bcd(a % 75), 2))


def make_sector(lba, data, last):
    s = bytearray(SECTOR)
    s[0:12] = b"\x00" + b"\xff" * 10 + b"\x00"
    s[12:16] = msf(lba)
    sub = bytes((0, 0, 0x89 if last else 0x08, 0))
    s[16:24] = sub + sub
    s[24:24 + len(data)] = data
    return fix_form1(s)


class Image:
    def __init__(self, path):
        self.f = open(path, "r+b")

    def raw(self, lba):
        self.f.seek(lba * SECTOR)
        return bytearray(self.f.read(SECTOR))

    def put(self, lba, sector):
        self.f.seek(lba * SECTOR)
        self.f.write(sector)

    def user(self, lba):
        return self.raw(lba)[24:24 + 2048]

    def records(self):
        """{path: (dir_sector, offset_in_sector, lba, size)} for every file."""
        out = {}
        pvd = self.user(16)
        root = pvd[156:156 + 34]

        def walk(rec, path):
            lba, size = struct.unpack_from("<I", rec, 2)[0], struct.unpack_from("<I", rec, 10)[0]
            for k in range((size + 2047) // 2048):
                sec = self.user(lba + k)
                pos = 0
                while pos < 2048 and sec[pos]:
                    n = sec[pos]
                    r = sec[pos:pos + n]
                    name = r[33:33 + r[32]]
                    if name not in (b"\x00", b"\x01"):
                        full = path + "/" + name.decode("ascii").split(";")[0]
                        if r[25] & 2:
                            walk(r, full)
                        else:
                            out[full] = (lba + k, pos, struct.unpack_from("<I", r, 2)[0],
                                         struct.unpack_from("<I", r, 10)[0])
                    pos += n
        walk(root, "")
        return out

    def set_record(self, rec, lba, size):
        dsec, pos = rec[0], rec[1]
        s = self.raw(dsec)
        o = 24 + pos
        struct.pack_into("<I", s, o + 2, lba)
        struct.pack_into(">I", s, o + 6, lba)
        struct.pack_into("<I", s, o + 10, size)
        struct.pack_into(">I", s, o + 14, size)
        self.put(dsec, fix_form1(s))

    def write_file(self, lba, data):
        n = max(1, (len(data) + 2047) // 2048)
        for k in range(n):
            self.put(lba + k, make_sector(lba + k, data[k * 2048:(k + 1) * 2048], k == n - 1))


def build(name, files=None, move=(), log=print):
    norm = lambda p: "/" + p.replace("\\", "/").lstrip("/")
    files = dict(files or {})
    # "@ADDR" (hex, a program address of an unused {CdlLOC, size} entry of its position tables): data that is no
    # disc file: written to the free sectors at the end; the entry is pointed at it (e.g. the end-credits block,
    # loaded by number with the game's own loader)
    blobs = {int(k[1:], 16): files.pop(k) for k in list(files) if k.startswith("@")}
    files = {norm(k): v for k, v in files.items()}
    move = {norm(m) for m in move}
    if paths.VER == "rev1":
        name += "_r1"
    out_dir = os.path.join(paths.ROOT, "test_" + name)
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, f"TF_{name}")
    out_bin, out_bin2 = base + " (Track 1).bin", base + " (Track 2).bin"
    shutil.copyfile(paths.BIN, out_bin)
    os.chmod(out_bin, 0o644)
    if not os.path.exists(out_bin2):
        shutil.copyfile(paths.BIN2, out_bin2)
        os.chmod(out_bin2, 0o644)
    img = Image(out_bin)
    recs = img.records()
    free = max(r[2] + (r[3] + 2047) // 2048 for r in recs.values() if r[2] < TRACK1_SECTORS)
    end = TRACK1_SECTORS
    used = {p: (r[2], (r[3] + 2047) // 2048) for p, r in recs.items() if r[2] < TRACK1_SECTORS}

    def room_after(path, n):
        """True if `path` can take n sectors at its own position (no other file in the way, e.g. after a move)."""
        lba = used[path][0]
        return lba + n <= end and all(q == path or l + k <= lba or l >= lba + n for q, (l, k) in used.items())

    def room_before(path, n):
        """Lowest start sector s <= the file's own, s + n covering its old place, with no other file in s..s+n
        (sectors freed by moved files). None if there is none."""
        lba, old_n = used[path]
        for s0 in range(lba - (n - old_n), lba + 1):
            if s0 >= 0 and s0 + n <= end and all(q == path or l + k <= s0 or l >= s0 + n for q, (l, k) in used.items()):
                return s0
        return None

    def room_in_gap(path, n):
        """Start of the gap left by a moved file (list it in move: a never-loaded file near the grown one) that
        takes n sectors, nearest to the file's own place; None if none."""
        lba = used[path][0]
        best = None
        for s0, _k in gaps.values():
            if s0 + n > end:
                continue
            if all(q == path or l + k <= s0 or l >= s0 + n for q, (l, k) in used.items()):
                if best is None or abs(s0 - lba) < abs(best - lba):
                    best = s0
        return best

    gaps = {}      # moved file: its old (start, sectors)
    changed = {}   # path: (old lba, old size, new lba, new size) -> the program's own position table (see below)

    # (Macross Plus: its last files were sound banks.) VF-X ends with movies, never replaced here. Files packed back to back with the free sectors after them: when
    # one of them grows, it and every file after it are written again one after another from its place (positions
    # in the directory and the program's table follow), instead of moving it alone to the free sectors.
    order = sorted((r[2], p) for p, r in recs.items() if r[2] < TRACK1_SECTORS)
    tail = [order[-1][1]]
    for (l0, p0), (l1, p1) in zip(order[-2::-1], order[::-1]):
        if l0 + used[p0][1] != l1:
            break
        tail.insert(0, p0)
    grow = [p for p in tail if p in files and p not in move
            and (len(files[p]) + 2047) // 2048 > used[p][1]]
    if grow:
        first = tail.index(min(grow, key=lambda p: used[p][0]))
        cursor = used[tail[first]][0]
        datas = [files[p] if p in files else img_read(img, recs[p]) for p in tail[first:]]   # read all first
        for path, data in zip(tail[first:], datas):
            rec = recs[path]
            n = (len(data) + 2047) // 2048
            img.write_file(cursor, data)
            changed[path] = (rec[2], rec[3], cursor, len(data))
            img.set_record(rec, cursor, len(data))
            used[path] = (cursor, n)
            if cursor != rec[2]:
                log(f"{path}: {len(data)} bytes repacked {rec[2]} -> {cursor}")
            cursor += n
        for k in range(cursor, free):    # sectors after the repacked tail: zeroed data sectors
            img.put(k, make_sector(k, b"", False))
        free = cursor
        files = {p: d for p, d in files.items() if p not in tail[first:]}

    def shrink_dummy(k):
        """Take k sectors (+ 64 spare) from the end of ZZZDUMMY.STR, the never-opened filler just before the free
        sectors (NOTES.md). -> the new first free sector."""
        dp = "/ZZZDUMMY.STR"
        rec = recs[dp]
        lba, n0 = used[dp]
        if lba + n0 != free:
            raise SystemExit(f"no room: {dp} is not just before the free sectors")
        n1 = n0 - (k + 64)
        img.set_record(rec, lba, n1 * 2048)
        used[dp] = (lba, n1)
        log(f"{dp}: shortened {n0} -> {n1} sectors (room for moved files)")
        return lba + n1

    def room_before_after_moves(path, n):
        """room_before as it will be once the files in `move` have left their sectors."""
        saved = dict(used)
        for m in move:
            used.pop(m, None)
        try:
            return room_before(path, n) is not None
        finally:
            used.clear()
            used.update(saved)

    # room for every file that will move, taken from ZZZDUMMY.STR in one go (it must lie just before the free sectors)
    def will_move(path):
        rec = recs[path]
        n = (len(files[path]) + 2047) // 2048 if path in files else (rec[3] + 2047) // 2048
        return path in move or (n > (rec[3] + 2047) // 2048 and not room_after(path, n)
                                and not (set(move) and room_before_after_moves(path, n)))
    # (a file that will fit a gap left by a moved file is counted as moving: a little spare room at the end)
    need = sum(((len(files[p]) if p in files else recs[p][3]) + 2047) // 2048
               for p in set(move) | set(files) if will_move(p))
    if free + need > end:
        free = shrink_dummy(free + need - end)

    # moved files first: a file may then grow into the sectors they leave free
    for path in sorted(set(move)) + sorted(set(files) - set(move)):
        rec = recs[path]
        if rec[2] >= TRACK1_SECTORS:
            raise SystemExit(f"{path} is on the audio track")
        data = files[path] if path in files else img_read(img, rec)
        old_n = (rec[3] + 2047) // 2048
        n = (len(data) + 2047) // 2048
        back = None
        if path not in move and n > old_n and not room_after(path, n):
            back = room_before(path, n)
            if back is None:
                back = room_in_gap(path, n)
        if back is not None:
            # grows backwards into sectors freed by moved files just before it (stays near its old position:
            # e.g. GAME.EXE, so loading it needs no long seek to the end of the disc)
            img.write_file(back, data)
            for k in range(rec[2], rec[2] + old_n):     # old sectors no longer used (unless rewritten)
                if not back <= k < back + n:
                    img.put(k, make_sector(k, b"", False))
            changed[path] = (rec[2], rec[3], back, len(data))
            img.set_record(rec, back, len(data))
            used[path] = (back, n)
            log(f"{path}: {len(data)} bytes moved back {rec[2]} -> {back} (into freed sectors)")
        elif path not in move and (n <= old_n or room_after(path, n)):
            img.write_file(rec[2], data)
            for k in range(n, old_n):  # sectors no longer used: keep them as zeroed data sectors
                img.put(rec[2] + k, make_sector(rec[2] + k, b"", False))
            changed[path] = (rec[2], rec[3], rec[2], len(data))
            img.set_record(rec, rec[2], len(data))
            used[path] = (rec[2], n)
            log(f"{path}: {len(data)} bytes in place at {rec[2]}")
        else:
            if free + n > end:
                free = shrink_dummy(free + n - end)
            img.write_file(free, data)
            changed[path] = (rec[2], rec[3], free, len(data))
            img.set_record(rec, free, len(data))
            gaps[path] = (rec[2], old_n)
            for k in range(old_n):  # blank the old copy, so nothing can still read it by a fixed position
                img.put(rec[2] + k, make_sector(rec[2] + k, b"", k == old_n - 1))
            used[path] = (free, n)
            log(f"{path}: {len(data)} bytes moved {rec[2]} -> {free}")
            free += n
    extra = {}
    for addr, data in sorted(blobs.items()):
        n = (len(data) + 2047) // 2048
        if free + n > end:
            raise SystemExit(f"no room for the data of entry {addr:#x} ({n} sectors, {end - free} free)")
        img.write_file(free, data)
        extra[addr] = (free, len(data))
        log(f"entry {addr:#x}: {len(data)} bytes at {free}")
        free += n
    if extra:
        raise SystemExit("@ADDR entries: VF-X has no position tables")
    img.f.close()
    cue = base + ".cue"
    with open(cue, "w") as c:
        c.write(f'FILE "{os.path.basename(out_bin)}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'
                f'FILE "{os.path.basename(out_bin2)}" BINARY\n  TRACK 02 AUDIO\n    INDEX 00 00:00:00\n'
                f'    INDEX 01 00:02:00\n')
    return cue


def img_read(img, rec):
    lba, size = rec[2], rec[3]
    return b"".join(bytes(img.user(lba + k)) for k in range((size + 2047) // 2048))[:size]


def main():
    a = sys.argv[1:]
    name = a.pop(0)
    files, move = {}, set()
    while a:
        k = a.pop(0)
        if k == "--put":
            p, local = a.pop(0).split("=", 1)
            files[p] = open(local, "rb").read()
        elif k == "--move":
            move.add(a.pop(0))
        elif k == "--all":
            for root, _, names in os.walk(paths.DISCDIR):
                for n in names:
                    if not n.upper().endswith((".STR", ".XA", ".DA")):
                        rel = os.path.relpath(os.path.join(root, n), paths.DISCDIR).replace(os.sep, "/")
                        files[rel] = open(os.path.join(root, n), "rb").read()
    print(build(name, files, move, log=lambda s: None))


if __name__ == "__main__":
    main()
