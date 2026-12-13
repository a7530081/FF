"""E27 lane gap-unlock-2: validate data/original-client/quests/e27-gap-unlock-2/ against the local TC sheets and project data (read-only).

Engineering check only; it says nothing about client behaviour.
  select    the 20 ids = quest-status.json entries with reason "not an MSQ or class/job quest", sorted, index % 2 == 1
  regen     re-running build_gap_unlock_2.py into a temp dir gives byte-identical <id>.json / unlock-facts.json / register.json
  sheet     Quest rows (Name, level, previous, Issuer/Target, InstanceContentUnlock, GrandCompany) equal the recorded facts; ENpcResident issuer /
            receiver names verbatim; CFC / InstanceContent names verbatim; LogMessage 3702 text; Item / EventItem names of the relic quests
  class     retired = empty issuer name and IssuerLocation 0 (and nothing else); instance-unlock = InstanceContentUnlock != 0 and the script's
            INSTANCEDUNGEON0 (when present) equals it; successors are same-name rows
  defs      every candidate: LoadCore keys, capabilities == tokens derived from the step types (no step beyond accept/talk/report), pendingEffects
            carry the unlocked CFC, NPC placements (Level rows: Object, Territory) equal the sheet, not in playable.json
  register  enabled false, register empty, every selected id in exactly one of candidates / held / retired / covered, covered-by claims still
            greppable in work/e27/lanes (warning only: other lanes move)
Usage: python -I -B -X utf8 check_gap_unlock_2.py --repo-root <repo> [--defs <dir>] [--json]
Exit 0 = no error.
"""
import argparse
import importlib.util
import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADCORE_QUEST_KEYS = ['questId', 'name', 'level', 'requirements', 'issuer', 'receiver', 'steps', 'rewards']
LOADCORE_REQ_KEYS = ['categoryName', 'previous', 'previousJoin']
LOADCORE_STEP_KEYS = ['seq', 'type', 'targetEnpc', 'kills', 'interactions', 'todos', 'scenes', 'targetEobj']
LOADCORE_REWARD_KEYS = ['gil', 'expFactor', 'items', 'optionalItems']
FRONT_KEYS = ['capabilities', 'sceneMapFile', 'nativeId']
LABELS = {'MEASURED', 'INFERRED', 'OPEN'}


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def load_builder(defs):
    spec = importlib.util.spec_from_file_location('build_gap_unlock_2', defs / 'build_gap_unlock_2.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--defs', default=None, help='folder holding the shipped files (default: this script\'s folder)')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    repo = Path(a.repo_root)
    defs = Path(a.defs) if a.defs else HERE
    B = load_builder(defs)
    errs, warns, notes = [], [], []

    def E(m):
        errs.append(m)

    # ---- select
    st = jload(repo / 'work/codex/arr-base/quest-status.json')
    grp = sorted(e['id'] for e in st if 'not an MSQ or class/job quest' in (e.get('reason') or ''))
    sel = [x for i, x in enumerate(grp) if i % 2 == 1]
    if sel != B.IDS:
        E('selection: re-derived %s != builder IDS %s' % (sel, B.IDS))
    notes.append('group size %d, slice size %d' % (len(grp), len(sel)))

    # ---- regen
    with tempfile.TemporaryDirectory() as td:
        sys.argv = ['x']
        import subprocess
        r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(defs / 'build_gap_unlock_2.py'), '--repo-root', str(repo), '--out', td], capture_output=True, encoding='utf-8')
        if r.returncode != 0:
            E('regen: builder failed: %s' % r.stderr[-400:])
        else:
            fresh = {p.name: p.read_bytes() for p in Path(td).glob('*.json')}
            shipped = {p.name: p.read_bytes() for p in defs.glob('*.json')}
            for n in sorted(set(fresh) | set(shipped)):
                if n not in fresh:
                    E('regen: shipped file %s is not produced by the builder' % n)
                elif n not in shipped:
                    E('regen: builder produces %s but it is not shipped' % n)
                elif fresh[n].replace(b'\r\n', b'\n') != shipped[n].replace(b'\r\n', b'\n'):
                    E('regen: %s differs from a fresh build' % n)

    sh = B.Sheets(repo)
    facts_doc = jload(defs / 'unlock-facts.json')
    reg = jload(defs / 'register.json')
    facts = {f['questId']: f for f in facts_doc['facts']}
    if sorted(facts) != sorted(B.IDS):
        E('facts: ids %s != IDS' % sorted(facts))
    allq = sh.raw('Quest', None, B.QUEST_SCHEMA)
    ic = sh.raw('InstanceContent', None, B.IC_SCHEMA, want={'ContentFinderCondition'})
    cfc = sh.raw('ContentFinderCondition', None, B.CFC_SCHEMA)
    lm = sh.raw('LogMessage', [3702], None, want={'Column5'})
    if facts_doc.get('logMessage3702') != lm[3702]['Column5'] or '任務搜尋器' not in lm[3702]['Column5']:
        E('logMessage3702 text %r != sheet %r' % (facts_doc.get('logMessage3702'), lm[3702]['Column5']))
    enp_ids = set()
    for q in B.IDS:
        enp_ids |= {allq[q]['IssuerStart'], allq[q]['TargetEnd']}
    enpc = sh.raw('ENpcResident', [e for e in enp_ids if e < 2000000], B.ENPC_SCHEMA, want={'Singular'})

    # ---- sheet + class
    for q in B.IDS:
        f, r = facts[q], allq[q]
        if f['name'] != r['Name'] or f['nativeId'] != r['Id']:
            E('%d: name/nativeId %r/%r != sheet %r/%r' % (q, f['name'], f['nativeId'], r['Name'], r['Id']))
        if f['level'] != r['ClassJobLevel[0]']:
            E('%d: level %s != sheet %s' % (q, f['level'], r['ClassJobLevel[0]']))
        prev = [x for x in (r['PreviousQuest[0]'], r['PreviousQuest[1]'], r['PreviousQuest[2]']) if x]
        if f['previous'] != prev:
            E('%d: previous %s != sheet %s' % (q, f['previous'], prev))
        if (f['issuerStart'], f['issuerLocation'], f['targetEnd'], f['grandCompany'], f['instanceContentUnlock']) != (
                r['IssuerStart'], r['IssuerLocation'], r['TargetEnd'], r['GrandCompany'], r['InstanceContentUnlock']):
            E('%d: issuer/target/GC/unlock facts differ from the Quest row' % q)
        nm = (enpc.get(r['IssuerStart']) or {}).get('Singular')
        if f['issuerName'] != nm:
            E('%d: issuer name %r != ENpcResident %r' % (q, f['issuerName'], nm))
        retired = (r['IssuerLocation'] == 0 and not nm)
        if (f['class'] == 'retired-variant') != retired:
            E('%d: class %s but retired rule gives %s' % (q, f['class'], retired))
        if f['class'] == 'instance-unlock':
            if not r['InstanceContentUnlock']:
                E('%d: instance-unlock without InstanceContentUnlock' % q)
        # CFC resolution verbatim
        for res, key in ([(f['instanceContentUnlockResolved'], r['InstanceContentUnlock'])] if r['InstanceContentUnlock'] else []):
            c = (ic.get(key) or {}).get('ContentFinderCondition')
            if not c or cfc[c]['Name'] != res['name'] or cfc[c]['TerritoryType'] != res['territoryType'] or res['cfcRow'] != c:
                E('%d: unlock CFC resolution differs from InstanceContent/ContentFinderCondition' % q)
            if cfc[c]['UnlockQuest'] != res['unlockQuestColumn']:
                E('%d: CFC UnlockQuest column differs' % q)
        story = jload(repo / ('data/story/scenes/%d.json' % q))
        sid = {k: v['value'] for k, v in story['defines'].items() if re.fullmatch(r'INSTANCEDUNGEON\d+', k) and v.get('value') is not None}
        if f['class'] == 'instance-unlock' and 'INSTANCEDUNGEON0' in sid and sid['INSTANCEDUNGEON0'] != r['InstanceContentUnlock']:
            E('%d: script INSTANCEDUNGEON0 %s != Quest.InstanceContentUnlock %s' % (q, sid['INSTANCEDUNGEON0'], r['InstanceContentUnlock']))
        for k, v in sid.items():
            res = f['scriptInstanceDungeon'].get(k)
            c = (ic.get(v) or {}).get('ContentFinderCondition')
            if bool(res) != bool(c) or (res and cfc[c]['Name'] != res['name']):
                E('%d: scriptInstanceDungeon %s differs' % (q, k))
        # retired successors: same-name rows must have the same Name
        if f['class'] == 'retired-variant':
            for x in (f['successors'] or {}).get('sameNameRows', []):
                if allq[x]['Name'] != r['Name']:
                    E('%d: successor %d has another name' % (q, x))
            if f['inPlayable']:
                E('%d: a retired variant is in playable.json' % q)
    # relic items
    for qid in ('65894', '65896'):
        z = next(h for h in reg['held'] if h['questId'] == int(qid))['items']
        it = sh.raw('Item', [int(k) for k in z['tradeItems']], None, want={'Column9'})
        ev = sh.raw('EventItem', [int(k) for k in z['eventItems']], None, want={'Column0'})
        for k, nm in z['tradeItems'].items():
            if it[int(k)]['Column9'] != nm:
                E('%s: Item %s %r != sheet %r' % (qid, k, nm, it[int(k)]['Column9']))
        for k, nm in z['eventItems'].items():
            if ev[int(k)]['Column0'] != nm:
                E('%s: EventItem %s %r != sheet %r' % (qid, k, nm, ev[int(k)]['Column0']))

    # ---- defs
    playable = {x['questId'] for x in jload(repo / 'data/original-client/quests/playable.json')['quests']}
    cands = {c['questId']: c for c in reg['candidates']}
    shipped_ids = sorted(int(p.stem) for p in defs.glob('*.json') if p.stem.isdigit())
    if shipped_ids != sorted(cands):
        E('defs: shipped %s != candidates %s' % (shipped_ids, sorted(cands)))
    served, _ = B.served_sets(repo)
    if reg.get('servedCapabilitiesAtBuild') != sorted(served):
        E('register: stale served capabilities')
    lv_ids = set()
    for q in cands:
        d = jload(defs / ('%d.json' % q))
        for k in LOADCORE_QUEST_KEYS + FRONT_KEYS:
            if k not in d:
                E('%d: missing key %s' % (q, k))
        for k in LOADCORE_REQ_KEYS:
            if k not in d.get('requirements', {}):
                E('%d: requirements.%s missing' % (q, k))
        for k in LOADCORE_REWARD_KEYS:
            if k not in d.get('rewards', {}):
                E('%d: rewards.%s missing' % (q, k))
        for s in d['steps']:
            for k in LOADCORE_STEP_KEYS:
                if k not in s:
                    E('%d seq %s: step key %s missing' % (q, s.get('seq'), k))
        toks = sorted({s['type'] for s in d['steps'] if s['type'] not in ('accept', 'talk', 'report')})
        if sorted(d['capabilities']) != toks:
            E('%d: capabilities %s != step-derived %s' % (q, d['capabilities'], toks))
        if any(t not in served for t in d['capabilities']):
            E('%d: candidate needs a closed token %s' % (q, d['capabilities']))
        if q in playable:
            E('%d: already in playable.json' % q)
        r = allq[q]
        if d['name'] != r['Name'] or d['level'] != r['ClassJobLevel[0]']:
            E('%d: definition name/level differ from the Quest row' % q)
        blk = d.get('e27gu2') or {}
        if blk.get('servedAtBuild') != sorted(served):
            E('%d: stale served capabilities' % q)
        if blk.get('enabled') is not False:
            E('%d: e27gu2.enabled is not false' % q)
        pe = [e for e in blk.get('pendingEffects', []) if e['kind'] == 'instance-content-unlock']
        if len(pe) != 1 or pe[0]['instanceContentRow'] != r['InstanceContentUnlock'] or pe[0]['cfc'] != (ic[r['InstanceContentUnlock']] or {})['ContentFinderCondition'] \
                or pe[0]['cfcName'] != cfc[pe[0]['cfc']]['Name']:
            E('%d: pendingEffects instance-content-unlock does not match the Quest/InstanceContent/CFC rows' % q)
        for e in blk.get('scriptEffects', []):
            if e['kind'] == 'log-message' and e['text'] != lm[e['logMessageRow']]['Column5'] if e['kind'] == 'log-message' and e['logMessageRow'] in lm else False:
                E('%d: scriptEffects log-message text differs' % q)
        for n in [d['issuer'], d['receiver']] + [t for s in d['steps'] for t in s['targetEnpc']]:
            if n and n.get('levelRow'):
                lv_ids.add(n['levelRow'])
    lv = sh.raw('Level', sorted(lv_ids), B.LEVEL_SCHEMA)
    for q in cands:
        d = jload(defs / ('%d.json' % q))
        for n in [d['issuer'], d['receiver']] + [t for s in d['steps'] for t in s['targetEnpc']]:
            if not n:
                continue
            en = sh.raw('ENpcResident', [n['enpcBaseId']], B.ENPC_SCHEMA, want={'Singular'})
            if (en.get(n['enpcBaseId']) or {}).get('Singular') != n['name']:
                E('%d: NPC %d name %r != ENpcResident %r' % (q, n['enpcBaseId'], n['name'], (en.get(n['enpcBaseId']) or {}).get('Singular')))
            row = lv.get(n.get('levelRow'))
            if row is None or row['Object'] != n['enpcBaseId'] or row['Territory'] != n['territoryId']:
                E('%d: NPC %d Level row %s does not match (Object/Territory)' % (q, n['enpcBaseId'], n.get('levelRow')))
        if d['issuer']['enpcBaseId'] != allq[q]['IssuerStart'] or d['receiver']['enpcBaseId'] != allq[q]['TargetEnd']:
            E('%d: issuer/receiver differ from IssuerStart/TargetEnd' % q)
        if not (repo / 'data/story/scenes' / ('%d.json' % q)).exists() or not (repo / 'data/original-client/quests/scenes' / ('%d.json' % q)).exists():
            E('%d: scene files missing' % q)

    # ---- register
    if reg.get('enabled') is not False or reg.get('register') != []:
        E('register: enabled must be false and register empty')
    where = {}
    for sect in ('candidates', 'held', 'retired', 'covered'):
        for x in reg[sect]:
            where.setdefault(x['questId'], []).append(sect)
    for q in B.IDS:
        w = where.get(q, [])
        if len(w) != 1:
            E('register: quest %d appears in %s (want exactly one section)' % (q, w))
    for sect in ('candidates', 'held', 'retired'):
        for x in reg[sect]:
            for o in x.get('open', []):
                if o.get('label') not in LABELS or not o.get('code') or not o.get('detail'):
                    E('register: bad open item in %s %s' % (sect, x['questId']))
    for h in reg['held']:
        if not h.get('shortestMeasurement') or not h.get('needs'):
            E('register: held %d lacks needs / shortestMeasurement' % h['questId'])
    # ---- coverage claims (warn only)
    lanes = repo / 'work/e27/lanes'
    for c in reg['covered']:
        hit = False
        if lanes.exists():
            for p in lanes.rglob('register.json'):
                if re.search(r'\b%d\b' % c['questId'], p.read_text('utf-8', 'ignore')):
                    hit = True
                    break
        if not hit:
            warns.append('covered claim for %d not found in a lane register.json (lanes move)' % c['questId'])

    res = {'errors': errs, 'warnings': warns, 'notes': notes, 'quests': len(B.IDS), 'candidates': sorted(cands)}
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        for n in notes:
            print('note:', n)
        for w in warns:
            print('warn:', w)
        for e in errs:
            print('ERROR:', e)
        print('%d errors, %d warnings, %d quests, %d candidates' % (len(errs), len(warns), len(B.IDS), len(cands)))
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
