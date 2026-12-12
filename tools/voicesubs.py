r"""Subtitles for voice clips that play without English text on screen (script/voices.json).

How the game plays a voice (NOTES.md "Voices"): PlayXA(id) $80015DE4, id < 249, entry id*12 of the table
$8007FCAC (+4 file 0-19 = PK0-5, TK00-13; +5 channel; +7 seconds, +8 75ths: the clip's length). It calls the
player $80015FF4 at $80015E28 (`jal`, with fp = id). The story overlay (220), team select (223) and the
continue/win screens (228) call PlayXA; the fight engine's sound queue too (code $FExx).
Every game screen ends its frame in $80011C30: PutDispEnv, PutDrawEnv, then `jal DrawOTag` at $80011CE0 with
a0 = the frame's buffer (its DRAWENV at +$40: clip y +$42 = 0 or 240; screen 320x240 everywhere).

Our code, font and text are too big for the free part of the program ($80043EA0-$800464A0, mostly used by the
movie subtitles), so they ride in the overlay area of the program file ($800C8000.., zero on disc: the heap is
there later) and a boot hook copies them to unused RAM $801E0700 before anything else runs. Where: a fight keeps
each fighter's sprite pack (piece 8+5k+2, at most 467152 bytes) in a fixed 512 KB slot, 1P $800EE5C0, 2P
$8016E5C0-$801EE5C0, so the biggest 2P ends at $801E0690; piece 231 uses $801EE5C0 up; the stack is at the
top. $801E0700-$801EE400 was unused in every scene dumped. (First version used $801A0000: a big 2P fighter
overwrote it and the game crashed - attract demo, 2026-12-12.)
  $80065304 (start-up, after the BSS clear; `lui v0,$8008`) -> j BOOT (resident, $80046440): copy, redo the two
            replaced instructions, continue at $8006530C.
  $80015E28 jal player -> jal VON: notes the id's subtitle list (or none) and the VSync count ($80087168).
  $80011CE0 jal DrawOTag -> jal VDRAW: DrawOTag as before; then if a line of the current clip is due, renders
            it once (16-bit, black box, white text, one of two buffers) and LoadImage's it into the frame just
            drawn (libgpu runs it after the OT), centred, bottom edge at y 228.
Timing: VSyncs since the clip was requested (60 a second), so it holds at any CD speed.
  python -X utf8 tools/voicesubs.py preview OUT.png
"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
import moviesubs
from mipsasm import assemble

XATAB = 0x8007FCAC
NIDS = 249
SRC = 0x800C8000                 # in the program file (zero there), loaded at boot, copied to BLOB
SRC_END = 0x800DA000
BLOB = 0x801E0700                # see the docstring: the one RAM area no scene uses
BUFA, BUFB = 0x801E3400, 0x801E8C00
BUF_END = 0x801EE400       # below $801EE5C0 (piece 231)
BOOT = 0x80046440                # resident (zero area after the movie subtitles)
BOOT_END = 0x800464A0
HOOKS = {0x80065304: (0x3C028008, "BOOT", "j"),        # lui v0,0x8008
         0x80015E28: (0x0C0057FD, "VON", "jal"),       # jal $80015FF4
         0x80011CE0: (0x0C01DF2E, "VDRAW", "jal")}     # jal DrawOTag
PLAYER, DRAWOTAG, LOADIMAGE, VCOUNT = 0x80015FF4, 0x80077CB8, 0x80077970, 0x80087168
BOTTOM = 228
HOLD, MINF, HZ = 24, 75, 60
LH = moviesubs.LH
LEVELS = moviesubs.LEVELS
SUBS = os.path.join(paths.ROOT, "script", "voices.json")


def fo(a):
    return a - 0x80010000 + 0x800


def load():
    d = json.load(open(SUBS, encoding="utf8"))
    return {int(k): v for k, v in d.items() if not k.startswith("_")}


def segments(exe, subs):
    """{id: [(start vsync, end vsync, text)]}"""
    out = {}
    for i, v in subs.items():
        e = exe[fo(XATAB) + 12 * i: fo(XATAB) + 12 * i + 12]
        assert 6 <= e[4] < 20, (i, e.hex())            # a TK voice file
        n = round((e[7] + e[8] / 75) * HZ)
        if isinstance(v, str):
            out[i] = [(0, max(MINF, n + HOLD), v)]
        else:
            out[i] = [(round(s * HZ), round(t * HZ), x) for s, t, x in v]
    return out


BOOT_ASM = r"""
BOOT:
    li t0, SRC
    li t1, BLOB
    li t2, SIZE
