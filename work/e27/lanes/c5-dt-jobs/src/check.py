"""Read-only checker for lane c5-dt-jobs (data/original-client/quests/e27-dt-jobs + data/original-client/e27-dt-abilities).
Usage: python -I -B -X utf8 check.py [repo root [data root]]   (data root defaults to the repo root; pass the stage dir to check before applying)
Exit 0 = no problem. Writes nothing."""
import json
import os
import re
import sys

REPO = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()
DATA = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else REPO
QD = os.path.join(DATA, 'data', 'original-client', 'quests', 'e27-dt-jobs')
AD = os.path.join(DATA, 'data', 'original-client', 'e27-dt-abilities')
problems = []


def bad(msg):
    problems.append(msg)


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


reg = load(os.path.join(QD, 'register.json'))
ids = sorted(int(f[:-5]) for f in os.listdir(QD) if f[:-5].isdigit())
# 1. register is inert
for k in ('registered', 'enabled', 'live'):
    if reg.get(k) is not False:
        bad('register.%s must be false' % k)
if reg['quests']:
    bad('register.quests must stay empty (no quest has an e25d definition): %s' % reg['quests'])
if [h['id'] for h in reg['held']] != ids or len(ids) != 47:
    bad('held ids differ from definition files or are not 47: %d files' % len(ids))
# 2. served-capability set recorded vs the tree being checked
cs = os.path.join(REPO, 'src', 'Reimagined.Runs', 'ClientQuests.cs')
served_now = None
if os.path.isfile(cs):
    line = next((l for l in open(cs, encoding='utf-8-sig').read().splitlines() if ' FrontServedCapabilities = ' in l), None)
    served_now = sorted(re.findall(r'"([^"]+)"', line)) if line else None
    if served_now is not None and served_now != reg['servedCapabilities']:
        bad('STALE: served capabilities now %s, built against %s (rebuild the lane)' % (served_now, reg['servedCapabilities']))
# 3. per quest
seen_sheet = {}
for qid in ids:
    d = load(os.path.join(QD, '%d.json' % qid))
    if d['registered'] is not False or d['enabled'] is not False:
        bad('%d: draft must be registered=false enabled=false' % qid)
    e = d['e27']
    if d['id'] != qid or d['sheet']['Name'] != d['name']:
        bad('%d: id/name mismatch' % qid)
    if d['sheet']['PreviousQuest'] != d['previous']:
        bad('%d: previous differs from the Quest sheet copy' % qid)
    codes = sorted({b['code'] for b in e['blockers']})
    if codes != e['blockerCodes']:
        bad('%d: blockerCodes not derived from blockers' % qid)
    if 'no-e25d-definition' not in codes:
        bad('%d: every draft must carry no-e25d-definition (nothing is registrable)' % qid)
    if set(e['closedCapabilities']) != set(e['capabilities']) - set(reg['servedCapabilities']):
        bad('%d: closedCapabilities not capabilities minus served set' % qid)
    if e['closedCapabilities'] and 'capability-not-served' not in codes:
        bad('%d: closed capabilities without capability-not-served blocker' % qid)
    if d['questBattles'] and 'quest-battle' not in codes:
        bad('%d: quest battle without blocker' % qid)
    if e['servedCapabilitiesOnly'] != (not e['closedCapabilities'] and not d['questBattles'] and not d['instanceContent']):
        bad('%d: servedCapabilitiesOnly inconsistent' % qid)
    if e['decision'] not in ('接', '要改', '先留') or (e['decision'] == '接'):
        bad('%d: decision must be 要改 or 先留' % qid)
    if e['decision'] == '要改' and not e['servedCapabilitiesOnly']:
        bad('%d: 要改 requires servedCapabilitiesOnly' % qid)
    if d['sceneMap'] is None and 'scene-map-not-built' not in codes:
        bad('%d: no scene map without blocker' % qid)
    # repo cross-check (story record) when present
    sp = os.path.join(REPO, 'data', 'story', 'quests', 'quests', '%d.json' % qid)
    if os.path.isfile(sp):
        s = load(sp)
        if s['name'] != d['name'] or s['requirements']['classJobLevel'] != d['level']:
            bad('%d: story record name/level differ' % qid)
        if [x['id'] for x in s['requirements']['previousQuests']] != d['previous']:
            bad('%d: story record previous differs' % qid)
    seen_sheet[qid] = d
cand = [q for q in ids if seen_sheet[q]['e27']['servedCapabilitiesOnly']]
if [c['id'] for c in reg['servedOnlyCandidates']] != cand:
    bad('servedOnlyCandidates differ from the drafts')
