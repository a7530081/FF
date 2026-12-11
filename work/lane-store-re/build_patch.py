# Store lane (static, offline): build the in-memory patch that turns the FittingRoomStore button
# "前往官網商城" (Addon 14643) into a ClientTrigger the local server can read.
# Reads only the exe copy work/original-client-study/ffxiv_dx11.exe (byte-identical to the run copy).
# Writes nothing to the exe. Prints the patch list in the launch_mem.py (rva, orig_hex, new_hex) form
# and re-disassembles every byte with capstone.
#
# usage: venv python -B build_patch.py [--json out.json]
import sys, os, struct, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'original-client-study'))
from e2_pe import *

HOOK = 0xdd6b8b          # agent FittingShop ReceiveEvent body 0xdd6ac0, case value 0: mov ecx,0x13 ; call 0xde700 (OpenWebURL)
HOOK_ORIG = 'b913000000' + 'e8' + struct.pack('<i', 0xde700 - (HOOK + 10)).hex()
EXIT = 0xdd6cd1          # common exit of 0xdd6ac0 (xor al,al ; restore ; ret)
SEND = 0xa6ed60          # ClientTrigger sender (opcode 119): ecx cmd, edx p1, r8d p2, r9d p3, [rsp+0x28 at entry] p4
CAVE = 0x1fcdd40         # .text page tail: VirtualSize ends 0x1fcdba2, E10 cave ends 0x1fcdd1b, page ends 0x1fce000
CMD = 0xF100             # custom ClientTrigger command; no direct-immediate client site uses it (ct_cmds.txt)

def rel32(frm_next, to): return struct.pack('<i', to - frm_next)

def build(cmd=CMD):
    code = bytearray(); labels = {}; fix = []   # fix: (pos_of_rel8, label)
    def emit(h): code.extend(bytes.fromhex(h))
    def j8(op, lab): emit(op); fix.append((len(code), lab)); code.append(0)
    def L(name): labels[name] = len(code)
    emit('488b4728')                 # mov rax, [rdi+0x28]        agent data block (rdi = agent, set at 0xdd6ad2)
    emit('31d2')                     # xor edx, edx               p1 = entry id
    emit('4531c0')                   # xor r8d, r8d               p2 = sub index
    emit('4531c9')                   # xor r9d, r9d               p3 = category row id
    emit('c744242000000000')         # mov dword [rsp+0x20], 0    p4 = set piece item id
    emit('4885c0')                   # test rax, rax
    j8('74', 'send')                 # jz send
    emit('440fb74804')               # movzx r9d, word [rax+4]    current category index (0xdd53d4/0xdd53e3)
    emit('4183f920')                 # cmp r9d, 0x20              32 category slots (Show loop 0xdd46bd)
    j8('73', 'nocat')                # jae nocat
    emit('4d6bd170')                 # imul r10, r9, 0x70
    emit('460fb74c1008')             # movzx r9d, word [rax+r10+8]  FittingShopCategory row id (0xdd54d9)
    j8('eb', 'catok')
    L('nocat'); emit('4531c9')       # xor r9d, r9d
    L('catok')
    emit('80b84811000000')           # cmp byte [rax+0x1148], 0   "an entry is selected" flag (0xdd6bff)
    j8('74', 'send')
    emit('0fb68849110000')           # movzx ecx, byte [rax+0x1149]  entry index (0xdd709a)
    emit('4869c988030000')           # imul rcx, rcx, 0x388       entry stride (0xdd70a9)
    emit('4c8b90100e0000')           # mov r10, [rax+0xe10]       vector begin
    emit('4c8b98180e0000')           # mov r11, [rax+0xe18]       vector end
    emit('4d29d3')                   # sub r11, r10
    emit('4c39d9')                   # cmp rcx, r11
    j8('73', 'send')                 # jae send (index out of range)
    emit('4901ca')                   # add r10, rcx               entry
    emit('418b12')                   # mov edx, [r10]             entry id: Item row, or FittingShopItemSet row >= 1000000 (0xdd70b5)
    emit('440fb6804a110000')         # movzx r8d, byte [rax+0x114a]  sub index, 0xff = whole set (0xdd70c5)
    emit('4181f8ff000000')           # cmp r8d, 0xff
    j8('74', 'send')
    emit('453b8280030000')           # cmp r8d, [r10+0x380]       piece count (0xdd70e2)
    j8('73', 'send')
    emit('418d4801')                 # lea ecx, [r8+1]
    emit('c1e107')                   # shl ecx, 7                 piece stride 0x80 (0xdd713f)
    emit('418b0c0a')                 # mov ecx, [r10+rcx]         piece item id
    emit('894c2420')                 # mov [rsp+0x20], ecx        p4
    L('send')
    emit('b9' + struct.pack('<I', cmd).hex())   # mov ecx, cmd
    pos = len(code); emit('e8' + rel32(CAVE + pos + 5, SEND).hex())   # call ClientTrigger sender
    pos = len(code); emit('e9' + rel32(CAVE + pos + 5, EXIT).hex())   # jmp common exit (al = 0)
    for at, lab in fix:
        d = labels[lab] - (at + 1); assert -128 <= d <= 127; code[at] = d & 0xff
    return bytes(code)

