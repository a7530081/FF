# automove: every call to SetCondition 0xc871c0(cond 0x295b890, idx edx, value r8b) with the idx/value
# recovered from the preceding instructions (best effort; read-only).
import sys, re, struct
sys.path.insert(0, r'D:\Download\remake\work\original-client-study')
from e2_pe import *
lo, hi = text_range(); t0 = rva2off(lo); seg = data[t0:t0 + TEXT.SizeOfRawData]
T = 0xc871c0
for m in re.finditer(rb'[\xe8\xe9]', seg):
    o = m.start()
    if o + 5 > len(seg): break
    if lo + o + 5 + struct.unpack_from('<i', seg, o + 1)[0] != T: continue
    site = lo + o; idx = val = None
    ins = dis(site - 40, 40)
    # keep only instructions that end exactly at the site
    chain = [i for i in ins if i.address - IB < site]
    if not chain or chain[-1].address - IB + chain[-1].size != site:
        ins = dis(site - 30, 30); chain = [i for i in ins if i.address - IB < site]
    for i in chain:
        s = i.op_str
        if i.mnemonic == 'mov' and s.startswith('edx, 0x'): idx = int(s.split(',')[1], 16)
        if i.mnemonic == 'lea' and s.startswith('edx, [r') and '+ 0x' in s: idx = ('lea', s)
        if i.mnemonic in ('mov',) and s.startswith(('r8b, ', 'r8d, ')): val = s.split(', ')[1]
        if i.mnemonic == 'xor' and s.startswith('r8d, r8d'): val = '0'
        if i.mnemonic == 'movzx' and s.startswith('r8d'): val = s.split(', ')[1]
    f = func_of(site)
    print(f'{site:08x} func {f[0] if f else 0:08x} {"call" if seg[o]==0xe8 else "jmp "} idx={idx if not isinstance(idx,int) else hex(idx)+"("+str(idx)+")"} val={val}')
