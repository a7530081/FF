# Who consults the unlock-link bitmask (UIState+0x19e2c = 0x2959a3c, filled from PlayerSetup 0x363 / ACS 41):
# callers of IsUnlockLinkUnlocked 0xa4c310, IsUnlockLinkUnlockedOrQuestCompleted 0xa4c340, setter 0xa4c290,
# QuestManager.IsQuestComplete 0xc6c500; plus every direct rip reference to the bitmask. MEASURED-STATIC.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _q import *
T = {0xa4c310: 'IsUnlockLinkUnlocked', 0xa4c340: 'IsUnlockLinkUnlockedOrQuestCompleted', 0xa4c290: 'SetUnlockLink(ACS41)', 0xc6c500: 'IsQuestComplete'}
res = callers_many(list(T))
out = []
for t, n in T.items():
    fs = sorted({(func_of(a)[0] if func_of(a) else a) for a, k in res[t]})
    out.append(f'{n} {t:x}: {len(res[t])} sites in {len(fs)} fns: ' + ' '.join(f'{f:x}' for f in fs))
refs = ripscan([(0x2959a3c, 0x2959a3c + 0x5c)])
out.append(f'direct rip refs to UnlockLinks 0x2959a3c..+0x5c: {len(refs)}')
for a, f, t, s in refs:
    out.append(f'  {a:x} fn={f:x} +{t-0x2959a3c:#x} {s}')
save('q12_unlock_callers.txt', '\n'.join(out) + '\n'); print('\n'.join(out[:6])); print(len(refs))
