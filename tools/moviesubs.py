r"""Movie subtitles for the story movies MA01-MA04 (English on a black box, drawn into the movie picture).

The movie player is in the overlay piece 221 (loaded at $800C7DF0). It is Sony's sample STR player:
  $800C8D10 strNext: `lw v0,8(a1)` at $800C8D70 = frame number from the sector header; movie index (0-20) =
            halfword $800DA5B4, table $800C93BC (16 bytes: path, 1, frames, last frame); 12-15 = MA01-MA04.
  $800C8F6C MDEC strip callback: `jal LoadImage` ($80077970) at $800C9074 uploads each 16-px strip
            (24-bit, 24 VRAM units wide, 240 high); on the last strip of a frame the flag struct+$34 is 1
            (struct $800C9554: +$18 rects of the two frame buffers {x,y,w,h}).
Hooks (static, in piece 221):
  $800C8D70 -> jal FRAMEHOOK: reads the frame number itself; when the subtitle changes it renders the new one
             into the picture buffer not in use (24-bit, black box, white text) and switches to it.
  $800C9074 -> jal SLICEHOOK: uploads the strip as before; after the last strip of a frame, uploads the box
             into the same frame buffer (so it is on every frame, at any CD speed: timing = movie frame number).
Resident code, font and subtitle lists: the unused zero area of the program $80043EA0-$800464A0 (zero on disc
and in every memory snapshot; the first $200 bytes after $80043CA0 stay zero: the program's block table points
at $80043CA0). Box pictures: $801C0000 / $801C9000 (unused in every snapshot).

Subtitles: script/movies.json {"12": [[start, end, "English"], ...]} (seconds; "\n" = line break, max 2 lines).
  python -X utf8 tools/moviesubs.py preview OUT.png   -> how every subtitle box looks
"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
from mipsasm import assemble

OV_BASE = 0x800C7DF0                     # piece 221
HOOKS = {0x800C8D70: (0x8CA20008, "FRAMEHOOK"),      # lw v0,8(a1)
         0x800C9074: (0x0C01DE5C, "SLICEHOOK")}      # jal LoadImage
LOADIMAGE = 0x80077970
MOVIDX = 0x800DA5B4
DEC = 0x800C9554
RES, RES_END = 0x80043EA0, 0x80046440       # $80046440..: voicesubs boot stub
BUFA, BUFB = 0x801C0000, 0x801C9000
FIRST, NMOV = 0, 21                     # every movie of the table (most have no subtitles)
LH = 16                                  # text line height
PAD = 2                                  # box margin above/below
BOTTOM = 220                             # screen y of the box's bottom edge
MAXW = 312
FPS = 15
FONT = ("CabinCondensed-Bold.ttf", 16)
LEVELS = (0, 96, 176, 255)
SUBS = os.path.join(paths.ROOT, "script", "movies.json")


def fo(a):
    return a - 0x80010000 + 0x800


def glyphs(chars):
    """{char: (width, 16 row words of 2-bit pixels)}"""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(os.path.join(paths.ROOT, "tools", "fonts", FONT[0]), FONT[1])
    top = f.getbbox("H")[1]
    out = {}
    for ch in sorted(chars):
        w = max(1, round(f.getlength(ch)))
        assert w <= 15, (ch, w)
        im = Image.new("L", (16, LH), 0)
        ImageDraw.Draw(im).text((0, 2 - top), ch, fill=255, font=f)
        px = im.load()
        rows = []
        for y in range(LH):
            v = 0
            for x in range(min(w + 1, 16)):
                v |= min(3, (px[x, y] + 42) // 85) << (2 * x)
            rows.append(v)
        out[ch] = (w, rows)
    return out


def load():
    d = json.load(open(SUBS, encoding="utf8"))
    return {int(k): v for k, v in d.items() if not k.startswith("_")}


def layout(text, g):
    lines = text.split("\n")
    assert len(lines) <= 2, text
    ws = [sum(g[c][0] for c in ln) for ln in lines]
    W = (max(ws) + 12 + 3) & ~3
    assert W <= MAXW, "too wide (%d): %s" % (W, text)
    H = len(lines) * LH + 2 * PAD
    pos = [((W - w) // 2, PAD + i * LH) for i, w in enumerate(ws)]
    return W, H, lines, pos


ASM = r"""
FRAMEHOOK:                  # in strNext; a1 = sector header; the delay slot loaded v1: keep v1, a0, a1
    lw v0, 8(a1)            # what the hook replaced: frame number
    addiu sp, sp, -40
    sw ra, 16(sp)
    sw v0, 20(sp)
    sw v1, 24(sp)
    sw a0, 28(sp)
    sw a1, 32(sp)
    sw a2, 36(sp)
    lui t0, %hi(MOVIDX)
    lh t1, %lo(MOVIDX)(t0)
    addiu t3, zero, -1      # key (none)
    move a0, zero           # record
    addiu t1, t1, NFIRST
    sltiu t2, t1, NMOV
    beq t2, zero, FH_HAVE
    sll t2, t1, 2
    la t4, LISTS
    addu t4, t4, t2
    lw t4, 0(t4)            # list: count, then {u16 start, u16 end, u32 record}
    nop
    lw t5, 0(t4)
    addiu t4, t4, 4
    move t6, zero
