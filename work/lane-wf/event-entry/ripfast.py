# ripfast.py <lo> <hi>: lea/mov with rip-relative disp32 landing in [lo,hi) (fast regex prefilter on 48/4c 8d xx)
import sys, struct, re
from _pe import *
t0,t1=int(sys.argv[1],16),int(sys.argv[2],16)
lo,hi=text_range(); o0=rva2off(lo); blob=data[o0:o0+(hi-lo)]
for m in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]', blob):
    i=m.start(); d=struct.unpack_from('<i',blob,i+3)[0]; tgt=lo+i+7+d
    if t0<=tgt<t1:
        f=func_of(lo+i); print('%08x -> %x func %s'%(lo+i,tgt,hex(f[0]) if f else '?'))