B_L:
    lw t3, 0(t0)
    addiu t0, t0, 4
    sw t3, 0(t1)
    addiu t2, t2, -4
    bgtz t2, B_L
    addiu t1, t1, 4
    lui v0, 0x8008
    j CONT
    lw v0, -0x3c8(v0)
"""

ASM = r"""
VON:                        # in PlayXA, fp = id; a0, a1 = the player's arguments (keep)
    sltiu t0, fp, NIDS
    beq t0, zero, VON_J
    sll t1, fp, 2
    la t2, TABLE
    addu t2, t2, t1
    lw t2, 0(t2)            # subtitle list or 0
    la t0, CUR
    sw t2, 0(t0)
    lui t3, %hi(VCOUNT)
    lw t3, %lo(VCOUNT)(t3)
    la t0, START
    sw t3, 0(t0)
    la t0, SEG
    sw zero, 0(t0)
VON_J:
    j PLAYER
    nop

VDRAW:                      # a0 = frame buffer (OT, DRAWENV at +$40)
    addiu sp, sp, -32
    sw ra, 16(sp)
    jal DRAWOTAG
    sw a0, 20(sp)
    la t0, CUR
    lw t1, 0(t0)            # list: count, {u16 start, u16 end, u32 record}
    nop
    beq t1, zero, VD_RET
    lui t2, %hi(VCOUNT)
    lw t2, %lo(VCOUNT)(t2)
    la t0, START
    lw t3, 0(t0)
    nop
    subu t2, t2, t3         # VSyncs since the clip was asked for
    lw t4, 0(t1)
    addiu t1, t1, 4
    move a0, zero
VD_L:
    beq t4, zero, VD_HAVE
    nop
    lhu t5, 0(t1)
    lhu t6, 2(t1)
    slt t7, t2, t5
    bne t7, zero, VD_N
    slt t7, t2, t6
    beq t7, zero, VD_N
    nop
    b VD_HAVE
    lw a0, 4(t1)
VD_N:
    addiu t4, t4, -1
    b VD_L
    addiu t1, t1, 8
VD_HAVE:
    nop                     # load delay: a0 may come from the lw in the branch delay slot above
    beq a0, zero, VD_RET
    nop
    la t0, SEG
    lw t1, 0(t0)
    nop
    beq t1, a0, VD_UP
    nop
    sw a0, 0(t0)
    la t0, BUFSEL           # render into the other buffer (the last upload may still be queued)
    lw t1, 0(t0)
    li a1, BUFA
    bne t1, a1, VD_R
    nop
    li a1, BUFB
VD_R:
    sw a1, 0(t0)
    jal RENDER
    nop
VD_UP:
    la t0, SEG
    lw a0, 0(t0)
    la t0, BUFSEL
    lw a1, 0(t0)
    lhu t6, 0(a0)           # W
    lhu t7, 2(a0)           # H
    addiu t8, zero, 320
    subu t8, t8, t6
    srl t8, t8, 1
    la a0, RECT
    sh t8, 0(a0)
    lw t9, 20(sp)
    nop
    lh t4, 0x42(t9)         # this frame's top (clip y)
    nop
    addiu t4, t4, BOTTOM
    subu t4, t4, t7
    sh t4, 2(a0)
    sh t6, 4(a0)
    jal LOADIMAGE
    sh t7, 6(a0)
VD_RET:
    lw ra, 16(sp)
    nop
    jr ra
    addiu sp, sp, 32

RENDER:                     # a0 = record {u16 W, u16 H, stream}, a1 = buffer (16-bit pixels)
    lhu t0, 0(a0)
    lhu t1, 2(a0)
    sll t2, t0, 1           # stride
    mult t2, t1
    mflo t3
    move t4, a1
