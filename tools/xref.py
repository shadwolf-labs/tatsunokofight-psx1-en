"""Find code that builds an address (lui + addiu/ori/lw/sw... with the same register) in a PS-X EXE or overlay.
  python -I tools/xref.py FILE LOAD_ADDR_HEX ADDR_HEX [ADDR_HEX...]     (PS-X EXE: header skipped, load from header)
"""
import struct, sys
p = sys.argv[1]
d = open(p, "rb").read()
base = int(sys.argv[2], 16)
if d[:8] == b"PS-X EXE":
    base = struct.unpack_from("<I", d, 0x18)[0]; d = d[0x800:]
targets = {int(a, 16) for a in sys.argv[3:]}
words = struct.unpack_from(f"<{len(d)//4}I", d)
hi = {}
for i, w in enumerate(words):
    op = w >> 26
    rs, rt, imm = (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
    if op == 0x0F:
        hi[rt] = (i, imm << 16)
        continue
    if rs in hi and i - hi[rs][0] < 64 and op in (0x09, 0x0D, 0x23, 0x2B, 0x21, 0x25, 0x20, 0x24, 0x29, 0x28):
        v = (hi[rs][1] + (imm if op == 0x0D else (imm - 0x10000 if imm & 0x8000 else imm))) & 0xFFFFFFFF
        if v in targets:
            print(f"{v:08X} used at {base + 4 * i:08X} (lui at {base + 4 * hi[rs][0]:08X})")
