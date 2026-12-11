# Read-only static checks against the project's own TC exe copy (work/original-client-study/ffxiv_dx11.exe).
# usage: python -I -B protocol-map_exe.py <exe> verify <graphs.jsonl.gz>      (compare reference instruction bytes with the exe)
#        python -I -B protocol-map_exe.py <exe> dis <rva_hex> [max_ins] [stop_at_ret=1]
import sys, struct, hashlib, gzip, json
exe = open(sys.argv[1], 'rb').read()
print('sha256', hashlib.sha256(exe).hexdigest().upper())
pe = struct.unpack_from('<I', exe, 0x3c)[0]
nsec = struct.unpack_from('<H', exe, pe + 6)[0]; opt = struct.unpack_from('<H', exe, pe + 20)[0]
base = struct.unpack_from('<Q', exe, pe + 24 + 24)[0]
secs = []
for i in range(nsec):
    o = pe + 24 + opt + 40 * i
    vs, va, rs, ro = struct.unpack_from('<IIII', exe, o + 8)
    secs.append((va, max(vs, rs), ro, rs))
def off(rva):
    for va, vs, ro, rs in secs:
        if va <= rva < va + vs and rva - va < rs: return ro + rva - va
    raise ValueError(hex(rva))
if sys.argv[2] == 'verify':
    tot = bad = 0
    for l in gzip.open(sys.argv[3], 'rt', encoding='utf-8'):
        r = json.loads(l)
        for ins in r['instructions']:
            b = bytes.fromhex(ins['bytes']); o = off(int(ins['address'], 16) - base); tot += 1
            if exe[o:o + len(b)] != b: bad += 1
    print('reference instructions', tot, 'byte mismatches vs our exe', bad)
else:
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    rva = int(sys.argv[3], 16); n = int(sys.argv[4]) if len(sys.argv) > 4 else 80; stop = (sys.argv[5] if len(sys.argv) > 5 else '1') == '1'
    o = off(rva)
    for k, ins in enumerate(md.disasm(exe[o:o + n * 15], base + rva)):
        if k >= n: break
        print('%x  %-8s %s' % (ins.address - base, ins.mnemonic, ins.op_str))
        if stop and ins.mnemonic in ('ret', 'int3'): break
