"""Read-only: list the Lua constant registrations SCENE_FLAGS_* from the project's own exe copy (bounded region scan).
Usage: python -I -B cutscene_sceneflags_peek.py <exe> [startVA endVA]
Checks the exe SHA256 first. Pattern (same shape the reference describes, verified here against local bytes):
  number : f2 0f 10 1d rel32 (movsd xmm3,[rip+x]) ; 4c 8d 05 rel32 (lea r8,[rip+name])
  integer: 41 b9 imm32 (mov r9d,imm)            ; 4c 8d 05 rel32
"""
import hashlib, struct, sys

EXPECT = 'd0a0673b3869f208b786fdc4741174b8ea27e6604d441df82c6b5fcd2d1ead10'
BASE = 0x140000000


def main():
    path = sys.argv[1]
    lo = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x140b50800
    hi = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x140b52000
    data = open(path, 'rb').read()
    sha = hashlib.sha256(data).hexdigest()
    print('sha256', sha, 'match' if sha == EXPECT else 'MISMATCH')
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
        return None

    def cstr(va):
        o = off(va)
        if o is None:
            return None
        e = data.find(b'\0', o, o + 80)
        try:
            return data[o:e].decode('ascii')
        except Exception:
            return None

    a, b = off(lo), off(hi)
    out = []
    i = a
    while i < b:
        va = lo + (i - a)
        if data[i:i + 4] == b'\xf2\x0f\x10\x1d' and data[i + 8:i + 11] == b'\x4c\x8d\x05':
            lit = va + 8 + struct.unpack_from('<i', data, i + 4)[0]
            name = cstr(va + 15 + struct.unpack_from('<i', data, i + 11)[0])
            lo_ = off(lit)
            if name and lo_ is not None:
                out.append((va, name, struct.unpack_from('<d', data, lo_)[0], 'number'))
        elif data[i:i + 2] == b'\x41\xb9' and data[i + 6:i + 9] == b'\x4c\x8d\x05':
            name = cstr(va + 13 + struct.unpack_from('<i', data, i + 9)[0])
            if name:
                out.append((va, name, float(struct.unpack_from('<I', data, i + 2)[0]), 'integer'))
        i += 1
    for va, name, val, kind in out:
        if name.startswith('SCENE_FLAGS'):
            v = int(val)
            bits = [k for k in range(64) if v >> k & 1]
            print('%#x %-36s %-7s %#x bits %s' % (va, name, kind, v, bits))
    print('registrations in region:', len(out), 'SCENE_FLAGS:', sum(1 for o in out if o[1].startswith('SCENE_FLAGS')))


main()