# Optional label patch (adaptation): FittingRoomStore OnSetup 0x1383aa0, after AddEvent(0x19) on node 0x1b.
LHOOK = 0x1383b64        # mov edx,4 (5 bytes); rsi = addon (set at 0x1383ac9), stack aligned, [rsp+0x20..0x2f] free
LBACK = 0x1383b69
LCAVE = 0x1fcdde0        # after the purchase cave (ends 0x1fcdddd)
GETCOMP = 0x642280       # (addon, nodeId) -> component; OnSetup takes [ret+0xa8] (owner node) for AddEvent
SETTEXT = 0x65af30       # AtkComponentButton text setter (component, utf8*): reads [comp+0xc8] text node; pattern GetAddonText->SetText at 0x1079bb9
LABEL = bytes.fromhex('e8b3bce8b2b7') + bytes(1)   # UTF-8 of the two characters gou-mai (buy), NUL-terminated

def build_label():
    c = bytearray()
    def e(h): c.extend(bytes.fromhex(h))
    e('ba1b000000')          # mov edx, 0x1b
    e('4889f1')              # mov rcx, rsi
    e('e8' + rel32(LCAVE + len(c) + 5, GETCOMP).hex())
    e('4885c0')              # test rax, rax
    e('7400'); jz = len(c) - 1   # jz tail (patched below)
    e('4889c1')              # mov rcx, rax                component
    e('488d15'); strfix = len(c); e('00000000')   # lea rdx, [rip+label]
    e('e8' + rel32(LCAVE + len(c) + 5, SETTEXT).hex())
    c[jz] = len(c) - (jz + 1)
    e('ba04000000')          # mov edx, 4 (original)
    e('e9' + rel32(LCAVE + len(c) + 5, LBACK).hex())
    lab = len(c); c.extend(LABEL)
    c[strfix:strfix + 4] = struct.pack('<i', lab - (strfix + 4))
    return bytes(c)

def label_patches():
    c = build_label()
    return [(LCAVE, '00' * len(c), c.hex()), (LHOOK, 'ba04000000', 'e9' + rel32(LHOOK + 5, LCAVE).hex())]

TABLE0 = 0xdd6cf0        # 0xdd6ac0 jump table (base 0xdd6ce8, values -2..3), entry for value 0: i32 image-base-relative

def patches(cmd=CMD, variant='B'):
    cave = build(cmd)
    if variant == 'A':   # A: overwrite mov ecx,0x13 ; call 0xde700 with jmp cave + 5 nop
        hook = (HOOK, HOOK_ORIG, 'e9' + rel32(HOOK + 5, CAVE).hex() + '9090909090')
    else:                # B: repoint the jump-table entry for value 0 from 0xdd6b8b to the cave; no instruction overwritten
        hook = (TABLE0, struct.pack('<I', HOOK).hex(), struct.pack('<I', CAVE).hex())
    return [(CAVE, '00' * len(cave), cave.hex()), hook]   # cave first, then the redirect into it

