# names.py <Name>...: every lea to an exact C string Name in .text and the function lea'd just before it
import sys, struct, re
sys.path.insert(0,"D:/Download/remake/work/lane-attune"); from _pe import *
lo, hi = text_range()
o0 = rva2off(lo); blob = data[o0:o0+(hi-lo)]
leas = [(m.start(), lo+m.start()+7+struct.unpack_from('<i', blob, m.start()+3)[0]) for m in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]', blob)]
import bisect
for name in sys.argv[1:]:
    pat = b'\0' + name.encode() + b'\0'
    addrs = set()
    i = data.find(pat)
    while i >= 0:
        try: addrs.add(off2rva(i+1))
        except Exception: pass
        i = data.find(pat, i+1)
    print('====', name, [hex(a) for a in addrs])
    for k, (p, tgt) in enumerate(leas):
        if tgt in addrs:
            prev = [(hex(lo+pp), hex(tt)) for pp, tt in leas[max(0,k-2):k] if lo <= tt < hi]
            print('  name lea at %x; preceding func leas %s' % (lo+p, prev))
