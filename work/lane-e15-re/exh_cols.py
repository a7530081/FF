# Print EXH column (type, offset) table for a sheet (read-only). usage: exh_cols.py Name
import sys, struct
p = 'D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd/' + sys.argv[1] + '.exh'
b = open(p, 'rb').read()
assert b[:4] == b'EXHF'
dsz, ncol, npage, nlang = struct.unpack_from('>HHHH', b, 6)
print('dataSize', dsz, 'cols', ncol)
for i in range(ncol):
    t, o = struct.unpack_from('>HH', b, 0x20 + 4*i)
    print(i, hex(t), hex(o))
