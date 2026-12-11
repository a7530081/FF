"""Read-only static: (a) find 'mov r32, imm32' / 'mov edx|ecx|r8d|r9d, imm' sites of an immediate in .text of the local TC exe,
(b) print a jump table.  usage: duty_scan.py <exe> imm <hex>...   |  duty_scan.py <exe> jt <table va hex> <count>"""
import sys, struct
exe = open(sys.argv[1], 'rb').read()
pe = struct.unpack_from('<I', exe, 0x3c)[0]; nsec = struct.unpack_from('<H', exe, pe + 6)[0]; opt = struct.unpack_from('<H', exe, pe + 20)[0]
base = struct.unpack_from('<Q', exe, pe + 24 + 24)[0]; o = pe + 24 + opt; secs = []
for i in range(nsec):
    name = exe[o:o + 8].rstrip(b'\0').decode(); vs, a, rs, ro = struct.unpack_from('<IIII', exe, o + 8); secs.append((name, a, vs, ro, rs)); o += 40
t = [s for s in secs if s[0] == '.text'][0]
def va2off(v):
    r = v - base
    for n, a, vs, ro, rs in secs:
        if a <= r < a + max(vs, rs): return ro + r - a
if sys.argv[2] == 'imm':
    for h in sys.argv[3:]:
        imm = struct.pack('<I', int(h, 16)); print('== imm', h)
        for pre in (b'\xba', b'\xb9', b'\x41\xb8', b'\x41\xb9', b'\xb8', b'\xbb', b'\xbe', b'\xbf', b'\x41\xbe', b'\x41\xbf', b'\x41\xbc', b'\x41\xbd', b'\xbd'):
            p = t[3]
            while True:
                p = exe.find(pre + imm, p, t[3] + t[4])
                if p < 0: break
                print('  %#x  %s' % (base + t[1] + p - t[3], pre.hex())); p += 1
else:
    tv = int(sys.argv[3], 16); n = int(sys.argv[4]); off = va2off(tv)
    for i in range(n):
        print(i, hex(base + struct.unpack_from('<I', exe, off + 4 * i)[0]))
