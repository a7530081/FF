"""Read-only static: list vtable slots (local TC exe) whose function is 'mov eax, imm32; ret' or 'xor eax,eax; ret'. usage: duty_vtconst.py <exe> <vtable va hex> <nslots>"""
import sys, struct
exe = open(sys.argv[1], 'rb').read(); vt = int(sys.argv[2], 16); n = int(sys.argv[3])
pe = struct.unpack_from('<I', exe, 0x3c)[0]; nsec = struct.unpack_from('<H', exe, pe + 6)[0]; opt = struct.unpack_from('<H', exe, pe + 20)[0]
base = struct.unpack_from('<Q', exe, pe + 24 + 24)[0]; o = pe + 24 + opt; secs = []
for i in range(nsec):
    vs, a, rs, ro = struct.unpack_from('<IIII', exe, o + 8); secs.append((a, vs, ro, rs)); o += 40
def off(v):
    r = v - base
    for a, vs, ro, rs in secs:
        if a <= r < a + max(vs, rs): return ro + r - a
for i in range(n):
    f = struct.unpack_from('<Q', exe, off(vt) + 8 * i)[0]; fo = off(f)
    if fo is None: print(i, 'end'); break
    b = exe[fo:fo + 6]
    if b[0] == 0xb8 and b[5] == 0xc3:
        v = struct.unpack_from('<I', b, 1)[0]
        if 0x100 <= v <= 0x4000: print('slot %d (+%#x) -> %#x returns %d (%#x)' % (i, i * 8, f, v, v))
