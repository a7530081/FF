# list Lua method registrations (lea r9,func ; ... lea r8,name ; call 0x5bb950) in a registration function
import sys, os, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'original-client-study'))
from e2_pe import *
def cstr(r):
    o = rva2off(r); e = data.index(b'\0', o); return data[o:e].decode('latin1')
def regs(f0, f1):
    last_r9 = None; out = []
    for i in dis(f0, f1 - f0):
        if i.mnemonic == 'lea' and i.op_str.startswith('r9, [rip'):
            last_r9 = i.address - IB + i.size + int(i.op_str.split('0x')[-1].rstrip(']'), 16) * (1 if '+' in i.op_str else -1)
        elif i.mnemonic == 'lea' and i.op_str.startswith('r8, [rip'):
            nm = i.address - IB + i.size + int(i.op_str.split('0x')[-1].rstrip(']'), 16) * (1 if '+' in i.op_str else -1)
            out.append((cstr(nm), last_r9))
    return out
def thunk_vcall(t):
    s = []
    for i in dis(t, 0x80, 30):
        s.append(f'{i.mnemonic} {i.op_str}')
        if i.mnemonic in ('ret', 'jmp') : break
    return ' ; '.join(s)
if __name__ == '__main__':
    f0, f1 = int(sys.argv[1], 16), int(sys.argv[2], 16)
    for nm, fn in regs(f0, f1):
        print(nm, fn and hex(fn))
