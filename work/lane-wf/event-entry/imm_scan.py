# imm_scan.py <hex imm32>...: find 4-byte immediates/disp32 equal to value in .text, print the decoded instruction
import sys, struct
from _pe import *
lo,hi=text_range(); o0=rva2off(lo); blob=data[o0:o0+(hi-lo)]
for a in sys.argv[1:]:
    v=int(a,16); pat=struct.pack('<I',v); i=blob.find(pat); n=0
    while i>=0 and n<80:
        for back in range(1,9):
            ins=list(md.disasm(blob[i-back:i-back+16], IB+lo+i-back, 1))
            if ins and ins[0].size>=back+4 and (hex(v) in ins[0].op_str):
                f=func_of(lo+i-back); print('%x: %08x %s %s func %s'%(v,lo+i-back,ins[0].mnemonic,ins[0].op_str,hex(f[0]) if f else '?')); n+=1; break
        i=blob.find(pat,i+1)