# 4. abilities
idx = load(os.path.join(AD, 'index.json'))
if idx['generatedVsSheetMismatches']:
    bad('generated vs Action sheet mismatches: %s' % idx['generatedVsSheetMismatches'])
tot = {'rows': 0, 'implemented': 0, 'roleActions': 0, 'questGranted': 0, 'traits': 0}
catalog = {}
mf = os.path.join(REPO, 'data', 'jobs', 'catalog-manifest.json')
if os.path.isfile(mf):
    for f in load(mf)['files']:
        for a in load(os.path.join(REPO, 'data', 'jobs', f)).get('abilities', []):
            for aid in a.get('sourceActionIds') or []:
                catalog.setdefault(aid, []).append(a.get('jobIds', []))
for j in idx['jobs']:
    doc = load(os.path.join(AD, '%s.json' % j['abbr']))
    lo, hi = doc['range']['fromLevel'], doc['range']['toLevel']
    if (lo, hi) != tuple(j['range']) or doc['job']['abbr'] != j['abbr']:
        bad('%s: range/job mismatch with index' % j['abbr'])
    if j['new'] != (j['abbr'] in ('VPR', 'PCT')) or lo != (1 if j['new'] else 91) or hi != 100:
        bad('%s: unexpected range %s' % (j['abbr'], (lo, hi)))
    aids = [r['actionId'] for r in doc['rows']]
    if len(aids) != len(set(aids)):
        bad('%s: duplicate action ids' % j['abbr'])
    if [(r['level'], r['actionId']) for r in doc['rows']] != sorted((r['level'], r['actionId']) for r in doc['rows']):
        bad('%s: rows not sorted' % j['abbr'])
    gp = os.path.join(REPO, 'data', 'jobs', 'generated', j['abbr'].lower(), 'actions.json')
    gen = {a['id']: a for a in load(gp)['actions']} if os.path.isfile(gp) else {}
    for r in doc['rows']:
        if not lo <= r['level'] <= hi:
            bad('%s %d: level outside range' % (j['abbr'], r['actionId']))
        if gen:
            g = gen.get(r['actionId'])
            if not g or g['name'] != r['name'] or g['sheet']['unlockLevel'] != r['level']:
                bad('%s %d: differs from data/jobs/generated' % (j['abbr'], r['actionId']))
            elif g['flags']['limitBreakTier']:
                bad('%s %d: limit break row included' % (j['abbr'], r['actionId']))
        if catalog:
            impl = any(doc['job']['id'] in jids for jids in catalog.get(r['actionId'], []))
            if impl != r['combat']['implemented']:
                bad('%s %d: combat.implemented differs from the catalog (now %s)' % (j['abbr'], r['actionId'], impl))
        if r['cost']['type'] == 3 and r['cost'].get('mp') != r['cost']['rawValue'] * 100:
            bad('%s %d: mp != rawValue*100' % (j['abbr'], r['actionId']))
    c = doc['counts']
    if c['rows'] != len(doc['rows']) or c['implemented'] != sum(1 for r in doc['rows'] if r['combat']['implemented']) or c['traits'] != len(doc['traits']):
        bad('%s: counts inconsistent' % j['abbr'])
    if any(c[k] != j[k] for k in c):
        bad('%s: index row differs from the job file counts' % j['abbr'])
    for k in tot:
        tot[k] += c[k]
if tot != idx['totals']:
    bad('index totals %s differ from the sum %s' % (idx['totals'], tot))
# 5. inertness: nothing in code reads these folders
hits = []
for base, pats in (('src', ('.cs',)), ('work/original-client-run', ('.py',)), ('tools', ('.py', '.cs')), ('work/engine_jobs', ('.py',))):
    for dp, dn, fn in os.walk(os.path.join(REPO, base)):
        dn[:] = [x for x in dn if x not in ('bin', 'obj', '.git', 'node_modules', '__pycache__', 'e27_dt_jobs')]
        for f in fn:
            if f.endswith(pats):
                try:
                    t = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
                except OSError:
                    continue
                if 'e27-dt-jobs' in t or 'e27-dt-abilities' in t:
                    hits.append(os.path.join(dp, f))
if hits:
    bad('code reads the lane folders: %s' % hits)
for p in problems:
    print('PROBLEM', p)
print('c5-dt-jobs check: %d quests, %d ability rows, %d problems' % (len(ids), tot['rows'], len(problems)))
sys.exit(1 if problems else 0)