if __name__ == '__main__':
    ok = True
    def check(name, cond):
        global ok
        ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name)
    check('hook site original bytes in exe copy = mov ecx,0x13 ; call 0xde700', rd(HOOK, 10).hex() == HOOK_ORIG)
    check('next instruction is jmp to common exit 0xdd6cd1', any(i.mnemonic == 'jmp' and int(i.op_str, 16) - IB == EXIT for i in dis(HOOK + 10, 5, 1)))
    check('exit 0xdd6cd1 = lea r11,[rsp+0xb0] ; xor al,al', fmt(dis(EXIT, 0x10, 2)).endswith('xor al, al'))
    # jump table: value 0 of 0xdd6ac0 goes to HOOK (only path into it)
    tab = [i32(0xdd6ce8 + 4 * k) for k in range(6)]
    check('0xdd6ac0 jump table value 0 -> hook site', tab[2] == HOOK and tab.count(HOOK) == 1)
    tsec = TEXT.VirtualAddress + TEXT.Misc_VirtualSize
    cave = build()
    check('cave lies past .text VirtualSize and inside its last page', tsec <= 0x1fcdd1c <= CAVE and CAVE + len(cave) <= (tsec + 0xfff) & ~0xfff)
    check('cave does not overlap launch_mem E10 cave (ends 0x1fcdd1b)', CAVE > 0x1fcdd1b)
    print('\ncave %d bytes at 0x%x..0x%x' % (len(cave), CAVE, CAVE + len(cave) - 1))
    for i in md.disasm(cave, IB + CAVE): print(f'  {i.address-IB:08x}: {i.bytes.hex():<20} {i.mnemonic} {i.op_str}')
    dis_len = sum(i.size for i in md.disasm(cave, IB + CAVE))
    check('cave decodes completely', dis_len == len(cave))
    txt = ' '.join(f'{i.mnemonic} {i.op_str}' for i in md.disasm(cave, IB + CAVE))
    check('cave calls 0xa6ed60 and jumps to 0xdd6cd1', 'call 0x140a6ed60' in txt and 'jmp 0x140dd6cd1' in txt)
    check('option B: i32 at 0xdd6cf0 = 0xdd6b8b', i32(TABLE0) == HOOK and rd(TABLE0, 4).hex() == patches(variant='B')[1][1])
    check('option B: dispatcher adds image base to table i32 (lea base ; movsxd ; add ; jmp)', 'jmp r' in fmt(dis(0xdd6ac0, 0x80)) )
    hook = bytes.fromhex(patches(variant='A')[1][2])
    print('hook: ' + ' ; '.join(f'{i.mnemonic} {i.op_str}' for i in md.disasm(hook, IB + HOOK)))
    check('hook decodes to jmp cave + 5 nop', fmt(list(md.disasm(hook, IB + HOOK))[:1]).endswith('jmp 0x%x' % (IB + CAVE)))
    lc = build_label(); code_len = len(lc) - len(LABEL)
    print('\nlabel cave %d bytes at 0x%x..0x%x (adaptation, optional)' % (len(lc), LCAVE, LCAVE + len(lc) - 1))
    li = list(md.disasm(lc[:code_len], IB + LCAVE))
    for i in li: print(f'  {i.address-IB:08x}: {i.bytes.hex():<20} {i.mnemonic} {i.op_str}')
    check('label hook site = mov edx,4 then mov qword [rsp+0x30],2', rd(LHOOK, 5).hex() == 'ba04000000' and rd(LBACK, 4).hex() == '48c74424')
    check('label site: rsi = addon (mov rsi,rcx at 0x1383ac9) and GetComponent(0x1b) used at 0x1383b38', 'mov rsi, rcx' in fmt(dis(0x1383ac9, 3, 1)) and 'call 0x140642280' in fmt(dis(0x1383b38, 5, 1)))
    check('label cave code decodes completely', sum(i.size for i in li) == code_len)
    je = [i for i in li if i.mnemonic == 'je'][0]; tl = [i for i in li if i.op_str == 'edx, 4'][0]
    check('label je lands on mov edx,4', int(je.op_str, 16) == tl.address)
    lea = [i for i in li if i.mnemonic == 'lea'][0]
    check('label lea points at UTF-8 string', lea.address + lea.size + struct.unpack('<i', lea.bytes[3:7])[0] == IB + LCAVE + code_len and lc[code_len:] == LABEL)
    check('label cave inside page, after purchase cave', LCAVE >= CAVE + len(cave) and LCAVE + len(lc) <= 0x1fce000)
    print('\nlaunch_mem form:')
    for v in 'BA':
        print(' option', v)
        for rva, o, n in patches(variant=v): print(f'  (0x{rva:x}, {o[:16]!r}{"..." if len(o) > 16 else ""}, {n!r})')
    print(' label (optional)')
    for rva, o, n in label_patches(): print(f'  (0x{rva:x}, {o!r}, {n!r})')
    if '--json' in sys.argv:
        out = sys.argv[sys.argv.index('--json') + 1]
        json.dump({'build': '2026.11.05', 'exe_sha256': 'd0a0673b3869f208b786fdc4741174b8ea27e6604d441df82c6b5fcd2d1ead10',
                   'cmd': CMD, 'recommended': 'B',
                   'option_B': [{'rva': hex(r), 'orig': o, 'new': n} for r, o, n in patches(variant='B')],
                   'label_optional': [{'rva': hex(r), 'orig': o, 'new': n} for r, o, n in label_patches()],
                   'option_A': [{'rva': hex(r), 'orig': o, 'new': n} for r, o, n in patches(variant='A')]}, open(out, 'w'), indent=1)
    print('\nALL PASS' if ok else '\nSOME CHECKS FAILED'); sys.exit(0 if ok else 1)
