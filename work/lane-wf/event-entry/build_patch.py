# build_patch.py: assemble the three proposed caves by hand, check with capstone, check originals in the exe copy, write patch.json.
import struct, json
from _pe import *
def rel(frm_end, to): return struct.pack('<i', to - frm_end)
def show(name, base, b):
    print('--', name, hex(base), len(b), b.hex())
    for i in md.disasm(b, IB + base): print('   %08x %-6s %s' % (i.address - IB, i.mnemonic, i.op_str))
P = {}
# A: EventStart get-or-create. hook: 0xb68051 'call 0xb726b0' -> 'call caveA'. rbx=fw, r15d=handler id (set at 0xb68031/0xb68038).
A = 0x1fcdf40
a = bytes.fromhex('4883ec28')
a += b'\xe8' + rel(A + len(a) + 5, 0xb726b0)
a += bytes.fromhex('4885c0') + bytes.fromhex('7518')
a += bytes.fromhex('b9000000e0') + bytes.fromhex('4939ce') + bytes.fromhex('750e')   # create only for the primer target 0xE0000000 (r14 = target)
a += bytes.fromhex('4889d9') + bytes.fromhex('4489fa') + bytes.fromhex('4531c0')
a += b'\xe8' + rel(A + len(a) + 5, 0xb45e00)
a += bytes.fromhex('4883c428') + b'\xc3'
show('A get-or-create', A, a)
hookA = b'\xe8' + rel(0xb68051 + 5, A)
assert rd(0xb68051, 5).hex() == 'e85aa60000'
P['A_eventstart_get_or_create'] = [(hex(A), '00' * len(a), a.hex()), ('0xb68051', 'e85aa60000', hookA.hex())]
# B: ExecuteMainCommand default branch: cmd 90 -> ClientTrigger 0xF101 {p1=90}; others unchanged. hook 0x75432c 'call 0x46f300'.
B = 0x1fcdf70
b = bytes.fromhex('6683f95a') + bytes.fromhex('7405')
b += b'\xe9' + rel(B + len(b) + 5, 0x46f300)
b += bytes.fromhex('4883ec38') + bytes.fromhex('b901f10000') + bytes.fromhex('ba5a000000') + bytes.fromhex('4531c0') + bytes.fromhex('4531c9')
b += bytes.fromhex('c744242000000000')
b += b'\xe8' + rel(B + len(b) + 5, 0xa6ed60)
b += bytes.fromhex('4883c438') + bytes.fromhex('b8ffffffff') + b'\xc3'
show('B maincommand 90 -> CT 0xF101', B, b)
assert rd(0x75432c, 5).hex() == 'e8cfafd1ff'
hookB = b'\xe8' + rel(0x75432c + 5, B)
P['B_maincommand90_to_clienttrigger'] = [(hex(B), '00' * len(b), b.hex()), ('0x75432c', 'e8cfafd1ff', hookB.hex())]
# C: OpenWebURL(row) 0xde700 -> ClientTrigger 0xF102 {p1=row}; no ShellExecute for any WebURL-row link. entry 'sub rsp,0x38; call 0x7fa450' (9 bytes).
C = 0x1fcdfb0
c = bytes.fromhex('4883ec38') + bytes.fromhex('89ca') + bytes.fromhex('b902f10000') + bytes.fromhex('4531c0') + bytes.fromhex('4531c9')
c += bytes.fromhex('c744242000000000')
c += b'\xe8' + rel(C + len(c) + 5, 0xa6ed60)
c += bytes.fromhex('4883c438') + b'\xc3'
show('C OpenWebURL -> CT 0xF102', C, c)
assert rd(0xde700, 9).hex() == '4883ec38e847bd7100'
hookC = b'\xe9' + rel(0xde700 + 5, C) + b'\x90' * 4
P['C_openweburl_to_clienttrigger'] = [(hex(C), '00' * len(c), c.hex()), ('0xde700', '4883ec38e847bd7100', hookC.hex())]
# D: data-only: permanent handler table entry (last, 0x40388) -> 0x3A000C (InclusionShop 3801100), created once at startup by 0xb478d0.
assert rd(0x215aae8, 4).hex() == '88030400'
P['D_permanent_handler_table_entry'] = [('0x215aae8', '88030400', struct.pack('<I', 0x3A000C).hex())]
assert A >= 0x1fcdf40 and A + len(a) <= B and B + len(b) <= C and C + len(c) <= 0x1fce000
json.dump(P, open('patch.json', 'w'), indent=1)
print('ok; cave ends', hex(A + len(a)), hex(B + len(b)), hex(C + len(c)))
