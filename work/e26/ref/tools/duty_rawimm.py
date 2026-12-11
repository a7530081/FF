"""Read-only static: list .text sites whose bytes contain a u32 immediate; prints 8 bytes before for context. usage: duty_rawimm.py <exe> <hex> [max]"""
import sys, struct
exe = open(sys.argv[1], 'rb').read()
pe = struct.unpack_from('<I', exe, 0x3c)[0]; nsec = struct.unpack_from('<H', exe, pe + 6)[0]; opt = struct.unpack_from('<H', exe, pe + 20)[0]
base = struct.unpack_from('<Q', exe, pe + 24 + 24)[0]; o = pe + 24 + opt
for i in range(nsec):
    name = exe[o:o + 8].rstrip(b'\0').decode(); vs, a, rs, ro = struct.unpack_from('<IIII', exe, o + 8); o += 40
    if name == '.text': break
imm = struct.pack('<I', int(sys.argv[2], 16)); mx = int(sys.argv[3]) if len(sys.argv) > 3 else 80; p = ro; n = 0
while n < mx:
    p = exe.find(imm, p, ro + rs)
    if p < 0: break
    print('%#x  %s | %s' % (base + a + p - ro, exe[p - 8:p].hex(), exe[p:p + 6].hex())); p += 1; n += 1
