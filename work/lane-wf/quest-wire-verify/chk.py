import sys, json, hashlib
sys.path.insert(0,"D:/Download/remake/work/lane-attune"); from _pe import *
print('exe sha256', hashlib.sha256(open(EXE,'rb').read()).hexdigest())
j = json.load(open('D:/Download/remake/work/lane-wf/quest-wire/out/autoadvance_patches.json'))
for p in j['patches']:
    rva = int(p['rva'], 16); orig = bytes.fromhex(p['orig']); new = bytes.fromhex(p['new'])
    ok = rd(rva, len(orig)) == orig
    print(p['name'], hex(rva), 'orig match', ok, 'len', len(orig), len(new), p['len'])
    for i in md.disasm(new, IB + rva):
        print('    %08x: %s %s' % (i.address - IB, i.mnemonic, i.op_str))