FH_L:
    beq t6, t5, FH_HAVE
    nop
    lhu t7, 0(t4)
    lhu t8, 2(t4)
    sltu t9, v0, t7
    bne t9, zero, FH_N
    sltu t9, v0, t8
    beq t9, zero, FH_N
    nop
    sll t3, t1, 8
    or t3, t3, t6
    b FH_HAVE
    lw a0, 4(t4)
FH_N:
    addiu t6, t6, 1
    b FH_L
    addiu t4, t4, 8
FH_HAVE:
    la t0, CURKEY
    lw t1, 0(t0)
    nop
    beq t1, t3, FH_RET
    nop
    sw t3, 0(t0)
    beq a0, zero, FH_OFF
    nop
    la t0, CURBUF           # render into the buffer not shown
    lw t1, 0(t0)
    li a1, BUFA
    bne t1, a1, FH_R
    nop
    li a1, BUFB
FH_R:
    jal RENDER
    nop
    lhu t1, 0(a0)
    lhu t2, 2(a0)
    la t0, BOXW
    sw t1, 0(t0)
    la t0, BOXH
    sw t2, 0(t0)
    la t0, CURBUF
    b FH_RET
    sw a1, 0(t0)
FH_OFF:
    la t0, CURBUF
    sw zero, 0(t0)
FH_RET:
    lw ra, 16(sp)
    lw v0, 20(sp)
    lw v1, 24(sp)
    lw a0, 28(sp)
    lw a1, 32(sp)
    lw a2, 36(sp)
    jr ra
    addiu sp, sp, 40

RENDER:                     # a0 = record {u16 W, u16 H, stream}, a1 = buffer; keeps a0, a1
    lhu t0, 0(a0)
    lhu t1, 2(a0)
    sll t2, t0, 1
    addu t2, t2, t0         # stride = W*3
    mult t2, t1
    mflo t3                 # bytes (multiple of 4)
    move t4, a1
RD_CLR:
    sw zero, 0(t4)
    addiu t3, t3, -4
    bgtz t3, RD_CLR
    addiu t4, t4, 4
    addiu t9, a0, 4         # stream
    move t8, a1             # pen
RD_C:
    lbu t1, 0(t9)
    addiu t9, t9, 1
    beq t1, zero, RD_END
    addiu t3, zero, 1
    bne t1, t3, RD_G
    nop
    lbu t3, 0(t9)           # 1, x, y: pen = buffer + y*stride + x*3
    lbu t4, 1(t9)
    addiu t9, t9, 2
    mult t4, t2
    mflo t4
    sll t5, t3, 1
    addu t5, t5, t3
    addu t4, t4, t5
    b RD_C
    addu t8, a1, t4
