"""Compressed sprite bank in the program (fight HUD: names on the KO/win plate etc.).

Bank at $8002A7D4 (program file offset = addr - $80010000 + $800); its 128-byte code table just before it
($8002A754). Frame list at $8002A4EC: 8-byte entries (u16 a, u16 b, u32: low 18 bits = word offset of the
sprite in the bank, bits 22-23 = mode (0 = compressed)). Sprite = u8 0, u8 0, u8 w (VRAM units, 4-bit =
w*4 px), u8 h, then a bit stream: u16 little-endian words read most significant bit first. Codes: the top
7 bits index the table; entry = bits<<5 | op. Ops (F = repeat last pixel: a byte whose two pixels equal the
high pixel of the last byte; L = literal byte from the stream (8 bits); U = byte from the row above):
 0 F   1 FF   2 F*4   3 F*8   4 U   5 L   6 LL   7 LLLL   8 LF   9 LFF   10 LF*4   11 LF*8   12 LU
 13 FL   14 FLL   15 FLLLL   16 F*4*(n+3) (2-bit n)   17 L + op16   18/19 nothing (end check)
Decoding stops when w*2*h bytes are written (decompressor $8001503C).

  python -X utf8 tools/spr.py sheet OUT.png   -> every frame of the list, rendered grey
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

BASE = 0x8002A7D4
TABLE = 0x8002A754
FRAMES = 0x8002A4EC
OPS = {0: "F", 1: "FF", 2: "F" * 4, 3: "F" * 8, 4: "U", 5: "L", 6: "LL", 7: "LLLL", 8: "LF", 9: "LFF",
       10: "L" + "F" * 4, 11: "L" + "F" * 8, 12: "LU", 13: "FL", 14: "FLL", 15: "FLLLL", 16: "N", 17: "LN",
       18: "", 19: ""}


def exe():
    return open(os.path.join(paths.DISCDIR, "SLPS_029.39"), "rb").read()


def fo(addr):
    return addr - 0x80010000 + 0x800


def table(e):
    return e[fo(TABLE):fo(TABLE) + 128]


def codes(tab):
    """op -> (bit length, code value) (shortest code for each op)"""
    out = {}
    for i, v in enumerate(tab):
        ln, op = v >> 5, v & 31
        code = i >> (7 - ln)
        if op not in out or out[op][0] > ln:
            out[op] = (ln, code)
    return out


class Bits:
    def __init__(self, data, pos):
        self.d, self.p, self.acc, self.n = data, pos, 0, 0

    def get(self, k):
        while self.n < k:
            w = struct.unpack_from("<H", self.d, self.p)[0]
            self.p += 2
            self.acc = (self.acc << 16) | w
            self.n += 16
        v = (self.acc >> (self.n - k)) & ((1 << k) - 1)
        self.n -= k
        return v

    def peek7(self):
        while self.n < 7:
            w = struct.unpack_from("<H", self.d, self.p)[0]
            self.p += 2
            self.acc = (self.acc << 16) | w
            self.n += 16
        return (self.acc >> (self.n - 7)) & 127


def decode(e, off):
    """file offset of a sprite -> (w units, h, bytes, bytes of stream used)"""
    w, h = e[off + 2], e[off + 3]
    rowb = w * 2
    total = rowb * h
    out = bytearray()
    tab = table(e)
    b = Bits(e, off + 4)
    last = 0
    while len(out) < total:
        v = tab[b.peek7()]
        b.get(v >> 5)
        for c in OPS[v & 31]:
            if c == "F":
                last = (last & 0xF0) | (last >> 4)
                out.append(last)
            elif c == "L":
                last = b.get(8)
                out.append(last)
            elif c == "U":
                last = out[len(out) - rowb]
                out.append(last)
            elif c == "N":
                n = b.get(2)
                last = (last & 0xF0) | (last >> 4)
                out += bytes([last]) * (4 * (n + 3))
    return w, h, bytes(out[:total]), b.p - (off + 4)


def encode(e, w, h, data):
    """bytes (w*2*h) -> stream bytes (u16 words, padded) using the bank's own code table"""
    cd = codes(table(e))
    rowb = w * 2
    bits = []

    def put(op, *lits):
        ln, c = cd[op]
        bits.append((c, ln))
        for x in lits:
            bits.append(x)
    i, last, n = 0, 0, len(data)
    while i < n:
        f = (last & 0xF0) | (last >> 4)
        run = 0
        while i + run < n and data[i + run] == f:
            run += 1
        if run >= 12 and 16 in cd:
            k = min((run // 4) - 3, 3)
            if k >= 0:
                put(16, (k, 2))
                i += 4 * (k + 3)
                last = f
                continue
        if run >= 8 and 3 in cd:
            put(3); i += 8; last = f; continue
        if run >= 4 and 2 in cd:
            put(2); i += 4; last = f; continue
        if run >= 2 and 1 in cd:
            put(1); i += 2; last = f; continue
        if run >= 1 and 0 in cd:
            put(0); i += 1; last = f; continue
        if i >= rowb and data[i] == data[i - rowb] and 4 in cd:
            put(4); last = data[i]; i += 1; continue
        if i + 4 <= n and 7 in cd and all(not (j >= rowb and data[j] == data[j - rowb]) for j in range(i, i + 4)):
            put(7, *[(data[j], 8) for j in range(i, i + 4)])
            last = data[i + 3]; i += 4; continue
        put(5, (data[i], 8))
        last = data[i]
        i += 1
    # pack MSB first into u16 words
    acc, nb, out = 0, 0, bytearray()
    for v, ln in bits:
        acc = (acc << ln) | v
        nb += ln
        while nb >= 16:
            out += struct.pack("<H", (acc >> (nb - 16)) & 0xFFFF)
            nb -= 16
    if nb:
        out += struct.pack("<H", (acc << (16 - nb)) & 0xFFFF)
    out += b"\0\0"           # the reader may fetch one word ahead
    return bytes(out)


def frames(e, count=400):
    out = []
    for k in range(count):
        a, b2, v = struct.unpack_from("<HHI", e, fo(FRAMES) + 8 * k)
        if (v >> 22) & 3 != 0 or a == 0:
            break
        out.append((k, a, b2, v & 0x3FFFF, v))
    return out


# colours of the fight name sprites, read from a screenshot (index -> RGB); 6, 8, 11 unused
NAME_RGB = {1: (240, 224, 0), 2: (224, 208, 8), 3: (208, 200, 24), 4: (176, 176, 72), 5: (192, 176, 40),
            7: (136, 152, 104), 9: (80, 112, 160), 10: (112, 120, 112), 12: (56, 96, 184), 13: (32, 80, 208),
            14: (8, 64, 232), 15: (0, 56, 248)}


class SprPic:
    """logo.restyle-compatible picture made from a decoded sprite"""
    def __init__(self, w, h, data, name):
        self.W, self.H, self.w = w * 4, h, w
        self.e = {"name": name}
        self.px = [[data[y * w * 2 + x // 2] >> (4 * (x & 1)) & 15 for x in range(self.W)] for y in range(h)]
        self.pal = [0] * 16
        for i, (r, g, b) in NAME_RGB.items():
            self.pal[i] = (r >> 3) | (g >> 3) << 5 | (b >> 3) << 10 | 0x8000
        for i in (6, 8, 11):
            self.pal[i] = 0x8000 | 1

    def rgb(self, i):
        c = self.pal[i]
        return ((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31)

    def data(self):
        out = bytearray(self.w * 2 * self.H)
        for y in range(self.H):
            for x in range(0, self.W, 2):
                out[y * self.w * 2 + x // 2] = self.px[y][x] | self.px[y][x + 1] << 4
        return bytes(out)

    def image(self, scale=1):
        from PIL import Image
        im = Image.new("RGB", (self.W, self.H))
        p = im.load()
        for y in range(self.H):
            for x in range(self.W):
                i = self.px[y][x]
                p[x, y] = self.rgb(i) if i else (60, 0, 60)
        return im.resize((self.W * scale, self.H * scale), Image.NEAREST)


def replace_names(e, rows, log=print):
    """e: program bytes (bytearray). rows: [(frame number, English, logo options)]. Re-encodes the given frames
    and repacks frames 0..15 into the space they use now; updates the frame list."""
    import logo
    fr = frames(e)
    first, end = fr[0][3], fr[16][3]          # names = frames 0-15, then HERE COMES (kept in place)
    new = {}
    for k, text, opts in rows:
        wo = fr[k][3]
        w, h, d, _ = decode(e, fo(BASE) + wo * 4)
        p = SprPic(w, h, d, "spr%d" % k)
        logo.restyle(p, text, opts)
        nd = p.data()
        st = encode(e, w, h, nd)
        blob = bytes([0, 0, w, h]) + st
        tmp = bytearray(e)
        tmp[fo(BASE) + first * 4: fo(BASE) + first * 4 + len(blob)] = blob
        w2, h2, d2, _ = decode(bytes(tmp), fo(BASE) + first * 4)
        assert d2 == nd, "encoder round trip failed for frame %d" % k
        new[k] = blob
    blobs = []
    for k in range(16):
        if k in new:
            b = new[k]
        else:
            wo = fr[k][3]
            nxt = fr[k + 1][3]
            b = bytes(e[fo(BASE) + wo * 4: fo(BASE) + nxt * 4])
        b += b"\0" * (-len(b) % 4)
        blobs.append(b)
    total = sum(len(b) for b in blobs)
    room = (end - first) * 4
    if total > room:
        raise SystemExit("fight names: %d bytes, room for %d" % (total, room))
    pos = first
    for k, b in enumerate(blobs):
        o = fo(BASE) + pos * 4
        e[o:o + len(b)] = b
        a, b2, v = struct.unpack_from("<HHI", e, fo(FRAMES) + 8 * k)
        struct.pack_into("<I", e, fo(FRAMES) + 8 * k + 4, (v & ~0x3FFFF) | pos)
        pos += len(b) // 4
    e[fo(BASE) + pos * 4: fo(BASE) + end * 4] = b"\0" * ((end - pos) * 4)
    log("fight names: %d sprites, %d of %d bytes" % (len(new), total, room))


def main():
    from PIL import Image, ImageDraw
    e = open(sys.argv[3], "rb").read() if len(sys.argv) > 3 else exe()
    if sys.argv[1] == "sheet":
        fr = frames(e)
        ims = []
        for k, a, b2, wo, v in fr:
            off = fo(BASE) + wo * 4
            w, h, d, used = decode(e, off)
            im = SprPic(w, h, d, "").image(1) if k < 16 else Image.new("RGB", (w * 4, h))
            ims.append(("%d %x %dB" % (k, wo, used), im))
        W, x, y, rh, pos = 1200, 0, 0, 0, []
        for lab, im in ims:
            if x + max(im.width, 90) > W:
                x, y, rh = 0, y + rh + 12, 0
            pos.append((lab, im, x, y))
            x += max(im.width, 90) + 4
            rh = max(rh, im.height)
        sh = Image.new("RGB", (W, y + rh + 12), (40, 40, 40))
        dr = ImageDraw.Draw(sh)
        for lab, im, x, y in pos:
            dr.text((x, y), lab, fill=(255, 255, 255))
            sh.paste(im, (x, y + 11))
        sh.save(sys.argv[2])
        print(len(ims))


if __name__ == "__main__":
    main()
