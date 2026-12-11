# Project-side coverage: resources declared by data/jobs/curated/*.kit.json (read-only) -> kits_resources.json
import json, glob, os, sys
sys.stdout.reconfigure(encoding='utf-8')
LG = os.path.dirname(os.path.abspath(__file__))
def find(o):
    if isinstance(o, dict):
        if isinstance(o.get('resources'), list): return o['resources']
        for v in o.values():
            r = find(v)
            if r is not None: return r
    return None
out = {}
for f in sorted(glob.glob('D:/Download/remake/data/jobs/curated/*.kit.json')):
    d = json.load(open(f, encoding='utf-8')); rs = find(d) or []
    out[os.path.basename(f)] = rs
    print(os.path.basename(f), [(r.get('id'), {k: v for k, v in r.items() if k in ('maximum','maximumByLevel','requiresAbility','unlockLevel','gainOn','decay','max')}) for r in rs])
json.dump(out, open(os.path.join(LG, 'kits_resources.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
