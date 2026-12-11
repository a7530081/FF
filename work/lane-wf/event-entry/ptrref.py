# ptrref.py <rva>...: find 8-byte absolute pointers (IB+rva) in the file (vtable slots) and rip-relative lea/jmp refs
import sys, struct
from _pe import *
for a in sys.argv[1:]:
    t=int(a,16); pat=struct.pack('<Q',IB+t); i=data.find(pat)
    while i>=0:
        print('%x: abs ptr at rva %x'%(t, off2rva(i) or -1)); i=data.find(pat,i+1)
