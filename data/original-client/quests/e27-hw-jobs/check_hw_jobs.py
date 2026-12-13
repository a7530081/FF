"""Read-only checker for data/original-client/quests/e27-hw-jobs (lane c5-hw-jobs, E27).

Usage: python -I -B -X utf8 check_hw_jobs.py [repo root [lane folder]]      exit 0 = no problem, 1 = problems printed

Re-derives from the repo and from the installed TC Quest sheet (hash-pinned layout of tools/story/tc-layout.json):
  - the folder holds only the expected files; every draft is flagged registered=false / enabled=false;
  - name, level, Expansion, genre and previous quests of every draft equal the Quest sheet row;
  - the Heavensward set (Quest.Expansion == 1 in data/story/jobquests chains) is partitioned exactly by definitions, other-lane / already-in-repo
    ids, held crafter/gatherer ids and the limited job;
  - capabilitiesUnserved == needed - served set read from ClientQuests.cs (and equal to event_flow.py SUPPORTED_CAPABILITIES);
  - job-not-modelled / category-unrestricted / level-above-list-cap blockers agree with the live ClassJobIds / CategoryJobs / MAX_LEVEL;
  - every blocker has a code, a detail and a label that says MEASURED, INFERRED or OPEN;
  - decision rule: '要改' iff all capabilities served and no structural blocker, else '先留'; register is empty or holds only fully served quests;
  - inertness: nothing under src, work/original-client-run or tools names the folder, and runtime sources do not enumerate data/original-client recursively.
If the TC sheet folder is absent the sheet checks are reported as SKIPPED (not passed).
"""
import glob
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parents[3]
FOLDER = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else HERE
EXD = Path(os.environ.get('HW_EXD') or os.environ.get('E27_TC_EXD') or ROOT.parent / 'FINAL FANTASY XIV TC/素材提取/named_tables/exd')
errs, notes = [], []


def err(m):
    errs.append(m)


