# Find Lua binding name strings in the exe and the code that references them (registration sites -> C function pointers).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _q import *
NAMES = sys.argv[1:] or ['NpcTrade', 'CancelNpcTrade', 'QuestReward', 'QuestCompleted', 'QuestAccepted', 'QuestOffer',
         'NPC_TRADE_INVENTORY_MODE_EVENT', 'NPC_TRADE_INVENTORY_MODE_NORMAL', 'GetEventItems']
def sec_of(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + s.Misc_VirtualSize:
            return s.Name.rstrip(b'\0').decode()
out = []
for n in NAMES:
    for m in re.finditer(re.escape(n.encode()) + b'\0', data):
        off = m.start()
        if data[off - 1:off] not in (b'\0',):
            continue
        rva = off2rva(off)
        refs = ripscan([(rva, rva + 1)])
        out.append(f'{n} str@{rva:x} ({sec_of(rva)}) refs=' + ' '.join(f'{a:x}(fn {f:x})' for a, f, t, s in refs))
save('q2_luanames.txt', '\n'.join(out) + '\n'); print('\n'.join(out))
