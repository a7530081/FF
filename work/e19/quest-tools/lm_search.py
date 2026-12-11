# Read-only LogMessage search (same reader as work/event-re/sheets_probe.py). E19: a generic "not available now" row for unsupported quests.
import sys
sys.path.insert(0, 'D:/Download/remake/work/original-client-run/sheets')
from _s import rd
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
lm = rd('LogMessage')
def txt(r):
    return ' | '.join(v.replace('\n', ' ')[:160] for v in r.values() if isinstance(v, str) and v)
keys = sys.argv[1:]
for i, r in lm.rows.items():
    t = txt(r)
    if any(k in t for k in keys) and len(t) < 200:
        print(i, t)