def jl(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


# ---- live sources
cs_lines = (ROOT / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf-8-sig').splitlines()
SERVED = sorted(re.findall(r'"([^"]+)"', next(l for l in cs_lines if ' FrontServedCapabilities = ' in l)))
py = (ROOT / 'work/original-client-run/event_flow.py').read_text(encoding='utf-8')
if sorted(re.findall(r"'([^']+)'", re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', py, re.M).group(1))) != SERVED:
    err('front SUPPORTED_CAPABILITIES differs from FrontServedCapabilities')
i0 = next(i for i, l in enumerate(cs_lines) if 'CombatClassIds = new Dictionary<string, int>' in l)
CLASSJOB = {k for k, _ in re.findall(r'\["([A-Z]{3})"\]\s*=\s*(\d+)', '\n'.join(cs_lines[i0:i0 + 4]))}
i1 = next(i for i, l in enumerate(cs_lines) if 'CombatCategories = new Dictionary<string, string[]>' in l)
CATEGORY = set()
for l in cs_lines[i1:next(i for i, l in enumerate(cs_lines) if 'AllCategories = CombatCategories' in l)]:
    for _, v in re.findall(r'\["([^"]+)"\]\s*=\s*\[([^\]]*)\]', l):
        CATEGORY |= set(re.findall(r'"([A-Z]{3})"', v))
MAXL = int(re.search(r'^MAX_LEVEL = (\d+)', (ROOT / 'work/e25d/tools/build_playable_e25d.py').read_text(encoding='utf-8'), re.M).group(1))
DATA_STEP = {'level-above-list-cap', 'scene-map-order-only', 'scene-map-unassigned', 'enemy-name-reference-only'}
CRAFT = {'CRP', 'BSM', 'ARM', 'GSM', 'LTW', 'WVR', 'ALC', 'CUL', 'MIN', 'BTN', 'FSH'}

# ---- sheet
QUEST = None
if (EXD / 'Quest.exh').exists():
    sys.path.insert(0, str(ROOT / 'tools/story'))
    import _msq_schema as sheets
    layout = jl(ROOT / 'tools/story/tc-layout.json')['sheets']['Quest']
    if hashlib.sha256(open(EXD / 'Quest.exh', 'rb').read()).hexdigest() != layout['headerSha256']:
        err('Quest.exh hash differs from tools/story/tc-layout.json')
    physical = {(k, o): n for n, k, o, _ in sheets.named_columns(EXD, 'Quest', None)[1]}
    col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
    QUEST = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(EXD, 'Quest', want=set(col)).items()}
else:
    notes.append('SKIPPED: Quest sheet checks (TC export folder not found: %s)' % EXD)

# ---- folder content
files = sorted(os.listdir(FOLDER))
draft_ids = set()
for f in files:
    if re.fullmatch(r'\d+\.json', f):
        draft_ids.add(int(f[:-5]))
    elif f not in ('register.json', 'check_hw_jobs.py', 'test_check_hw_jobs.py', '__pycache__'):
        err('unexpected file in the lane folder: %s' % f)
if 'register.json' not in files:
    print('FAIL: register.json missing')
    sys.exit(1)
reg = jl(FOLDER / 'register.json')
if reg.get('servedCapabilities') != SERVED:
    err('register.servedCapabilities %s != live served set %s (rerun the builder)' % (reg.get('servedCapabilities'), SERVED))

held = {h['questId']: h for h in reg['held']}
leads = {h['questId'] for h in reg['leadIns']}
if set(held) | leads != draft_ids or set(held) & leads:
    err('draft files != held + leadIns ids')
c = reg['counts']
if c['definitionFiles'] != len(held) or c['leadInFiles'] != len(leads):
    err('counts do not match the held / leadIns rows')

# ---- partition of the HW set
if QUEST is not None:
    hw = {}
    for f in glob.glob(str(ROOT / 'data/story/jobquests/*.json')):
        if f.endswith('index.json'):
            continue
        d = jl(f)
        for q in d['chain']:
            if QUEST[q['id']]['Expansion'] == 1:
                hw.setdefault(q['id'], set()).add(d['classJob']['abbr'])
    owned = {x['questId'] for x in reg['ownedElsewhere']}
    already = {x['questId'] for x in reg['alreadyInRepo']}
    craft = {x['questId'] for x in reg['heldNoDefinition']['craftGather']['quests']}
    lim = {x['questId'] for x in reg['heldNoDefinition']['limitedJob']['quests']}
    if set(held) | owned | already | craft | lim != set(hw):
        err('definitions + owned + already + craft + limited != the Heavensward set (%d ids): missing %s extra %s' % (
            len(hw), sorted(set(hw) - (set(held) | owned | already | craft | lim)), sorted((set(held) | owned | already | craft | lim) - set(hw))))
    for name, s in (('owned', owned), ('already', already), ('craft', craft), ('limited', lim)):
        if s & set(held):
            err('%s overlaps definitions: %s' % (name, sorted(s & set(held))))
    if {i for i, j in hw.items() if j <= CRAFT} != craft:
        err('craftGather list differs from the crafter/gatherer-only chain ids')
    if {i for i, j in hw.items() if j <= {'BLU'}} != lim:
        err('limitedJob list differs from the BLU-only chain ids')
    if not (already <= owned):
        notes.append('alreadyInRepo ids not also listed as ownedElsewhere: %s' % sorted(already - owned))

# ---- every draft
LABEL = re.compile(r'MEASURED|INFERRED|OPEN')
for qid in sorted(draft_ids):
    d = jl(FOLDER / ('%d.json' % qid))
    w = 'quest %d' % qid
    if d.get('questId') != qid:
        err('%s: questId differs from the file name' % w)
    if d.get('registered') is not False or d.get('enabled') is not False:
        err('%s: draft must carry registered=false and enabled=false' % w)
    if d.get('expansion') != 1:
        err('%s: expansion != 1' % w)
    if QUEST is not None:
        sh = QUEST[qid]
        s = d['sheet']
        if (s['Name'], s['ClassJobLevel.0'], s['Expansion'], s['JournalGenre']) != (sh['Name'], sh['ClassJobLevel.0'], sh['Expansion'], sh['JournalGenre']):
            err('%s: sheet block differs from the Quest sheet' % w)
        prev = [sh[k] for k in ('PreviousQuest.0', 'PreviousQuest.1', 'PreviousQuest.2') if sh[k]]
        if s['PreviousQuest'] != prev:
            err('%s: previous quests differ from the sheet %s' % (w, prev))
        if d['name'] != sh['Name'] or d['level'] != sh['ClassJobLevel.0']:
            err('%s: name/level differ from the sheet' % w)
        if sh['Expansion'] != 1:
            err('%s: sheet Expansion != 1' % w)
        if 'previous' in d and [p['id'] for p in d['previous']['quests']] != prev:
            err('%s: previous.quests differ from the sheet' % w)
    e = d['e27']
    for b in e['blockers']:
        if not (b.get('code') and b.get('detail') and LABEL.search(b.get('label', ''))):
            err('%s: blocker without code/detail/evidence label: %s' % (w, b))
    codes = {b['code'] for b in e['blockers']}
    if 'no-e25d-definition' not in codes:
        err('%s: missing no-e25d-definition blocker' % w)
    if qid in leads:
        continue
    jobs = set(d['jobs'])
    unserved = sorted(set(e['capabilitiesNeeded']) - set(SERVED))
    if e['capabilitiesUnserved'] != unserved:
        err('%s: capabilitiesUnserved %s != needed - served %s' % (w, e['capabilitiesUnserved'], unserved))
    for cap in unserved:
        if 'capability-not-served' not in codes:
            err('%s: unserved capability %s without a capability-not-served blocker' % (w, cap))
    if bool(jobs - CLASSJOB) != ('job-not-modelled' in codes):
        err('%s: job-not-modelled blocker disagrees with the live ClassJobIds (jobs %s)' % (w, sorted(jobs)))
    if bool(jobs - CATEGORY) != ('category-unrestricted' in codes):
        err('%s: category-unrestricted blocker disagrees with the live CategoryJobs' % w)
    if (d['level'] > MAXL) != ('level-above-list-cap' in codes):
        err('%s: level-above-list-cap blocker disagrees with MAX_LEVEL=%d' % (w, MAXL))
    structural = sorted(codes - DATA_STEP - {'no-e25d-definition'})
    if e['structuralBlockerCodes'] != structural:
        err('%s: structuralBlockerCodes %s != %s' % (w, e['structuralBlockerCodes'], structural))
    want = '要改' if (not unserved and not structural) else '先留'
    if e['decision'] != want:
        err('%s: decision %s != %s' % (w, e['decision'], want))
    if held[qid]['decision'] != e['decision'] or sorted(held[qid]['capabilitiesUnserved']) != unserved:
        err('%s: register held row differs from the draft' % w)

# ---- register
for r in reg['register']:
    qid = r['questId']
    d = jl(FOLDER / ('%d.json' % qid))
    if d['e27']['capabilitiesUnserved'] or d['e27']['structuralBlockerCodes'] or d['e27']['decision'] != '要改':
        err('registered quest %d is not fully served / has structural blockers' % qid)
if sorted(r["questId"] for r in reg["servedOnlyCandidates"]) != sorted(q for q,r in held.items() if not r["capabilitiesUnserved"]):
    err("served-only candidates differ from held rows")
if not reg["register"]:
    notes.append('register is empty (expected at this HEAD)')
would = [q for q, h in held.items() if not h['capabilitiesUnserved'] and h['decision'] == '要改']
if would:
    notes.append('servable-after-data-work (decision 要改): %s' % sorted(would))

# ---- inertness
NAMES = ('e27-hw-jobs', 'e27-hw-abilities')
hits = []
for base, exts in (('src', ('.cs',)), ('work/original-client-run', ('.py',)), ('tools', ('.py', '.cs', '.ps1'))):
    for p in glob.glob(str(ROOT / base / '**' / '*'), recursive=True):
        if not p.endswith(exts) or os.sep + 'bin' + os.sep in p or os.sep + 'obj' + os.sep in p:
            continue
        try:
            t = open(p, encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        if any(n in t for n in NAMES):
            hits.append(os.path.relpath(p, ROOT))
        if base != 'tools' and 'original-client' in t and 'quests' in t and (re.search(r'rglob|glob\([^)]*\*\*', t) or 'AllDirectories' in t):
            hits.append(os.path.relpath(p, ROOT) + ' (possible recursive enumeration of data/original-client)')
if hits:
    err('the folders are read by code (not inert): %s' % sorted(set(hits)))

for n in notes:
    print('note:', n)
if errs:
    for m in errs:
        print('FAIL:', m)
    print('%d problem(s)' % len(errs))
    sys.exit(1)
print('OK: %d drafts (%d held + %d lead-ins) checked%s' % (len(draft_ids), len(held), len(leads), '' if QUEST is not None else ' (sheet checks skipped)'))
