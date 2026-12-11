"""E21 target (b) continued: quest EXP + required duty clears (TC InstanceContent InstanceClearExp + boss EXP, T1) + the kills the MSQ itself
requires (quest steps killCountPerTarget, per-kill EXP of the rules' original-front-exp-v3 table converted to original units), for one class.
Prints the end level and, if below 50, the mob EXP factor that would close the gap with those quest kills alone, and the number of extra
at-level kills needed at factor 1."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
t = json.load(open(ROOT / 'data/original-client/quests/quest-exp.json', encoding='utf-8'))
tn = t['expToNext']; sc = t['scaledQuestXp']; qm = t['questExpModifier']
d = json.load(open(ROOT / 'data/original-client/quests/msq-arr.json', encoding='utf-8'))
v3 = json.load(open(ROOT / 'data/original-client/monster-hp-v3.json', encoding='utf-8'))['expPerKillAtLevel']
q = {x['questId']: x for x in d['quests']}
# InstanceContent.InstanceClearExp (T1, read 2026-12-08). BossExp[0..4] + FinalBossExp add up to exactly this value in rows 4/2/3/1/6/8/11
# (e.g. 3 x 3525 + 12925 = 23500), so they are read as its split per boss, not an extra (INFERRED). Trials (20001-20003) have 0.
DUTY = {4: 23500, 2: 24500, 3: 30300, 20001: 0, 1: 40500, 6: 48800, 8: 59900, 20002: 0, 11: 94200, 20003: 0, 15: 135900, 86: 135900}
FACTOR = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0          # mob EXP factor (original-front-mob-exp-factor-v1)
EXTRA = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0           # incidental at-level kills per quest (besides the quest's own kills)
def kill_orig(level):   # rules per-kill EXP (career units, ToNext = 100 L) -> original units at that level
    return FACTOR * v3[str(min(50, level))] / (100 * level) * tn[level - 1]
for city, route in d['routes'].items():
    route = route[:route.index(70058) + 1]
    lvl, exp = 1, 0; kills = 0; killExp = 0; dutyExp = 0; questExp = 0
    def add(x):
        global lvl, exp
        exp += x
        while lvl < 60 and exp >= tn[lvl - 1]:
            exp -= tn[lvl - 1]; lvl += 1
    for qid in route:
        x = q[qid]; L = max(1, x['level'])
        for st in x['steps']:
            if 'kill' in st:
                kc = st.get('killCountPerTarget'); n = sum(int(c or 0) for c in kc) if isinstance(kc, list) else sum(kc.values()) if isinstance(kc, dict) else int(kc or 1) * max(1, len(st['kill']))
                for _ in range(int(n)):
                    g = kill_orig(max(lvl, 1)); kills += 1; killExp += g; add(g)
        for inst in x.get('instances') or []:
            g = DUTY.get(inst['instanceContentId'], 0); dutyExp += g; add(g)
        g = (x['rewards'].get('expFactor') or 0) * sc[L - 1] * qm[L - 1] // 100; questExp += g; add(g)
        extra_acc = globals().setdefault('extra_acc', 0.0) + EXTRA; n2 = int(extra_acc); globals()['extra_acc'] = extra_acc - n2
        for _ in range(n2):
            g2 = kill_orig(max(lvl, 1)); kills += 1; killExp += g2; add(g2)
    need = sum(tn[l - 1] for l in range(lvl, 50)) - exp if lvl < 50 else 0
    per49 = kill_orig(min(lvl, 49))
    print(f'factor x{FACTOR} extra {EXTRA}/quest | {city}: quest {questExp:,} + duties {dutyExp:,} + {kills} quest kills {round(killExp):,} -> Lv{lvl} (+{round(exp):,}); '
          f'to Lv50 needs {round(need):,} more = {round(need / per49) if per49 else 0} more at-level kills at this factor, '
          f'or a mob-EXP factor x{(killExp + need) / killExp if killExp else 0:.1f} on the quest kills alone')
