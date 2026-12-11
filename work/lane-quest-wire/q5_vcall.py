# Sites that call a virtual at a given vtable byte offset (call qword ptr [reg + OFF]) and show the 0x40 bytes before
# (to see r9 = item block for the scene-return vfunc). MEASURED-STATIC. Usage: q5_vcall.py 0x148 [filter_fn_hex...]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _q import *
from _lf import _seg
OFF = int(sys.argv[1], 16)
lo, seg = _seg()
pats = []
# FF 50 xx (disp8) / FF 90 xx xx xx xx (disp32) with reg rax..rdi (mod r/m)
out = []
for m in re.finditer(rb'\xff[\x90-\x97]' + re.escape(struct.pack('<I', OFF)) if OFF > 0x7f else rb'\xff[\x50-\x57]' + bytes([OFF]), seg):
    a = lo + m.start()
    i = dis(a, 8, 1)
    if not i or i[0].mnemonic != 'call': continue
    f = func_of(a)
    out.append(f'== {a:x} fn={f[0] if f else 0:x}\n' + dfunc(a - 0x40, 0x46))
save(f'q5_vcall_{OFF:x}.txt', '\n'.join(out) + '\n'); print(len(out))
