# Who sets the trait / action-unlock cache dirty bytes (PlayerState 0x2940648 +0x8c0 traits, +0x8c1 actions)?
# Byte-pattern scan of .text for 'mov byte ptr [reg + 0x8c0/0x8c1], imm' and rip refs to 0x2940f08/0x2940f09. -> dirty.json
import sys, os, json, re; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
from _lf import _seg
lo, seg = _seg(); out = []
for disp in (0x8c0, 0x8c1):
    pat = re.compile(rb'[\x40-\x4f]?\xc6[\x80-\x87]' + struct.pack('<I', disp), re.S)
    for m in pat.finditer(seg):
        a = lo + m.start(); ins = dis(a, 16, 1)
        if ins and f'{disp:#x}]' in ins[0].op_str:
            f = func_of(a); out.append(dict(at=hex(a), fn=hex(f[0]) if f else None, ins=f'{ins[0].mnemonic} {ins[0].op_str}'))
for st, fn, t, txt in ripscan([(0x2940f08, 0x2940f0a)]):
    out.append(dict(at=hex(st), fn=hex(fn), ins=txt, rip=hex(t)))
json.dump(out, open(os.path.join(LG,'dirty.json'),'w'), indent=1)
for o in out: print(o)
# second pass: any instruction whose memory operand is [reg + 0x8c0] / [reg + 0x8c1] (word writes, reg sources)
pat = re.compile(rb'(?:\x66)?[\x40-\x4f]?[\x88\x89\xc6\xc7][\x80-\x87\x88-\x8f\x90-\x97\x98-\x9f\xa0-\xa7\xa8-\xaf\xb0-\xb7\xb8-\xbf]\xc0\x08\x00\x00', re.S)
more = []
for m in pat.finditer(seg):
    for back in (0,):
        a = lo + m.start(); ins = dis(a, 16, 1)
        if ins and ('0x8c0]' in ins[0].op_str or '0x8c1]' in ins[0].op_str) and ins[0].op_str.split(',')[0].strip().endswith(']'):
            f = func_of(a); more.append(dict(at=hex(a), fn=hex(f[0]) if f else None, ins=f'{ins[0].mnemonic} {ins[0].op_str}'))
for o in more: print('W', o)
json.dump(out + more, open(os.path.join(LG,'dirty.json'),'w'), indent=1)