RD_G:
    la t3, GMAP
    addu t3, t3, t1
    lbu t3, -32(t3)         # glyph number
    addiu t4, zero, 68
    mult t3, t4
    mflo t3
    la t4, FONT
    addu t7, t3, t4         # glyph: width, 16 rows
    lw t6, 0(t7)
    addiu t7, t7, 4
    move t5, t8             # row pointer
    addiu t0, zero, LH
RD_ROW:
    lw t1, 0(t7)
    move t3, t5
    move t4, t6
RD_PX:
    andi a2, t1, 3
    beq a2, zero, RD_PN
    nop
    la a3, LEVELS
    addu a3, a3, a2
    lbu a3, 0(a3)
    nop
    sb a3, 0(t3)
    sb a3, 1(t3)
    sb a3, 2(t3)
RD_PN:
    srl t1, t1, 2
    addiu t4, t4, -1
    bgtz t4, RD_PX
    addiu t3, t3, 3
    addiu t7, t7, 4
    addu t5, t5, t2
    addiu t0, t0, -1
    bgtz t0, RD_ROW
    nop
    sll t3, t6, 1
    addu t3, t3, t6
    b RD_C
    addu t8, t8, t3         # pen += width*3
RD_END:
    jr ra
    nop

SLICEHOOK:                  # MDEC callback: a0 = strip rect, a1 = pixels
    addiu sp, sp, -32
    sw ra, 16(sp)
    sw a0, 20(sp)
    jal LOADIMAGE           # the strip, as before
    nop
    la t0, CURBUF
    lw a1, 0(t0)
    lui t1, %hi(DEC)
    beq a1, zero, SH_RET
    lw t2, %lo(DEC+0x34)(t1)    # 1 after the last strip of a frame
    lw a0, 20(sp)
    beq t2, zero, SH_RET
    lh t3, 0(a0)            # strip x
    lh t4, 4(a0)            # strip w
    lh t5, %lo(DEC+0x1C)(t1)    # frame width (VRAM units)
    addu t3, t3, t4
    subu t3, t3, t5         # frame x
    la t0, BOXW
    lw t6, 0(t0)
    la t0, BOXH
    lw t7, 0(t0)
    addiu t8, zero, 320
    subu t8, t8, t6
    srl t8, t8, 1           # box x (pixels, even)
    sll t9, t8, 1
    addu t8, t8, t9
    srl t8, t8, 1           # *3/2 -> VRAM units
    addu t3, t3, t8
    la a0, SRECT
    sh t3, 0(a0)
    lw t9, 20(sp)
    nop
    lh t4, 2(t9)            # frame y
    nop
    addiu t4, t4, BOTTOM
    subu t4, t4, t7
    sh t4, 2(a0)
    sll t9, t6, 1
    addu t9, t9, t6
    srl t9, t9, 1
    sh t9, 4(a0)            # width: W*3/2
    jal LOADIMAGE
    sh t7, 6(a0)
SH_RET:
    lw ra, 16(sp)
    nop
    jr ra
    addiu sp, sp, 32

    .align 4
