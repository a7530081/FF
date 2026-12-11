# Step 1: flight gate globals. Dumps IsAetherCurrentZoneComplete fully and lists every rip-relative reference to the
# globals tested in Control.GetFlightAllowedStatus 0x17222f0 (MEASURED by sigscan_all.tsv in work/travel-re).
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lf import *
sys.stdout.reconfigure(encoding='utf-8')
print('== IsAetherCurrentZoneComplete 0x9e42e0 (+ next fn)')
print(dfunc(0x9e42e0, 0xa0))
G = {'canfly_2940c31': (0x2940c31, 0x2940c32), 'gate_2940648': (0x2940648, 0x2940649),
     'terr_272940e_10': (0x272940e, 0x2729411)}
for k, (a, b) in G.items():
    print(f'== refs {k} [{a:x},{b:x})')
    for st, f, t, s in ripscan([(a, b)]):
        print(f'  {st:08x} fn={f:x} tgt={t:x} {s}')
