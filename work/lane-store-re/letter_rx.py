# find calls from the zone packet dispatcher area into the letter-proxy code range (server->client handlers)
import sys, os, re, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'original-client-study'))
from e2_pe import *
lo, hi = text_range(); t0 = rva2off(lo); seg = data[t0:t0 + TEXT.SizeOfRawData]
A, B = int(sys.argv[1], 16), int(sys.argv[2], 16)
for m in re.finditer(rb'[\xe8\xe9]', seg):
    o = m.start()
    if o + 5 > len(seg): continue
    t = lo + o + 5 + struct.unpack_from('<i', seg, o + 1)[0]
    s = lo + o
    if A <= t < B and not (A - 0x3000 <= s < B + 0x3000):
        if 0x17b0000 <= s < 0x17d0000 or 0xa60000 <= s < 0xaa0000:
            print(hex(s), '->', hex(t))