RD_CLR:
    sw zero, 0(t4)
    addiu t3, t3, -4
    bgtz t3, RD_CLR
    addiu t4, t4, 4
    addiu t9, a0, 4
    move t8, a1
RD_C:
    lbu t1, 0(t9)
    addiu t9, t9, 1
    beq t1, zero, RD_END
    addiu t3, zero, 1
    bne t1, t3, RD_G
    nop
    lbu t3, 0(t9)           # 1, x, y: pen = buffer + y*stride + x*2
    lbu t4, 1(t9)
    addiu t9, t9, 2
    mult t4, t2
    mflo t4
    sll t5, t3, 1
    addu t4, t4, t5
    b RD_C
    addu t8, a1, t4
RD_G:
    la t3, GMAP
    addu t3, t3, t1
    lbu t3, -32(t3)
    addiu t4, zero, 68
    mult t3, t4
    mflo t3
    la t4, FONT
    addu t7, t3, t4
    lw t6, 0(t7)            # width
    addiu t7, t7, 4
    move t5, t8
    addiu t0, zero, LH
RD_ROW:
    lw t1, 0(t7)
    move t3, t5
    move t4, t6
RD_PX:
    andi a2, t1, 3
    beq a2, zero, RD_PN
    sll a2, a2, 1
    la a3, LEVELS
    addu a3, a3, a2
    lhu a3, 0(a3)
    nop
    sh a3, 0(t3)
RD_PN:
    srl t1, t1, 2
    addiu t4, t4, -1
    bgtz t4, RD_PX
    addiu t3, t3, 2
    addiu t7, t7, 4
    addu t5, t5, t2
    addiu t0, t0, -1
    bgtz t0, RD_ROW
    nop
    sll t3, t6, 1
    b RD_C
    addu t8, t8, t3
RD_END:
    jr ra
    nop

    .align 4
