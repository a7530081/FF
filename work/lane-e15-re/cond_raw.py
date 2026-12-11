# Raw-parse Condition_0.exd (read-only): print per row bytes [u32@0, u8@4, u8@5, byte@6] and the server-bit index assignment
# reproducing client loop 0xc87240 (rows 0..0x67 in order; server bit k = k-th row with byte@6 & 1).
import struct, json
p = 'D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd/Condition_0.exd'
b = open(p, 'rb').read(); assert b[:4] == b'EXDF'
iosz = struct.unpack_from('>I', b, 8)[0]
rows = {}
for i in range(iosz // 8):
    rid, off = struct.unpack_from('>II', b, 0x20 + 8*i)
    sz = struct.unpack_from('>I', b, off)[0]
    d = b[off + 6: off + 6 + 8]
    rows[rid] = (struct.unpack_from('>I', d, 0)[0], d[4], d[5], d[6])
bit = 0; m = {}
for rid in range(0x68):
    lm, c4, prio, fl = rows[rid]
    s = ''
    if fl & 1:
        s = f'server bit {bit:3d} -> payload byte {bit>>3} mask 0x{1<<(bit&7):02x}'; m[rid] = bit; bit += 1
    print(f'cond {rid:3d} logmsg {lm:5d} u8@4 {c4:3d} prio {prio:3d} flags 0x{fl:02x} {s}')
print('server bits used', bit)
json.dump(m, open('cond_server_bits.json', 'w'), indent=0)
