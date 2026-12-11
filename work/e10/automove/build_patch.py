# automove: build + verify the E10 auto-move patch bytes (static only; never launches anything).
# ActorControl(Self) category 0x751 = native Character::MoveTo for the local player, 0x752 = native StopMovement.
# Hook: the dispatcher's 'ja 0xa80fc1' at 0xa73e3d (categories 0x73d..0x76b -> default case) is retargeted to a cave.
import sys, struct
sys.path.insert(0, r'D:\Download\remake\work\original-client-study')
from e2_pe import *

CAVE = 0x1fcdc80          # .text page tail; E10 cave 0x1fcdbb0..0x1fcdc0e, E5 A 0x1fcdc20..0x1fcdc39, E5 B 0x1fcdc60..0x1fcdc76
HOOK = 0xa73e3d           # 0f 87 7e d1 00 00  ja 0xa80fc1
DEFAULT = 0xa80fc1        # AC default case (unknown categories)
EXIT = 0xa81153           # AC handled exit (same target the E4/E10 stubs use)
LOCALPLAYER = 0x2918af0   # Control+0x76a0 local player GameObject*, read by IsLocalPlayer 0x853320
MOVETO = 0x8c1ed0         # Character::MoveTo(chara, x, y, z, rot, MoveParams* = NULL)
STOP = 0x1704b00          # Mover::StopMovement(chara+0x1f0, dl)

code = bytearray(); fix = []; labels = {}
def here(): return CAVE + len(code)
def emit(b): code.extend(bytes.fromhex(b) if isinstance(b, str) else b)
def rel32(op, target):    # op bytes then rel32 to absolute RVA target
    emit(op); fix.append((len(code), target, 'abs')); emit('00000000')
def rel32lbl(op, lbl):
    emit(op); fix.append((len(code), lbl, 'lbl')); emit('00000000')
def ripdisp(op, target, tail=b''):   # op contains modrm with rip; disp then optional tail
    emit(op); fix.append((len(code), target, 'abs', len(tail))); emit('00000000'); emit(tail)
def label(n): labels[n] = here()

emit('81fb51070000')            # cmp ebx,0x751
rel32lbl('0f84', 'MOVE')        # je MOVE
emit('81fb52070000')            # cmp ebx,0x752
rel32lbl('0f84', 'STOP')        # je STOP
rel32('e9', DEFAULT)            # jmp 0xa80fc1 (unchanged behaviour for every other category)
label('MOVE')
emit('4d85f6')                  # test r14,r14
rel32lbl('0f84', 'EXIT')
ripdisp('488b05', LOCALPLAYER)  # mov rax,[LocalPlayer]
emit('4c39f0')                  # cmp rax,r14
rel32lbl('0f85', 'EXIT')
emit('f30f104c2470')            # movss xmm1,[rsp+0x70]  p1 = x (float bits)
emit('f30f10542478')            # movss xmm2,[rsp+0x78]  p2 = y
emit('f30f105d80')              # movss xmm3,[rbp-0x80]  p3 = z
emit('8b4588')                  # mov eax,[rbp-0x78]     p4 = rotation (float bits, radians)
emit('89442420')                # mov [rsp+0x20],eax     arg5 rot
emit('48c744242800000000')      # mov qword [rsp+0x28],0 arg6 MoveParams* = NULL (defaults: run)
emit('4c89f1')                  # mov rcx,r14
ripdisp('488d05', EXIT)         # lea rax,[0xa81153]
emit('50')                      # push rax   (return address inside the dispatcher -> unwind info stays valid)
rel32('e9', MOVETO)             # jmp Character::MoveTo
label('STOP')
emit('4d85f6')
rel32lbl('0f84', 'EXIT')
ripdisp('488b05', LOCALPLAYER)
emit('4c39f0')
rel32lbl('0f85', 'EXIT')
emit('498d8ef0010000')          # lea rcx,[r14+0x1f0]
emit('31d2')                    # xor edx,edx  (same dl as the ActorSetPos path 0x17063f6)
ripdisp('488d05', EXIT)
emit('50')
rel32('e9', STOP)
label('EXIT')
rel32('e9', EXIT)
for f in fix:
    pos, t = f[0], f[1]
    tail = f[3] if len(f) > 3 else 0
    tgt = labels[t] if f[2] == 'lbl' else t
    nxt = CAVE + pos + 4 + tail
    code[pos:pos + 4] = struct.pack('<i', tgt - nxt)
cave = bytes(code)
hook_orig = rd(HOOK, 6)
assert hook_orig.hex() == '0f877ed10000', hook_orig.hex()
assert HOOK + 6 + struct.unpack('<i', hook_orig[2:])[0] == DEFAULT
hook_new = b'\x0f\x87' + struct.pack('<i', CAVE - (HOOK + 6))
end = CAVE + len(cave)
assert 0x1fcdc76 <= CAVE and end <= 0x1fce000, hex(end)
# targets must be real instruction starts with the expected bytes
assert rd(MOVETO, 4).hex() == '40534883', rd(MOVETO, 4).hex()
assert rd(STOP, 5).hex() == '48895c2408'
assert rd(EXIT, 4).hex() == '0f28bc24'
assert rd(DEFAULT, 1).hex() == 'e8'
print('cave', hex(CAVE), '..', hex(end), len(cave), 'bytes')
print('CAVE_HEX =', cave.hex())
print('HOOK', hex(HOOK), hook_orig.hex(), '->', hook_new.hex())
for i in md.disasm(cave, IB + CAVE):
    t = ''
    if i.mnemonic.startswith('j') and i.op_str.startswith('0x'): t = '  ; ->%x' % (int(i.op_str, 16) - IB)
    for o in i.operands:
        if o.type == capstone.x86.X86_OP_MEM and o.mem.base == capstone.x86.X86_REG_RIP:
            t = '  ; [%x]' % (i.address - IB + i.size + o.mem.disp)
    print(f'{i.address-IB:08x}: {i.bytes.hex():<22} {i.mnemonic} {i.op_str}{t}')
for i in md.disasm(hook_new, IB + HOOK): print(f'hook {i.address-IB:08x}: {i.bytes.hex()} {i.mnemonic} {i.op_str}  ; ->{int(i.op_str,16)-IB:x}')
