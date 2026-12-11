"""Read-only static: C2S packet builders in a VA window of the local TC exe: finds 'mov dword [rsp+X], imm32' followed within 16 B by 'mov qword [rsp+X+8], imm32' (opcode,size pattern
as in GameMain.ExecuteCommand: 0x77/0x30). usage: duty_c2s.py <exe> <start va hex> <end va hex>"""
import sys, struct, re
exe = open(sys.argv[1], 'rb').read(); lo = int(sys.argv[2], 16); hi = int(sys.argv[3], 16)
pe = struct.unpack_from('<I', exe, 0x3c)[0]; nsec = struct.unpack_from('<H', exe, pe + 6)[0]; opt = struct.unpack_from('<H', exe, pe + 20)[0]
base = struct.unpack_from('<Q', exe, pe + 24 + 24)[0]; o = pe + 24 + opt
for i in range(nsec):
    name = exe[o:o + 8].rstrip(b'\0').decode(); vs, a, rs, ro = struct.unpack_from('<IIII', exe, o + 8); o += 40
    if name == '.text': break
s = ro + (lo - base - a); e = ro + (hi - base - a); blob = exe[s:e]
for m in re.finditer(rb'\xc7\x44\x24(.)(....)', blob, re.S):
    disp = m.group(1)[0]; imm = struct.unpack('<I', m.group(2))[0]
    tail = blob[m.end():m.end() + 40]
    m2 = re.search(rb'\x48\xc7\x44\x24' + re.escape(bytes([disp + 8])) + rb'(....)', tail, re.S)
    if m2 and imm < 0x400:
        print('%#x  opcode %d (%#x) size %#x' % (lo + m.start(), imm, imm, struct.unpack('<I', m2.group(1))[0]))
