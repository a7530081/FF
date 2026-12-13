"""Shared logic of lane gap-cap-4: builds and re-verifies the per-quest registration files. Read-only on every project file.

Labels: MEASURED = row read from a local sheet / data file (file or sheet named); INFERRED = reasoning from those; OPEN = needs a live session.
Run with: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 <script>
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('GC4_ROOT') or HERE.parents[3])
QUESTS = 'data/original-client/quests'
DEFS = QUESTS + '/definitions-e25d.json'
# the 12 tokens that occur in definitions-e25d plus the one closed token of WP-A (wp-handover-eobj.md); no other token may be used
TOKENS = {'eobj-interact', 'event-enemies', 'quest-battle', 'hand-over', 'scene-zone-move', 'cutscene', 'instance-duty', 'emote',
          'guild-join', 'attune', 'use-action', 'event-npc', 'hand-over-multi'}
STEP_TOKEN = {'interact-eobj': 'eobj-interact', 'wait-at-location': 'eobj-interact', 'investigate': 'eobj-interact', 'use-emote': 'emote',
              'instance-entry': 'instance-duty', 'use-action-at-location': 'use-action', 'attune-aetheryte': 'attune',
              'quest-battle': 'quest-battle', 'deliver-item': 'hand-over'}
SCHEMA = 'e27-gap-cap-4-quest/1'


def jload(rel_or_path, root=None):
    p = Path(rel_or_path)
    if not p.is_absolute():
        p = Path(root or ROOT) / p
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def sha256(rel, root=None):
    return hashlib.sha256((Path(root or ROOT) / rel).read_bytes()).hexdigest()


def served(root=None):
    """(front set, rules set) parsed from event_flow.py SUPPORTED_CAPABILITIES and ClientQuests.cs FrontServedCapabilities."""
    root = Path(root or ROOT)
    ef = (root / 'work/original-client-run/event_flow.py').read_text(encoding='utf-8')
    m = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', ef, re.M)
    front = set(re.findall(r"'([^']+)'", m.group(1))) if m else set()
    cs = (root / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf-8')
    m = re.search(r'FrontServedCapabilities\s*=[^{]*\{([^}]*)\}', cs)
    rules = set(re.findall(r'"([^"]+)"', m.group(1))) if m else set()
    return front, rules


class Sheets:
    """Installed TC sheets through work/quest-data/common.py (same reader as lane qb-4). `ok` is False when the install tables are absent."""

    def __init__(self, root=None, use=True):
        self.root = Path(root or ROOT)
        self.ok = False
        if not use:
            return
        sys.path.insert(0, str(self.root / 'work' / 'quest-data'))
        try:
            import common as C
        except Exception:
            return
        if not C.EXD.is_dir():
            return
        self.level = C.rd('Level')
        self.quest = C.rd('Quest', want={'Name', 'Id'})
        self.enpc = C.rd('ENpcResident', want={'Singular'})
        self.eobj = C.rd('EObjName', schema=False)
        self.bnpc = C.rd('BNpcName', schema=False)
        self.item = C.rd('Item', schema=False)
        self.cfc = C.rd('ContentFinderCondition', want={'Name', 'TerritoryType', 'Content', 'ContentLinkType'})
        self.qbsheet = C.rd('QuestBattle', want={'TimeLimit'})
        self.tt = C.rd('TerritoryType', want={'Name', 'QuestBattle', 'ContentFinderCondition'})
        self.by_object = {}
        for k, v in self.level.items():
            self.by_object.setdefault(v['Object'], []).append(k)
        self.ok = True

    def n_enpc(self, i):
        return (self.enpc.get(i) or {}).get('Singular')

    def n_eobj(self, i):
        return (self.eobj.get(i) or {}).get('Column0')

    def n_bnpc(self, i):
        return (self.bnpc.get(i) or {}).get('Column0')

    def n_item(self, i):
        return (self.item.get(i) or {}).get('Column0')


def close(a, b, tol=0.005):
    return a is not None and b is not None and all(abs(x - y) <= tol for x, y in zip(a, b))


class Data:
    def __init__(self, root=None, use_sheets=True):
        self.root = Path(root or ROOT)
        self.defs_doc = jload(DEFS, self.root)
        self.defs = {q['questId']: q for q in self.defs_doc['quests']}
        self.defs_sha = sha256(DEFS, self.root)
        self.sheets = Sheets(self.root, use_sheets)
        self._npcs = {}
        self._spawns = {}
        self.spawn_groups = {}
        sg = jload(QUESTS + '/spawn-groups-e25d.json', self.root)
        for g in sg['groups']:
            self.spawn_groups.setdefault(g['questId'], []).append(g)

    def npcs(self, terr):
        if terr not in self._npcs:
            p = self.root / 'data/original-client/npcs' / ('%s.json' % terr)
            self._npcs[terr] = jload(p) if p.is_file() else None
        return self._npcs[terr]

    def spawn_summary(self, terr, name_id):
        if terr not in self._spawns:
            p = self.root / 'data/original-client/spawns' / ('%s.json' % terr)
            self._spawns[terr] = jload(p) if p.is_file() else None
        doc = self._spawns[terr]
        if doc is None:
            return {'territory': terr, 'file': False}
        groups = [g for g in doc.get('ambient', []) if ((g.get('bnpcName') or {}).get('id') or {}).get('value') == name_id]
        return {'territory': terr, 'file': True, 'groups': len(groups), 'points': sum(g.get('count', 0) for g in groups),
                'tier': sorted({g['bnpcName']['id'].get('tier') for g in groups})}


def derive_tokens(q):
    """(tokens from data, tokens derived from steps, why) - derived tokens that the data list lacks are INFERRED additions."""
    data = set(q.get('capabilities', []))
    der = {}
    for s in q['steps']:
        t = STEP_TOKEN.get(s['type'])
        if t:
            der.setdefault(t, []).append('step %d type %s' % (s['seq'], s['type']))
        if s['type'] == 'enter-area' and s.get('targetEobj'):
            der.setdefault('eobj-interact', []).append('step %d enter-area with EObj target' % s['seq'])
        for it in s.get('interactions', []):
            if it.get('trigger') == 'interact-eobj':
                der.setdefault('eobj-interact', []).append('step %d interaction %s trigger interact-eobj' % (s['seq'], it.get('actorId')))
        if any(k.get('eventEnemy') for k in s.get('kills', [])):
            der.setdefault('event-enemies', []).append('step %d kill with eventEnemy placement' % s['seq'])
    if q.get('questBattles'):
        der.setdefault('quest-battle', []).append('definition questBattles %s' % [b['questBattleId'] for b in q['questBattles']])
    if q.get('instances'):
        der.setdefault('instance-duty', []).append('definition instances %s' % [i.get('cfcId') for i in q['instances']])
    return data, {k: sorted(set(v)) for k, v in der.items()}


def verify(D, q):
    """Re-derivable verification block of one quest (everything is read from sheets / data files; no judgement is stored here)."""
    S = D.sheets
    qid = q['questId']
    v = {'sheetsRead': S.ok}
    issues, notes = [], []
    if not S.ok:
        return {'sheetsRead': False}, [], ['install sheets unreadable: name and Level checks skipped']
    # quest header
    qs = S.quest.get(qid)
    v['quest'] = {'name': q['name'], 'sheetName': (qs or {}).get('Name'), 'nativeId': q['nativeId'], 'sheetId': (qs or {}).get('Id')}
    if not qs or qs.get('Name') != q['name'] or qs.get('Id') != q['nativeId']:
        issues.append('quest header differs from Quest sheet')
    v['previous'] = [{'id': p, 'sheetName': (S.quest.get(p) or {}).get('Name')} for p in q['requirements'].get('previous', [])]
    # NPC references
    npcs = []
    refs = [('issuer', q['issuer']), ('receiver', q['receiver'])] + [('step %d target' % s['seq'], t) for s in q['steps'] for t in s.get('targetEnpc', [])]
    seen = set()
    for role, r in refs:
        key = (r['enpcBaseId'], r.get('levelRow'))
        if key in seen:
            continue
        seen.add(key)
        sn = S.n_enpc(r['enpcBaseId'])
        lv = S.level.get(r.get('levelRow')) if r.get('levelRow') else None
        row_ok = None
        if lv is not None:
            row_ok = lv['Object'] == r['enpcBaseId'] and lv['Territory'] == r['territoryId'] and close(r['position'], [lv['X'], lv['Y'], lv['Z']])
        nf = D.npcs(r['territoryId'])
        placed = None
        if nf is not None:
            placed = any(n.get('enpcBaseId') == r['enpcBaseId'] for n in nf.get('npcs', []))
        npcs.append({'role': role, 'enpcBaseId': r['enpcBaseId'], 'name': r['name'], 'sheetName': sn, 'territory': r['territoryId'],
                     'levelRow': r.get('levelRow'), 'levelRowMatches': row_ok, 'inNpcsDataset': placed})
        if sn != r['name']:
            issues.append('%s: ENpcResident %s is %r, file says %r' % (role, r['enpcBaseId'], sn, r['name']))
        if row_ok is False:
            issues.append('%s: Level row %s does not match NPC %s' % (role, r.get('levelRow'), r['enpcBaseId']))
        if placed is False:
            notes.append('%s: NPC %s not in npcs/%s.json' % (role, r['enpcBaseId'], r['territoryId']))
    v['npcs'] = npcs
    # interaction actors
    acts = []
    for s in q['steps']:
        for it in s.get('interactions', []):
            a = it['actorId']
            if 1000000 <= a < 2000000:
                sn, kind = S.n_enpc(a), 'enpc'
            elif 2000000 <= a < 3000000:
                sn, kind = S.n_eobj(a), 'eobj'
            else:
                sn, kind = None, 'other(non-actor id)'
            sn = sn or None
            nm = it.get('actorName') or None
            ok = None if kind.startswith('other') or not (sn and nm) else (sn == nm)
            if not kind.startswith('other') and bool(sn) != bool(nm):
                (issues if nm and not sn else notes).append('step %d actor %s: name in %s only (sheet %r, file %r)' % (s['seq'], a, 'file' if nm else 'sheet', sn, nm))
            acts.append({'seq': s['seq'], 'actorId': a, 'kind': kind, 'name': it.get('actorName'), 'sheetName': sn, 'nameMatches': ok,
                         'headScene': it.get('headScene'), 'confidence': it.get('confidence'), 'trigger': it.get('trigger')})
            if ok is False:
                issues.append('step %d actor %s: sheet %r vs file %r' % (s['seq'], a, sn, nm))
    v['interactionActors'] = acts
    # kills
    kills = []
    for s in q['steps']:
        for k in s.get('kills', []):
            e = k.get('eventEnemy')
            sn = S.n_bnpc(k['bnpcNameId']) if k.get('bnpcNameId') else None
            row = {'seq': s['seq'], 'bnpcNameId': k.get('bnpcNameId'), 'name': k.get('name'), 'sheetName': sn,
                   'nameMatches': (sn == k.get('name')) if k.get('bnpcNameId') else None, 'bnpcBaseId': k.get('bnpcBaseId'),
                   'qty': k.get('qty'), 'counter': k.get('counter'), 'nameEvidence': k.get('nameEvidence'),
                   'spawn': [D.spawn_summary(t, k.get('bnpcNameId')) for t in k.get('spawnTerritories', [])] if k.get('bnpcNameId') else []}
            if k.get('bnpcNameId') and sn != k.get('name'):
                issues.append('step %d kill name %r vs BNpcName %s %r' % (s['seq'], k.get('name'), k['bnpcNameId'], sn))
            if e:
                p = e.get('placement') or {}
                lv = S.level.get(e.get('levelRow'))
                lok = None
                if lv is not None:
                    lok = (lv['Type'] == 9 and lv['Object'] == k.get('bnpcBaseId') and lv['Territory'] == p.get('territoryId')
                           and close(p.get('position'), [lv['X'], lv['Y'], lv['Z']]))
                    if not lok:
                        issues.append('step %d event enemy Level row %s does not match placement' % (s['seq'], e.get('levelRow')))
                else:
                    issues.append('step %d event enemy Level row %s missing in sheet' % (s['seq'], e.get('levelRow')))
                row['eventEnemy'] = {'levelRow': e.get('levelRow'), 'territory': p.get('territoryId'), 'levelRowMatches': lok}
            hz = []
            if k.get('counter') is None and not e:
                hz.append('kill without counter and without eventEnemy.levelRow: QuestCatalog.Load throws (ClientQuests.cs:197)')
            if k.get('bnpcNameId') is None:
                hz.append('bnpcNameId null: QuestCatalog.Load GetInt32 throws on a null (ClientQuests.cs:199)')
            row['loaderHazards'] = hz
            kills.append(row)
    v['kills'] = kills
    # spawn-group placements (listener rows of this quest)
    sg = D.spawn_groups.get(qid, [])
    v['spawnGroups'] = [{'seq': g['seq'], 'bnpcNameId': g.get('bnpcNameId'), 'tcName': g.get('tcName'), 'territory': g.get('territoryId'), 'kind': g.get('kind'),
                         'placements': len(g.get('placements', [])), 'nameEvidence': g.get('nameEvidence'),
                         'nameMatches': (S.n_bnpc(g['bnpcNameId']) == g.get('tcName')) if g.get('bnpcNameId') else None} for g in sg]
    for g in v['spawnGroups']:
        if g['nameMatches'] is False:
            issues.append('spawn group seq %s name %r differs from BNpcName %s' % (g['seq'], g['tcName'], g['bnpcNameId']))
    # EObj targets: sheet name and Level rows whose Object is the EObj base
    eo = {}
    for s in q['steps']:
        for t in s.get('targetEobj', []):
            if t.get('eobjId'):
                eo.setdefault(t['eobjId'], {'seqs': [], 'name': t.get('name')})['seqs'].append(s['seq'])
        for it in s.get('interactions', []):
            if 2000000 <= it['actorId'] < 3000000:
                eo.setdefault(it['actorId'], {'seqs': [], 'name': it.get('actorName')})['seqs'].append(s['seq'])
    eobjs = []
    for eid, info in sorted(eo.items()):
        rows = [{'levelRow': r, 'territory': S.level[r]['Territory'], 'type': S.level[r]['Type'],
                 'position': [round(S.level[r]['X'], 3), round(S.level[r]['Y'], 3), round(S.level[r]['Z'], 3)]} for r in sorted(S.by_object.get(eid, []))]
        sn = S.n_eobj(eid)
        placed = []
        for p in sorted((D.root / 'data/original-client/npcs').glob('*.json')):
            for o in jload(p).get('eobjs', []):
                if o.get('eobjBaseId') == eid:
                    placed.append({'territory': p.stem, 'instanceId': o.get('instanceId')})
        eobjs.append({'eobjId': eid, 'seqs': sorted(set(info['seqs'])), 'name': info['name'], 'sheetName': sn or None,
                      'nameMatches': None if not (sn and info['name']) else sn == info['name'], 'levelRows': rows, 'inNpcsDataset': placed})
        if sn and info['name'] and sn != info['name']:
            issues.append('EObj %s name %r vs EObjName %r' % (eid, info['name'], sn))
        if not rows:
            notes.append('EObj %s: no Level row has Object = %s (placement OPEN)' % (eid, eid))
    v['eobjs'] = eobjs
    # rewards
    rw = []
    for kind in ('items', 'optionalItems'):
        for it in q.get('rewards', {}).get(kind, []):
            sn = S.n_item(it['itemId'])
            rw.append({'list': kind, 'itemId': it['itemId'], 'name': it.get('name'), 'sheetName': sn, 'nameMatches': sn == it.get('name')})
            if sn != it.get('name'):
                issues.append('reward item %s: sheet %r vs file %r' % (it['itemId'], sn, it.get('name')))
    v['rewardItems'] = rw
    # quest battles and instances
    qbs = []
    ids = {b['questBattleId'] for b in q.get('questBattles', [])}
    for g in q['gates']:
        m = re.match(r'quest battle (\d+):', g)
        if m:
            ids.add(int(m.group(1)))
    for b in sorted(ids):
        p = D.root / 'data/original-client/quest-battles' / ('%d.json' % b)
        row = {'questBattleId': b, 'file': p.is_file(), 'inQuestBattleSheet': b in S.qbsheet}
        if b not in S.qbsheet:
            row['cfcWithContentId'] = [{'cfc': k, 'name': c.get('Name'), 'territoryType': c.get('TerritoryType'), 'contentLinkType': c.get('ContentLinkType')}
                                       for k, c in sorted(S.cfc.items()) if c.get('Content') == b]
            if row['cfcWithContentId']:
                notes.append('questBattleId %d is not a QuestBattle sheet row; ContentFinderCondition.Content = %d on CFC %s (InstanceContent route, INFERRED instance-duty)'
                             % (b, b, [c['cfc'] for c in row['cfcWithContentId']]))
        if p.is_file():
            j = jload(p)
            row.update({'linkedQuest': (j.get('quest') or {}).get('id'), 'territoryTypeIds': (j.get('territory') or {}).get('territoryTypeIds'),
                        'entryConfidence': (j.get('entry') or {}).get('confidence'), 'entrySequence': (j.get('entry') or {}).get('questSequence')})
            if (j.get('quest') or {}).get('id') != qid:
                notes.append('quest-battles/%d.json links quest %s, not %s' % (b, (j.get('quest') or {}).get('id'), qid))
            for t in row['territoryTypeIds'] or []:
                tr = S.tt.get(t) or {}
                row.setdefault('territorySheet', []).append({'id': t, 'name': tr.get('Name'), 'questBattleRow': tr.get('QuestBattle'), 'cfc': tr.get('ContentFinderCondition')})
        qbs.append(row)
    v['questBattles'] = qbs
    ins = []
    for i in q.get('instances', []):
        c = S.cfc.get(i.get('cfcId')) or {}
        ok = c.get('Name') == i.get('name') and c.get('TerritoryType') == i.get('territoryId')
        ins.append({'cfcId': i.get('cfcId'), 'name': i.get('name'), 'sheetName': c.get('Name'), 'territory': i.get('territoryId'), 'sheetTerritory': c.get('TerritoryType'),
                    'matches': ok, 'dutyFile': (D.root / 'data/original-client/duties' / ('cfc-%s.json' % i.get('cfcId'))).is_file()})
        if not ok:
            issues.append('instance CFC %s differs from sheet' % i.get('cfcId'))
    v['instances'] = ins
    # scene map
    sp = D.root / QUESTS / 'scenes' / ('%d.json' % qid)
    sc = {'file': sp.is_file()}
    if sp.is_file():
        sj = jload(sp)
        sc.update({'questId': sj.get('questId'), 'readiness': sj.get('readiness'), 'noScene': sj.get('noScene'), 'confidenceCounts': {}})
        for s in q['steps']:
            for it in s.get('interactions', []):
                sc['confidenceCounts'][it['confidence']] = sc['confidenceCounts'].get(it['confidence'], 0) + 1
        if sj.get('questId') != qid:
            issues.append('scenes file questId differs')
    v['scenes'] = sc
    v['trialFile'] = (D.root / QUESTS / 'trial' / ('%d.json' % qid)).is_file()
    return v, issues, notes


def hazards(q, v):
    """Reasons the quest must never be merged as loadable data, independent of capabilities (INFERRED from the loader code + gates)."""
    h = []
    for k in v.get('kills', []):
        h.extend('step %d: %s' % (k['seq'], x) for x in k['loaderHazards'])
    for g in q['gates']:
        h.append('gate: ' + g)
    if q.get('sceneDispatch') != 'complete':
        h.append('sceneDispatch is %r' % q.get('sceneDispatch'))
    return sorted(set(h))


def build_quest(D, q):
    data_tok, der = derive_tokens(q)
    v, issues, notes = verify(D, q)
    for b in v.get('questBattles', []):
        if b.get('cfcWithContentId'):
            der.setdefault('instance-duty', []).append('questBattleId %d is no QuestBattle sheet row; CFC %s carries it as Content' % (b['questBattleId'], [c['cfc'] for c in b['cfcWithContentId']]))
    required = sorted(data_tok | set(der))
    front, rules = served(D.root)
    srv = front & rules
    missing = sorted(set(required) - srv)
    extra = sorted(set(der) - data_tok)
    out = dict(q)
    out['capabilities'] = required
    out['schema'] = SCHEMA
    out['status'] = 'closed'
    out['registrable'] = False
    out['missingCapabilities'] = missing
    out['e27'] = {
        'lane': 'gap-cap-4',
        'labels': 'MEASURED = sheet row / local data file read by gc4_lib.verify; INFERRED = reasoning from those; OPEN = needs a live session. Nothing here was run in the client.',
        'sourceDefinition': DEFS, 'sourceSha256': D.defs_sha,
        'capabilityTokens': {'fromE25dData': sorted(data_tok), 'derivedFromSteps': der, 'addedByLaneInferred': extra,
                             'served': sorted(srv), 'handOverNeedsEnv': 'OF_QUEST_ALLOW_HANDOVER=1' if 'hand-over' in required else None},
        'verification': v,
        'liveMeasurements': live_measures(q, v, set(required)),
        'shortestLiveMeasurement': (live_measures(q, v, set(required)) or [None])[0],
        'loaderAndGateHazards': hazards(q, v),
        'verificationIssues': issues,
        'verificationNotes': notes,
    }
    return out


def live_measures(q, v, required):
    """Per-capability shortest live measurement, restated from the verified step data (OPEN items; nothing here was observed)."""
    out = []
    steps = {s['seq']: s for s in q['steps']}
    todo = lambda s: ' / '.join(t['text'] for t in s.get('todos', [])) or '(no ToDo text)'
    for s in q['steps']:
        sq = s['seq']
        if s['type'] == 'attune-aetheryte':
            out.append({'cap': 'attune', 'step': sq, 'watch': 'at step %d walk to %s and use the aetheryte; confirm the quest advances only after both are attuned (targets: %s)' % (
                sq, ' and '.join(t['name'] for t in s['targetEnpc']), [t['enpcBaseId'] for t in s['targetEnpc']])})
        if s['type'] == 'use-emote':
            out.append({'cap': 'emote', 'step': sq, 'watch': 'at step %d (%s) perform the emote at the target; log the emote id the client sends and whether the step advances (emote id source: Lua define, OPEN)' % (sq, todo(s))})
        if s['type'] == 'use-action-at-location':
            out.append({'cap': 'use-action', 'step': sq, 'watch': 'at step %d (%s) use the action at the marked place; log the packet kind and counter' % (sq, todo(s))})
        if s['type'] == 'deliver-item':
            out.append({'cap': 'hand-over', 'step': sq, 'watch': 'at step %d (%s) open the trade window at %s, confirm; the step must advance once (env OF_QUEST_ALLOW_HANDOVER=1)' % (
                sq, todo(s), [t['name'] for t in s['targetEnpc']])})
        ee = [k for k in s.get('kills', []) if k.get('eventEnemy')]
        if ee:
            names = sorted({'%s(base %s)' % (k.get('name') or 'name OPEN', k.get('bnpcBaseId')) for k in ee})
            rows = sorted({k['eventEnemy']['levelRow'] for k in ee})
            out.append({'cap': 'event-enemies', 'step': sq, 'watch': 'at step %d (%s) after its trigger, check the client draws %s at Level rows %s with the displayed name verbatim (tools/job_audit/check_enemy_names.py), kill one, then re-enter the zone; counter must not double' % (sq, todo(s), names, rows)})
        elif s['type'] == 'kill' and s.get('kills'):
            names = sorted({k.get('name') or 'name OPEN' for k in s['kills']})
            out.append({'cap': 'event-enemies', 'step': sq, 'watch': 'at step %d (%s) kills %s have no event placement in the data; natural spawn names must be checked in the client' % (sq, todo(s), names)})
        if s['type'] in ('interact-eobj', 'wait-at-location', 'investigate', 'enter-area') or (s['type'] == 'kill' and s.get('targetEobj')):
            es = [e for e in v.get('eobjs', []) if sq in e['seqs'] and 2000000 <= e['eobjId'] < 3000000]
            out.append({'cap': 'eobj-interact', 'step': sq, 'watch': 'at step %d (%s) click or stand at EObj %s; log the carrier packet (Talk 766 / 953 / 994 / selection only) per work/e26/live/eobj-install.md; Level rows %s' % (
                sq, s['type'], [(e['eobjId'], e['name'] or 'unnamed') for e in es], [[r['levelRow'] for r in e['levelRows']] for e in es])})
    for b in v.get('questBattles', []):
        out.append({'cap': 'quest-battle', 'step': None, 'watch': 'QuestBattle %d (%s): walk the quest to the entry (scene confidence %s, sequence %s), accept the prompt, record the zone change, the result and the step after return' % (
            b['questBattleId'], 'file ' + ('present' if b['file'] else 'MISSING'), b.get('entryConfidence'), b.get('entrySequence'))})
    for i in v.get('instances', []):
        out.append({'cap': 'instance-duty', 'step': None, 'watch': 'duty %s (CFC %s, territory %s): enter from the quest step, finish the boss, check the quest advances and the exit returns to the start zone' % (i['name'], i['cfcId'], i['territory'])})
    order = {sq: n for n, sq in enumerate(sorted(steps))}
    out.sort(key=lambda m: (order.get(m['step'], 999), m['cap']))
    return [m for m in out if m['cap'] in required]
