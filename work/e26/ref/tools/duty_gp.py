"""Read-only static: for each 'mov edx, imm' site, show the next call target within 24 bytes (capstone). usage: duty_gp.py <exe> <imm hex>"""
import sys, struct, capstone, collections
exe = open(sys.argv[1], 'rb').read()
pe = struct.unpack_from('<I', exe, 0x3c)[0]; nsec = struct.unpack_from('<H', exe, pe + 6)[0]; opt = struct.unpack_from('<H', exe, pe + 20)[0]
base = struct.unpack_from('<Q', exe, pe + 24 + 24)[0]; o = pe + 24 + opt
for i in range(nsec):
    name = exe[o:o + 8].rstrip(b'\0').decode(); vs, a, rs, ro = struct.unpack_from('<IIII', exe, o + 8); o += 40
    if name == '.text': break
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
pat = b'\xba' + struct.pack('<I', int(sys.argv[2], 16)); p = ro; c = collections.Counter(); sites = collections.defaultdict(list)
while True:
    p = exe.find(pat, p, ro + rs)
    if p < 0: break
    va = base + a + p - ro
    for ins in md.disasm(exe[p:p + 40], va):
        if ins.mnemonic == 'call':
            c[ins.op_str] += 1; sites[ins.op_str].append(va); break
        if ins.mnemonic in ('ret', 'jmp', 'int3'): break
    p += 1
for k, v in c.most_common(12): print(v, k, [hex(x) for x in sites[k][:10]])