CUR: .word 0
START: .word 0
SEG: .word 0
BUFSEL: .word 0
RECT: .half 0, 0, 0, 0
LEVELS: .half L0, L1, L2, L3
TABLE:
"""


def lv16(v):
    v >>= 3
    return v | v << 5 | v << 10


def build(exe):
    """exe: program file (bytearray), edited in place. Returns bytes used."""
    subs = load()
    segs = segments(exe, subs)
    chars = {c for v in segs.values() for _, _, t in v for c in t if c != "\n"} | {" "}
    assert all(32 <= ord(c) < 127 for c in chars), sorted(chars)
    g = moviesubs.glyphs(chars)
    order = sorted(chars)
    gmap = bytes(order.index(chr(c)) if chr(c) in g else 0 for c in range(32, 127))
    font = b"".join(struct.pack("<17I", g[c][0], *g[c][1]) for c in order)
    ext = {"NIDS": NIDS, "PLAYER": PLAYER, "DRAWOTAG": DRAWOTAG, "LOADIMAGE": LOADIMAGE, "VCOUNT": VCOUNT,
           "BUFA": BUFA, "BUFB": BUFB, "BOTTOM": BOTTOM, "LH": LH, "GMAP": 0, "FONT": 0}
    ext.update({"L%d" % i: lv16(v) for i, v in enumerate(LEVELS)})
    code, sym = assemble(ASM, BLOB, ext)
    tab_at = BLOB + len(code)
    assert sym["TABLE"] == tab_at
    pos = tab_at + 4 * NIDS
    gmap_at = pos
    pos += (len(gmap) + 3) & ~3
    font_at = pos
    pos += len(font)
    lists, recs, table = bytearray(), bytearray(), [0] * NIDS
    nrec = sum(len(v) for v in segs.values())
    list_at = pos
    rec_at = list_at + sum(4 + 8 * len(v) for v in segs.values())
    for i in sorted(segs):
        table[i] = list_at + len(lists)
        lists += struct.pack("<I", len(segs[i]))
        for s, e, text in segs[i]:
            W, H, lines, ps = moviesubs.layout(text, g)
            r = struct.pack("<HH", W, H)
            for ln, (x, y) in zip(lines, ps):
                r += bytes([1, x, y]) + ln.encode("ascii")
            r += b"\0"
            while len(r) % 4:
                r += b"\0"
            assert W * H * 2 <= BUFB - BUFA and W * H * 2 <= BUF_END - BUFB, (W, H, text)
            lists += struct.pack("<HHI", s, e, rec_at + len(recs))
            recs += r
    ext.update({"GMAP": gmap_at, "FONT": font_at})
    code, sym = assemble(ASM, BLOB, ext)
    blob = bytearray(code) + struct.pack("<%dI" % NIDS, *table) + gmap
    while len(blob) % 4:
        blob.append(0)
    blob += font + lists + recs
    assert BLOB + len(blob) <= BUFA and SRC + len(blob) <= SRC_END, len(blob)
    o = fo(SRC)
    assert exe[o:o + len(blob)] == bytes(len(blob)), "overlay area of the program file not empty"
    exe[o:o + len(blob)] = blob
    bcode, bsym = assemble(BOOT_ASM, BOOT, {"SRC": SRC, "BLOB": BLOB, "SIZE": len(blob), "CONT": 0x8006530C})
    assert BOOT + len(bcode) <= BOOT_END
    o = fo(BOOT)
    assert exe[o:o + len(bcode)] == bytes(len(bcode)), "boot stub area not empty"
    exe[o:o + len(bcode)] = bcode
    allsym = dict(sym, BOOT=BOOT)
    for a, (old, name, kind) in HOOKS.items():
        assert struct.unpack_from("<I", exe, fo(a))[0] == old, hex(a)
        op = 0x08000000 if kind == "j" else 0x0C000000
        struct.pack_into("<I", exe, fo(a), op | ((allsym[name] >> 2) & 0x3FFFFFF))
    return len(blob), nrec


def preview(out):
    from PIL import Image, ImageDraw
    exe = open(os.path.join(paths.ROOT, "work", "disc", "SLPS_029.39"), "rb").read()
    segs = segments(exe, load())
    chars = {c for v in segs.values() for _, _, t in v for c in t if c != "\n"} | {" "}
    g = moviesubs.glyphs(chars)
    boxes = []
    for i in sorted(segs):
        for s, e, t in segs[i]:
            W, H, lines, ps = moviesubs.layout(t, g)
            im = Image.new("L", (W, H), 0)
            for ln, (x, y) in zip(lines, ps):
                for c in ln:
                    w, rows = g[c]
                    for yy in range(LH):
                        for xx in range(w):
                            q = rows[yy] >> (2 * xx) & 3
                            if q:
                                im.putpixel((x + xx, y + yy), LEVELS[q])
                    x += w
            boxes.append(("%d %.1f-%.1f" % (i, s / HZ, e / HZ), im))
    cols = 2
    per = (len(boxes) + cols - 1) // cols
    colh = [sum(b.height + 14 for _, b in boxes[c * per:(c + 1) * per]) for c in range(cols)]
    sh = Image.new("L", (420 * cols, max(colh)), 60)
    dr = ImageDraw.Draw(sh)
    for c in range(cols):
        y = 0
        for lab, b in boxes[c * per:(c + 1) * per]:
            dr.text((420 * c + 2, y), lab, fill=255)
            sh.paste(b, (420 * c + 90 + (320 - b.width) // 2, y + 12))
            y += b.height + 14
    sh.save(out)


def memtest(out):
    """For tests from save states made without our code: writes OUT (the RAM blob for $801A0000) and prints
    YM_MEMLOAD / YM_POKES values for tools/redux/plans/steps.lua (hooks VON, VDRAW; the boot copy is skipped)."""
    e = bytearray(open(os.path.join(paths.ROOT, "work", "disc", "SLPS_029.39"), "rb").read())
    n, _ = build(e)
    open(out, "wb").write(e[fo(SRC):fo(SRC) + n])
    pokes = ";".join("%X=%08X" % (a, struct.unpack_from("<I", e, fo(a))[0]) for a in HOOKS if a != 0x80065304)
    print("YM_MEMLOAD=%s@%X" % (out.replace("\\", "/"), BLOB))
    print("YM_POKES=" + pokes)


if __name__ == "__main__":
    if sys.argv[1] == "preview":
        preview(sys.argv[2])
    elif sys.argv[1] == "memtest":
        memtest(sys.argv[2])
