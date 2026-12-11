# Read TC Permission rows (read-only) and print, for each row, the condition indices that DENY (value 0).
# Client check 0xc87300: fails if any cond[i]==1 and Permission[row][i]==0 (row = event condition / special 0x3e9.. ids).
import sys, struct
B = 'D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd/'
h = open(B + 'Permission.exh', 'rb').read()
dsz, ncol, npage = struct.unpack_from('>HHH', h, 6)
cols = [struct.unpack_from('>HH', h, 0x20 + 4*i) for i in range(ncol)]
print('dataSize', dsz, 'ncol', ncol, 'types', sorted(set(t for t, o in cols)), 'offsets 0..3', cols[:4])
want = [int(x) for x in sys.argv[1:]]
b = open(B + 'Permission_0.exd', 'rb').read(); io = struct.unpack_from('>I', b, 8)[0]
for i in range(io // 8):
    rid, off = struct.unpack_from('>II', b, 0x20 + 8*i)
    if rid in want:
        d = b[off + 6: off + 6 + dsz]
        print('row', rid, 'deny:', [k for k in range(104) if d[k] == 0])
