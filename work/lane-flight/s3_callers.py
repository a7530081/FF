# Step 3: direct callers of the flight / aether-current / pillion functions and the ActorControl category (table 0xa811a4,
# work/original-client-study/e3_acs_live.json) whose case entry is the nearest preceding one inside handler 0xa73d80.
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lf import *
sys.stdout.reconfigure(encoding='utf-8')
ACS = {int(k): int(v, 16) for k, v in json.load(open(os.path.join(HERE, '..', 'original-client-study', 'e3_acs_live.json'))).items()}
ent = sorted((v, k) for k, v in ACS.items())
T = {
    0x9e46a0: 'PlayerState.SetCanFly(+0x5e9)',
    0x9e4270: 'PlayerState.SetAetherCurrentZoneComplete(+0x5d1..)',
    0x9e4340: 'PlayerState.SetAetherCurrentByte(+0x599..)',
    0x9e42e0: 'PlayerState.IsAetherCurrentZoneComplete',
    0xa33430: 'BattleChara.RidePillion',
    0x17222f0: 'Control.GetFlightAllowedStatus',
    0x17066d0: 'MoveController.IsFlying',
    0x1707270: 'MoveController.IsDiving',
    0xa4dfd0: 'UIState.GetIsAirDismountable',
    0x866880: 'MountContainer.CreateAndSetupMount',
}
res = callers_many(list(T))
for t, name in T.items():
    print(f'== {t:x} {name}: {len(res[t])} direct call/jmp sites')
    for site, kind in res[t]:
        f = func_of(site)
        cat = ''
        if 0xa73d80 <= site < 0xa81200:
            prev = [k for v, k in ent if v <= site]
            pv = [v for v, k in ent if v <= site]
            if prev:
                cat = f'  AC-case~{prev[-1]} (entry {pv[-1]:x})'
        print(f'  {site:08x} {kind} fn={(f[0] if f else 0):x}{cat}')
