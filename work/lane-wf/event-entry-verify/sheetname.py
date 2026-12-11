# sheetname.py: locate the exe's sheet-name pointer table via the "WebURL" string and print names at given indices.
import sys, struct
from _pe import *
def va_of_off(o): return IB + off2rva(o)
def cstr(va):
    o = rva2off(va - IB); e = data.index(b'\0', o); return data[o:e].decode('latin1')
hits = []
i = data.find(b'\0WebURL\0')
while i >= 0:
    va = va_of_off(i + 1); p = struct.pack('<Q', va); j = data.find(p)
    while j >= 0:
        hits.append((va, j)); j = data.find(p, j + 1)
    i = data.find(b'\0WebURL\0', i + 1)
print('ptr hits', [(hex(v), hex(off2rva(j) or 0)) for v, j in hits])
for v, j in hits:
    # try stride 8 and 16 with index 0x3c9
    for stride in (8, 16, 24):
        base = j - 0x3c9 * stride
        try:
            names = [cstr(struct.unpack_from('<Q', data, base + k * stride)[0]) for k in (0, 1, 2, 4)]
        except Exception as e:
            names = None
        print(' stride', stride, 'base rva', hex(off2rva(base) or 0), names)
        if names and all(n.isidentifier() or '/' in n for n in names):
            for a in sys.argv[1:]:
                k = int(a, 0); print('   idx', hex(k), cstr(struct.unpack_from('<Q', data, base + k * stride)[0]))
