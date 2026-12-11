"""Read-only static: locate vtables in the local TC exe that contain a given function VA and print chosen slots.
usage: duty_vtable.py <exe> <func va hex> <slot offset hex>..."""
import sys, struct
exe = open(sys.argv[1], 'rb').read(); fva = int(sys.argv[2], 16); offs = [int(x, 16) for x in sys.argv[3:]]
pe = struct.unpack_from('<I', exe, 0x3c)[0]; nsec = struct.unpack_from('<H', exe, pe + 6)[0]; opt = struct.unpack_from('<H', exe, pe + 20)[0]
base = struct.unpack_from('<Q', exe, pe + 24 + 24)[0]; o = pe + 24 + opt; secs = []
for i in range(nsec):
    name = exe[o:o + 8].rstrip(b'\0').decode(); vs, a, rs, ro = struct.unpack_from('<IIII', exe, o + 8); secs.append((name, a, vs, ro, rs)); o += 40
text = [s for s in secs if s[0] == '.text'][0]
def in_text(v): return base + text[1] <= v < base + text[1] + text[2]
def off2va(off):
    for n, a, vs, ro, rs in secs:
        if ro <= off < ro + rs: return base + a + off - ro
needle = struct.pack('<Q', fva); p = 0
while True:
    p = exe.find(needle, p)
    if p < 0: break
    if p % 8 == 0 or True:
        s = p
        while in_text(struct.unpack_from('<Q', exe, s - 8)[0]): s -= 8
        n = 0
        while in_text(struct.unpack_from('<Q', exe, s + n * 8)[0]): n += 1
        print('hit file %#x va %#x; vtable start va %#x; slot %#x (index %d); table len %d' % (p, off2va(p), off2va(s), p - s, (p - s) // 8, n))
        for of in offs:
            print('   vf[%#x] = %#x' % (of, struct.unpack_from('<Q', exe, s + of)[0]))
    p += 8
