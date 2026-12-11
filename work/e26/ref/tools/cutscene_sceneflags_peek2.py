"""Read-only: show the bytes before the `lea r8,[rip+name]` that references a given Lua constant name (bounded region).
Usage: python -I -B cutscene_sceneflags_peek2.py <exe> NAME [NAME ...]"""
import struct, sys
BASE = 0x140000000
data = open(sys.argv[1], 'rb').read()
pe = struct.unpack_from('<I', data, 0x3c)[0]
nsec = struct.unpack_from('<H', data, pe + 6)[0]
opt = struct.unpack_from('<H', data, pe + 20)[0]
secs = []
for i in range(nsec):
    o = pe + 24 + opt + 40 * i
    vsz, va, rsz, raw = struct.unpack_from('<IIII', data, o + 8)
    secs.append((BASE + va, max(vsz, rsz), raw))
def off(va):
    for s, n, raw in secs:
        if s <= va < s + n:
            return raw + va - s
def va_of(o):
    for s, n, raw in secs:
        if raw <= o < raw + n:
            return s + o - raw
lo, hi = off(0x140b50800), off(0x140b52000)
for name in sys.argv[2:]:
    so = data.find(name.encode() + b'\0')
    sva = va_of(so)
    for i in range(lo, hi):
        if data[i:i + 3] == b'\x4c\x8d\x05':
            va = 0x140b50800 + (i - lo)
            if va + 7 + struct.unpack_from('<i', data, i + 3)[0] == sva:
                pre = data[i - 12:i]
                print(name, 'lea at %#x' % va, 'preceding bytes', pre.hex())
                for k in range(len(pre) - 7):
                    if pre[k:k + 4] in (b'\xf2\x0f\x10\x1d', b'\xf2\x0f\x10\x1e'):
                        pass
                # movsd xmm3,[rip+x] may be f2 0f 10 1d; xorps xmm3,xmm3 = 0f 57 db; movaps xmm3,xmmN = 0f 28 d8+N
                j = i - 8
                if data[j:j + 4] == b'\xf2\x0f\x10\x1d':
                    lit = (va - 8) + 8 + struct.unpack_from('<i', data, j + 4)[0]
                    print('   literal', struct.unpack_from('<d', data, off(lit))[0])
