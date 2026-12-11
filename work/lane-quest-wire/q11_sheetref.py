# Code that fetches rows of a given EXD sheet by root.exl index (mov edx|ecx, <index> shortly before a call):
# lists candidate sites for MountSpeed(641), Warp(235), ChocoboTaxi(202), ChocoboTaxiStand(203), Emote(181),
# GeneralAction(104), Achievement(209), EventItem(124). MEASURED-STATIC (candidates; context dumped for the first ones).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _q import *
from _lf import _seg
lo, seg = _seg()
IDX = {'MountSpeed': 641, 'Warp': 235, 'WarpCondition': 236, 'ChocoboTaxi': 202, 'ChocoboTaxiStand': 203}
if len(sys.argv) > 1:
    IDX = {a.split('=')[0]: int(a.split('=')[1]) for a in sys.argv[1:]}
out = []
for name, ix in IDX.items():
    for reg in (b'\xba', b'\xb9'):  # mov edx, imm32 / mov ecx, imm32
        for m in re.finditer(re.escape(reg + struct.pack('<I', ix)), seg):
            p = lo + m.start()
            ins = dis(p, 0x28, 6)
            if not ins or ins[0].address - IB != p: continue
            call = next((i for i in ins[1:] if i.mnemonic in ('call', 'jmp')), None)
            if call is None: continue
            f = func_of(p)
            out.append(f'{name}({ix}) {"edx" if reg == b"\xba" else "ecx"} at {p:x} fn={f[0] if f else 0:x} -> {call.mnemonic} {call.op_str}')
save('q11_sheetref.txt', '\n'.join(out) + '\n'); print('\n'.join(out))
