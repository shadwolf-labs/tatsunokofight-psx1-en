"""Memory-card messages (boot check, save/load): English word atlas + message tables.

The game draws a message as a row of fragments from a 256x256 4-bit atlas (piece 285, palette 0 = grey ramp
1..7). Program tables (addresses in RAM; file offset = addr - $80010000 + $800):
  $800851D4  fragment table: 4-byte entries {u8 u, u8 v, u16 w} (16 px high); entry 0 at $800851D4 unused
             (the first message's list starts with it), entries 1..31 at $800851D8..
  $80085254  fragment pointer lists (pointers to fragment entries), up to $800853D8
  $800853D8  37 message descriptors {s16 x, s16 y, u16 flag, u16 count, u32 list pointer}; fragments are
             drawn left to right from x, each advancing by its width.
We replace all of it: English fragments (MESSAGES below), packed into the atlas; lists rewritten; x re-centred.

  python -X utf8 tools/memcard.py OUT.png   -> preview of the atlas and every message
"""
import os, struct, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

FRAG, LISTS, DESC = 0x800851D8, 0x80085254, 0x800853D8
NDESC, NFRAG, LIST_END = 37, 31, 0x800853D8
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Roboto-Regular.ttf")
SIZE = 12
# message number -> fragments (English). Numbers as in the descriptor table (NOTES.md).
MESSAGES = {
    1: ["Format", " the memory card?"],
    2: ["Formatting..."],
    3: ["Format", " complete."],
    4: ["Format", " cancelled."],
    5: ["Format", " aborted."],
    6: ["Save", " the game?"],
    7: ["Saving..."],
    8: ["Overwrite the saved data?"],
    9: ["Save", " complete."],
    10: ["Save", " cancelled."],
    11: ["Save", " aborted."],
    12: ["Load", " the game?"],
    13: ["Loading..."],
    14: ["Load", " complete."],
    15: ["Load", " cancelled."],
    16: ["No memory card inserted."],
    17: ["An access error occurred."],
    18: ["Format", " failed."],
    19: ["Not enough free space on the memory card."],
    20: ["Could not create the file."],
    21: ["A save error occurred."],
    22: ["No save data found."],
    23: ["A load error occurred."],
    24: ["The memory card"],
    25: ["is not formatted."],
    26: ["The memory card was changed."],
    27: ["Save", " failed."],
    28: ["Load", " failed."],
    29: ["Yes"],
    30: ["No"],
    31: ["Do not remove the memory card."],
    32: ["Switch to another memory card?"],
    33: ["Checking..."],
    34: ["Creating file..."],
    35: ["Save"],
    36: ["Load"],
}
KEEP_X = {29, 30}            # Yes / No: keep the game's positions


def fo(a):
    return a - 0x80010000 + 0x800


def font():
    return ImageFont.truetype(FONT, SIZE * 4)


def frag_width(t, f):
    return int(f.getlength(t) / 4 + 0.999) + 1


def build(exe, atlas_piece):
    """exe: bytearray (program file), atlas_piece: bytearray (piece 285). Edits both in place."""
    f = font()
    frags = []
    for k in sorted(MESSAGES):
        for t in MESSAGES[k]:
            if t not in frags:
                frags.append(t)
    if len(frags) > NFRAG:
        raise SystemExit("memcard: %d fragments, room for %d" % (len(frags), NFRAG))
    # pack into 16 rows of 248 px (u from 8), longest first
    rows = [8] * 16
    place = {}
    for t in sorted(frags, key=lambda t: -frag_width(t, f)):
        w = frag_width(t, f)
        r = next((i for i in range(16) if rows[i] + w <= 256), None)
        if r is None:
            raise SystemExit("memcard: atlas full at %r" % t)
        place[t] = (rows[r], r * 16, w)
        rows[r] += w + 2
    # draw the atlas
    SS = 4
    big = Image.new("L", (256 * SS, 256 * SS), 0)
    dr = ImageDraw.Draw(big)
    for t, (u, v, w) in place.items():
        bb = f.getbbox("Ag")
        dr.text((u * SS, v * SS + (16 * SS - (bb[3] - bb[1])) // 2 - bb[1]), t, font=f, fill=255)
    im = big.resize((256, 256), Image.LANCZOS).load()
    a, b = struct.unpack_from("<2I", atlas_piece)
    pal = struct.unpack_from("<16H", atlas_piece, b)
    lum = lambda c: ((c & 31) + (c >> 5 & 31) + (c >> 10 & 31)) * 255 // 93
    ramp = [(lum(pal[i]), i) for i in range(1, 8)]
    for y in range(256):
        for x in range(0, 256, 2):
            pair = []
            for xx in (x, x + 1):
                v = im[xx, y]
                pair.append(0 if v < ramp[0][0] * 0.6 else min(ramp, key=lambda t: abs(t[0] - v))[1])
            atlas_piece[a + y * 128 + x // 2] = pair[0] | pair[1] << 4
    # fragment table
    fidx = {}
    for i in range(NFRAG):
        struct.pack_into("<BBH", exe, fo(FRAG) + 4 * i, 0, 0, 0)
    for i, t in enumerate(frags):
        u, v, w = place[t]
        struct.pack_into("<BBH", exe, fo(FRAG) + 4 * i, u, v, w)
        fidx[t] = FRAG + 4 * i
    # lists + descriptors
    pos = LISTS + 4                      # keep the first word (message 0's empty list)
    for k in range(1, NDESC):
        da = DESC + 12 * k
        x, y, fl, n, p = struct.unpack_from("<hhHHI", exe, fo(da))
        seq = MESSAGES[k]
        total = sum(frag_width(t, f) for t in seq)
        if k not in KEEP_X:
            x = max(0, (320 - total) // 2)
        lp = pos
        for t in seq:
            struct.pack_into("<I", exe, fo(pos), fidx[t])
            pos += 4
        struct.pack_into("<hhHHI", exe, fo(da), x, y, fl, len(seq), lp)
    if pos > LIST_END:
        raise SystemExit("memcard: lists overflow")
    while pos < LIST_END:
        struct.pack_into("<I", exe, fo(pos), 0)
        pos += 4
    return place


def preview(out):
    import spr
    exe = bytearray(spr.exe())
    ap = bytearray(open(os.path.join(paths.ROOT, "work", "fgt", "285.bin"), "rb").read())
    build(exe, ap)
    a, b = struct.unpack_from("<2I", ap)
    at = Image.new("L", (256, 256))
    for y in range(256):
        for x in range(256):
            at.putpixel((x, y), (ap[a + y * 128 + x // 2] >> (4 * (x & 1)) & 15) * 36)
    sh = Image.new("L", (320 + 256 + 10, max(256, 37 * 18)), 30)
    sh.paste(at, (330, 0))
    for k in range(1, NDESC):
        x, y, fl, n, p = struct.unpack_from("<hhHHI", exe, fo(DESC + 12 * k))
        cx = x
        for i in range(n):
            q = struct.unpack_from("<I", exe, fo(p) + 4 * i)[0]
            u, v, w = struct.unpack_from("<BBH", exe, fo(q))
            sh.paste(at.crop((u, v, u + w, v + 16)), (cx, k * 18))
            cx += w
    sh.save(out)


if __name__ == "__main__":
    preview(sys.argv[1])
