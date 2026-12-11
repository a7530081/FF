"""Compare rules ability data (data/jobs/*.json) cast/gcd/cooldown/charges against the TC sheet rows in data/original-client (read-only)."""
import glob, json, os, sys
sys.stdout.reconfigure(encoding='utf-8')
root = sys.argv[1]
sheet = {}
for f in [os.path.join(root, 'data/original-client/thm-progression.json')] + glob.glob(os.path.join(root, 'data/original-client/progression/*.json')):
    if f.endswith('later-jobs.json'): continue
    for r in json.load(open(f, encoding='utf-8'))['actions']:
        sheet.setdefault(int(r['actionId']), r)
def walk(o):
    if isinstance(o, dict):
        if 'id' in o and 'sourceActionIds' in o: yield o
        for v in o.values(): yield from walk(v)
    elif isinstance(o, list):
        for v in o: yield from walk(v)
rows = []
for f in sorted(glob.glob(os.path.join(root, 'data/jobs/**/*.json'), recursive=True)):
    try: d = json.load(open(f, encoding='utf-8'))
    except Exception as e: print('skip', f, e); continue
    for a in walk(d):
        g = a.get('gameplay') or {}
        for sid in a.get('sourceActionIds') or []:
            s = sheet.get(int(sid))
            if not s: continue
            cast, rec = s['cast100ms'] / 10, s['recast100ms'] / 10
            ogcd = bool(g.get('ogcd'))
            issues = []
            if 'castSeconds' in g and abs(g['castSeconds'] - cast) > .01: issues.append(f"cast {g['castSeconds']} vs sheet {cast}")
            if 'castSeconds' not in g and cast > 0 and not ogcd: issues.append(f"castSeconds missing (rules default 2.0) vs sheet {cast}")
            if 'castSeconds' in g and cast == 0 and g['castSeconds'] > 0: issues.append(f"cast {g['castSeconds']} vs sheet instant")
            if ogcd or rec != 2.5:
                cd = g.get('cooldownSeconds')
                if cd is None and ogcd: issues.append(f"cooldownSeconds missing (rules default 10) vs sheet {rec}")
                elif cd is not None and abs(cd - rec) > .01: issues.append(f"cooldown {cd} vs sheet {rec}")
            if rec == 2.5 and ogcd: issues.append('rules oGCD but sheet recast 2.5 (GCD?)')
            if rec != 2.5 and not ogcd and s.get('cooldownGroup') == 58: issues.append(f'GCD group with recast {rec}')
            mc = s.get('maxCharges') or 0
            if mc > 1 and int(g.get('maxCharges', 1)) != mc: issues.append(f"charges {g.get('maxCharges', 1)} vs sheet {mc}")
            if issues: rows.append((os.path.basename(f), a['id'], sid, s.get('name'), s.get('level'), '; '.join(issues)))
for r in rows: print(*r, sep=' | ')
print('total', len(rows))
