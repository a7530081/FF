"""E24 check (owner: Sastasha humanoids spawned naked): every BNpcBase placed by data/original-client/spawns (top level and
encounters/) has a row in data/original-client/bnpc-models.json (the front spawns ModelChara 0 = a bare human when it has none),
and every humanoid base (ModelChara 0 or ModelChara Type 1/2) whose TC row has NpcEquip carries gear. Humanoid bases whose
NpcEquip is 0 are listed as gaps (no equipment in the sheet). Usage: python -B check_bnpc_models.py [models.json]"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
models = json.loads((Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'data/original-client/bnpc-models.json').read_text('utf-8'))['bases']
placed = {}


def walk(o, f):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == 'bnpcBase' and isinstance(v, dict) and isinstance(v.get('value', v.get('id')), int):
                placed.setdefault(v.get('value', v.get('id')), set()).add(f)
            elif k == 'bnpcBase' and isinstance(v, int):
                placed.setdefault(v, set()).add(f)
            else:
                walk(v, f)
    elif isinstance(o, list):
        for v in o:
            walk(v, f)


spawns = ROOT / 'data/original-client/spawns'
for f in sorted(list(spawns.glob('[0-9]*.json')) + list((spawns / 'encounters').glob('*.json'))):
    walk(json.loads(f.read_text('utf-8')), f.relative_to(spawns).as_posix())
missing = sorted(b for b in placed if str(b) not in models)
humanoid = {b: models[str(b)] for b in placed if str(b) in models and (models[str(b)].get('modelChara') == 0 or models[str(b)].get('modelType') in (1, 2))}
no_gear_with_equip = sorted(b for b, m in humanoid.items() if m.get('npcEquip') and not any(m.get('gear') or []) and not m.get('main'))
no_equip_row = sorted(b for b, m in humanoid.items() if not m.get('npcEquip'))
print('placed bases %d; missing from bnpc-models.json %d %s' % (len(placed), len(missing), missing[:20]))
print('humanoid bases %d; with NpcEquip but no gear %d %s' % (len(humanoid), len(no_gear_with_equip), no_gear_with_equip[:20]))
print('GAP humanoid bases with NpcEquip 0 in the TC sheet (spawn without equipment): %d' % len(no_equip_row))
for b in no_equip_row:
    print('   BNpcBase %d ModelChara %s type %s in %s' % (b, humanoid[b].get('modelChara'), humanoid[b].get('modelType'), ', '.join(sorted(placed[b]))[:120]))
ok = not missing and not no_gear_with_equip
print('CHECK %s' % ('PASS' if ok else 'FAIL'))
sys.exit(0 if ok else 1)
