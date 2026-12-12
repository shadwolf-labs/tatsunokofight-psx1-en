# Disassemble MIPS: python tools/mips.py FILE START_HEX END_HEX [LOAD_ADDR_HEX]
import sys,capstone
md=capstone.Cs(capstone.CS_ARCH_MIPS,capstone.CS_MODE_MIPS32+capstone.CS_MODE_LITTLE_ENDIAN)
p,a,b=sys.argv[1],int(sys.argv[2],16),int(sys.argv[3],16); base=int(sys.argv[4],16) if len(sys.argv)>4 else 0
d=open(p,'rb').read()
for i in md.disasm(d[a:b],a+base): print(hex(i.address),i.mnemonic,i.op_str)
