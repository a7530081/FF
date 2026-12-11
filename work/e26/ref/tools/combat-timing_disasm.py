# Static disassembly of the project's local exe copy (read-only, nothing executed). usage: disasm.py <exe> <va hex> <nbytes> [stop_at_ret_count]
import sys,struct,capstone
exe=open(sys.argv[1],'rb').read(); va=int(sys.argv[2],16); n=int(sys.argv[3]); rets=int(sys.argv[4]) if len(sys.argv)>4 else 99
pe=struct.unpack_from('<I',exe,0x3c)[0]; nsec=struct.unpack_from('<H',exe,pe+6)[0]; opt=struct.unpack_from('<H',exe,pe+20)[0]
base=struct.unpack_from('<Q',exe,pe+24+24)[0]; o=pe+24+opt; secs=[]
for i in range(nsec):
    vs,a,rs,ro=struct.unpack_from('<IIII',exe,o+8); secs.append((a,vs,ro,rs)); o+=40
def rd(v,k):
    r=v-base
    for a,vs,ro,rs in secs:
        if a<=r<a+max(vs,rs): return exe[ro+r-a:ro+r-a+k]
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
c=0
for ins in md.disasm(rd(va,n),va):
    print('%x  %-8s %s'%(ins.address,ins.mnemonic,ins.op_str))
    if ins.mnemonic=='ret':
        c+=1
        if c>=rets: break
    if ins.mnemonic=='int3': break