CURKEY: .word -1
CURBUF: .word 0
BOXW: .word 0
BOXH: .word 0
SRECT: .half 0, 0, 0, 0
LEVELS: .byte LV0, LV1, LV2, LV3
LISTS: .word XLISTS
GMAP:
"""


def build(exe, ov):
    """exe: program file (bytearray), ov: piece 221 (bytearray). Edits both."""
    subs = load()
    chars = {c for v in subs.values() for _, _, t in v for c in t if c != "\n"} | {" "}
    assert all(32 <= ord(c) < 127 for c in chars), sorted(chars)
    g = glyphs(chars)
    order = sorted(chars)
    gmap = bytes(order.index(chr(c)) if chr(c) in g else 0 for c in range(32, 127))
    font = b"".join(struct.pack("<17I", g[c][0], *g[c][1]) for c in order)
    ext = {"MOVIDX": MOVIDX, "NFIRST": -FIRST, "NMOV": NMOV, "BUFA": BUFA, "BUFB": BUFB, "LOADIMAGE": LOADIMAGE,
           "DEC": DEC, "LH": LH, "BOTTOM": BOTTOM, "LV0": LEVELS[0], "LV1": LEVELS[1], "LV2": LEVELS[2],
           "LV3": LEVELS[3], "FONT": 0}
    global ASM
    ASM = ASM.replace("XLISTS", ", ".join("L%d" % k for k in range(NMOV)))
    ext.update({"L%d" % k: 0 for k in range(NMOV)})
    code, sym = assemble(ASM, RES, ext)
    # data after the code: GMAP (95 bytes), font, lists, records
    blob = bytearray(gmap)
    while len(blob) % 4:
        blob.append(0)
    at = RES + len(code)
    font_at = at + len(blob)
    blob += font
    lists = {}
    recs = bytearray()
    assert sym["GMAP"] == at
    for k in range(NMOV):
        rows = sorted(subs.get(FIRST + k, []))
        lists[k] = rows
    # lay out: list tables then records
    tables = {}
    pos = at + len(blob)
    for k in range(NMOV):
        tables[k] = pos
        pos += 4 + 8 * len(lists[k])
    rec_at = pos
    out_tables = bytearray()
    for k in range(NMOV):
        out_tables += struct.pack("<I", len(lists[k]))
        for s, e, text in lists[k]:
            W, H, lines, ps = layout(text, g)
            r = struct.pack("<HH", W, H)
            for ln, (x, y) in zip(lines, ps):
                assert x < 256 and y < 256
                r += bytes([1, x, y]) + ln.encode("ascii")
            r += b"\0"
            while len(r) % 4:
                r += b"\0"
            out_tables += struct.pack("<HHI", int(round(s * FPS)), int(round(e * FPS)), rec_at + len(recs))
            recs += r
    blob += out_tables + recs
    ext.update({"L%d" % k: tables[k] for k in range(NMOV)})
    ext["FONT"] = font_at
    code, sym = assemble(ASM, RES, ext)
    assert sym["GMAP"] == at, (hex(sym["GMAP"]), hex(at))
    full = code + blob
    end = RES + len(full)
    if end > RES_END:
        raise SystemExit("moviesubs: %d bytes over" % (end - RES_END))
    o = fo(RES)
    assert exe[o:o + len(full)] == bytes(len(full)), "resident area not empty"
    exe[o:o + len(full)] = full
    for a, (old, name) in HOOKS.items():
        p = a - OV_BASE
        assert struct.unpack_from("<I", ov, p)[0] == old, hex(a)
        struct.pack_into("<I", ov, p, 0x0C000000 | ((sym[name] >> 2) & 0x3FFFFFF))
    return end - RES


def preview(out):
    from PIL import Image, ImageDraw
    subs = load()
    chars = {c for v in subs.values() for _, _, t in v for c in t if c != "\n"} | {" "}
    g = glyphs(chars)
    boxes = []
    for k in sorted(subs):
        for s, e, t in subs[k]:
            W, H, lines, ps = layout(t, g)
            im = Image.new("L", (W, H), 0)
            for ln, (x, y) in zip(lines, ps):
                for c in ln:
                    w, rows = g[c]
                    for yy in range(LH):
                        for xx in range(16):
                            q = rows[yy] >> (2 * xx) & 3
                            if q and xx < w:
                                im.putpixel((x + xx, y + yy), LEVELS[q])
                    x += w
            boxes.append(("%d %.1f-%.1f" % (k, s, e), im))
    sh = Image.new("L", (400, sum(b.height + 14 for _, b in boxes)), 60)
    dr = ImageDraw.Draw(sh)
    y = 0
    for lab, b in boxes:
        dr.text((2, y), lab, fill=255)
        sh.paste(b, (80 + (320 - b.width) // 2, y + 12))
        y += b.height + 14
    sh.save(out)


if __name__ == "__main__":
    if sys.argv[1] == "preview":
        preview(sys.argv[2])
