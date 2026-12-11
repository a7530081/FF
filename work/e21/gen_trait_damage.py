"""E21: data/original-client/trait-damage.json - the Maim and Mend family (TC Trait rows named 技能效果提高 / 技能效果提高II: ClassJob col 3,
ClassJobCategory col 4, Level col 5, Value col 7 = percent; T1, read-only sheet). Used by PlayerStatPipeline as the damage trait multiplier
(1 + value/100 of the highest learned row). Run: work/original-client-study/venv/Scripts/python.exe -B work/e21/gen_trait_damage.py"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools' / 'story'))
import _msq_schema as S
t = S.read(Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd'), 'Trait', None)
prog = json.load(open(ROOT / 'data/original-client/thm-progression.json', encoding='utf-8'))
abbr = {int(k): v['abbreviation'] for k, v in prog['classJobs'].items()}
PARENT = {'PLD': 'GLA', 'MNK': 'PGL', 'WAR': 'MRD', 'DRG': 'LNC', 'BRD': 'ARC', 'WHM': 'CNJ', 'BLM': 'THM', 'SMN': 'ACN', 'SCH': 'ACN', 'NIN': 'ROG'}
rows = {}
for k, v in t.items():
    if str(v['Column0']).startswith('技能效果提高') and v['Column3'] in abbr and v['Column7']:
        rows.setdefault(abbr[v['Column3']], []).append({'trait': k, 'name': v['Column0'], 'level': v['Column5'], 'percent': v['Column7']})
for j, p in PARENT.items():
    if j not in rows and p in rows:
        rows[j] = rows[p]
out = {'schema': 'original-client-trait-damage-v1', 'tier': 'T1 TC Trait sheet (name, ClassJob, Level, Value); job inherits its base class rows (INFERRED from ClassJobCategory)',
       'rule': 'multiplier = 1 + percent/100 of the highest row with level <= L', 'jobs': {j: sorted(r, key=lambda x: x['level']) for j, r in sorted(rows.items())}}
json.dump(out, open(ROOT / 'data/original-client/trait-damage.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print({j: [(x['level'], x['percent']) for x in r] for j, r in out['jobs'].items()})
