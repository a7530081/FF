# Raw read of TC Action rows (read-only): u32 at +4 (candidate UnlockLink) for given ids, plus EXH columns at that offset.
import struct, sys, glob, os
B = 'D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd/'
h = open(B + 'Action.exh', 'rb').read()
dsz, ncol, npage = struct.unpack_from('>HHH', h, 6)
cols = [struct.unpack_from('>HH', h, 0x20 + 4*i) for i in range(ncol)]
print('cols at offset 4..7:', [(i, hex(t), o) for i, (t, o) in enumerate(cols) if 4 <= o < 8])
pg = 0x20 + 4*ncol
pages = [struct.unpack_from('>II', h, pg + 8*i) for i in range(npage)]
want = [int(x) for x in sys.argv[1:]]
for start, cnt in pages:
    fn = B + f'Action_{start}.exd'
    if not os.path.exists(fn): fn = B + f'Action_{start}_tc.exd'
    if not os.path.exists(fn): continue
    b = open(fn, 'rb').read(); io = struct.unpack_from('>I', b, 8)[0]
    for i in range(io // 8):
        rid, off = struct.unpack_from('>II', b, 0x20 + 8*i)
        if rid in want:
            d = b[off + 6: off + 6 + dsz]
            print('Action', rid, 'u32@4 =', struct.unpack_from('>I', d, 4)[0], 'u16@0xe?', struct.unpack_from('>H', d, 0xe)[0])
