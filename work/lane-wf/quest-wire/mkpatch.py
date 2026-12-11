# Build + self-check the TEST-ONLY auto-advance patch table (never applied here; for the main lane's launch_mem on a disposable run).
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _x import *
PUSHBOOL, PUSHINT = 0x17de4b0, 0x17de5f0
def call(at, tgt): return b'\xe8' + struct.pack('<i', tgt - (at + 5))
def jmp8(at, tgt):
    d = tgt - (at + 2); assert -128 <= d < 128; return b'\xeb' + struct.pack('<b', d)
P = []
def add(name, rva, new, why):
    old = bytes(rd(rva, len(new)))
    P.append(dict(name=name, rva='%#x' % rva, orig=old.hex(), new=new.hex(), len=len(new), why=why))
ret0 = bytes.fromhex('31c0c3')
add('Talk -> returns 0 values at once', 0x16c7180, ret0, 'actor:Talk no longer opens the Talk window nor yields')
add('SystemTalk -> returns 0 values at once', 0x16c71e0, ret0, 'scene:SystemTalk no-op')
b = bytes.fromhex('488b4c2428') + bytes.fromhex('ba01000000'); a = 0xc6e2d3 + len(b)
b += call(a, PUSHBOOL); a += 5; b += bytes.fromhex('b801000000'); a += 5; b += jmp8(a, 0xc6e33b)
add('QuestOffer -> true without the JournalAccept window', 0xc6e2d3, b, 'lua_pushboolean(L,1); return 1 through the function epilogue at 0xc6e33b')
b = bytes.fromhex('488b4c2428') + bytes.fromhex('ba01000000'); a = 0xc6e553 + len(b)
b += call(a, PUSHBOOL); a += 5; b += bytes.fromhex('488b4c2428') + bytes.fromhex('31d2'); a += 7
b += call(a, PUSHINT); a += 5; b += bytes.fromhex('b802000000'); a += 5; b += jmp8(a, 0xc6e5bb)
add('QuestReward -> (true, 0) without the JournalResult window', 0xc6e553, b, 'pushboolean 1, pushinteger 0, return 2 through the epilogue at 0xc6e5bb; only valid for quests without optional rewards')
b = bytes.fromhex('4883ec28') + bytes.fromhex('ba01000000'); a = 0x16c7270 + len(b)
b += call(a, PUSHBOOL); a += 5; b += bytes.fromhex('b801000000') + bytes.fromhex('4883c428') + b'\xc3'
add('YesNo -> true without the dialog', 0x16c7270, b, 'pushboolean 1; return 1 (function body + int3 padding up to 0x16c72a0 is 0x30 bytes)')
for p in P:
    r = int(p['rva'], 16); print(p['name'], p['rva'], 'len', p['len']); print('   orig', p['orig']); print('   new ', p['new'])
    for i in md.disasm(bytes.fromhex(p['new']), IB + r):
        print('      %x: %s %s' % (i.address - IB, i.mnemonic, i.op_str))
json.dump(dict(label='TEST-ONLY auto-advance patch for zero-input quest runs; INFERRED design, never executed; exe sha256 d0a0673b...', patches=P),
          open(os.path.join(OUTD, 'autoadvance_patches.json'), 'w', encoding='utf-8'), indent=1)
