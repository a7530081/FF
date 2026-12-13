"""E27 lane gap-cap-1: validate data/original-client/quests/e27-gap-cap-1/ against the local TC sheets and project data (read-only).

Engineering check only; it says nothing about client behaviour. Per quest (register.json "held"):
  files     every held quest has <id>.json and every <id>.json is held; no quest is in `register` (nothing is open for play)
  keys      keys QuestCatalog.LoadCore reads are present; steps carry the keys the front reads
  sheet     Quest row: Name, Id, ClassJobLevel[0], PreviousQuest[]/Join, IssuerStart/IssuerLocation, TargetEnd, rewards (items verbatim from
            Item), ClassJobCategory name
  npc       issuer / receiver / step targets / interaction actors: ENpcResident Singular verbatim; Level row Object / Territory / position
  listener  every step target is a QuestListenerParams listener of that sequence
  text      ToDo texts and journal texts are rows of the quest text sheet
  scenes    every scene id exists in data/story/scenes/<id>.json; step interactions agree with data/original-client/quests/scenes/<id>.json
  eobj      EObjName verbatim (empty name = unnamed); Level rows (Object, Territory, position); every step EObj is a Quest.QuestParams EOBJECTn;
            client-layout candidates (data/original-client/npcs/*.json eobjs[]) match the recorded copy
  enemies   BNpcName text verbatim for every kill and every ENEMYn row; ENEMYn Level rows are type 9 with Object = recorded BNpcBase and the
            recorded territory / position; every kill Level row is an ENEMYn of the quest
  items     trade event items verbatim from EventItem
  duty      ContentFinderCondition name verbatim for instances[]; QuestBattle rows exist for the quest battle ids
  tokens    requiresCapabilities = tokens re-derived by build_gap_cap_1.derive_tokens; all within the known vocabulary; the quest file carries
            exactly these in `capabilities`; every quest keeps at least one token that is NOT served (closed) - otherwise it is reported as a note
            (NOW SERVABLE) so the integrator can register it
  open      the recorded open items are structurally valid (code, label in MEASURED/INFERRED/OPEN, detail)
Usage: python -I -B -X utf8 check_gap_cap_1.py --repo-root <repo> [--defs <dir>] [--merged] [--json]
Exit 0 = no error.
"""
import argparse
import importlib.util
import json
import math
import re
import sys
from pathlib import Path

INSTALL_EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
QUEST_SCHEMA = 'state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml'
LEVEL_SCHEMA = 'tools/engine_route/town_schemas/Level.yml'
ENPC_SCHEMA = 'tools/engine_route/town_schemas/ENpcResident.yml'
LOADCORE_QUEST_KEYS = ['questId', 'name', 'level', 'requirements', 'issuer', 'receiver', 'steps', 'rewards']
LOADCORE_REQ_KEYS = ['categoryName', 'previous', 'previousJoin']
LOADCORE_STEP_KEYS = ['seq', 'type', 'targetEnpc', 'kills', 'interactions', 'todos', 'scenes', 'targetEobj']
LOADCORE_REWARD_KEYS = ['gil', 'expFactor', 'items', 'optionalItems']
FRONT_KEYS = ['capabilities', 'sceneMapFile', 'nativeId']
LABELS = {'MEASURED', 'INFERRED', 'OPEN'}


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


class Sheets:
    def __init__(self, repo, exd=INSTALL_EXD):
        sys.path.insert(0, str(Path(repo) / 'tools' / 'story'))
        import _msq_schema as S   # noqa: E402
        self.S, self.repo, self.exd = S, Path(repo), Path(exd)

    def raw(self, name, ids, schema=None, want=None):
        return self.S.read(self.exd, name, (self.repo / schema) if schema else None, rows=set(ids), want=want)

    def quest(self, ids):
        return self.raw('Quest', ids, QUEST_SCHEMA)

    def level(self, ids):
        return self.raw('Level', ids, LEVEL_SCHEMA)

    def enpc(self, ids):
        return self.raw('ENpcResident', ids, ENPC_SCHEMA, want={'Singular', 'Title'})

    def item(self, ids):
        return self.raw('Item', ids, None, want={'Column9'})

    def class_job_category(self, ids):
        return self.raw('ClassJobCategory', ids, None, want={'Column0'})

    def bnpc_name(self, ids):
        return self.raw('BNpcName', ids, None, want={'Column0'})

    def eobj_name(self, ids):
        return self.raw('EObjName', ids, None, want={'Column0'})

    def event_item(self, ids):
        return self.raw('EventItem', ids, None, want={'Column0'})

    def cfc(self, ids):
        return self.raw('ContentFinderCondition', ids, None, want={'Column43'})

    def quest_battle(self, ids):
        return self.raw('QuestBattle', ids, None, want={'Column4'})

    def text(self, native):
        serial = int(native.rsplit('_', 1)[1])
        name = 'quest/%03d/%s' % (serial // 100, native)
        return {r.get('Column0', ''): r.get('Column1', '') for r in self.S.read(self.exd, name).values()}


def served_sets(repo):
    src = (Path(repo) / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf-8')
    m = re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}', src)
    host = set(re.findall(r'"([^"]+)"', m.group(1)))
    ef = (Path(repo) / 'work/original-client-run/event_flow.py').read_text(encoding='utf-8')
    m2 = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', ef, re.M)
    return host, set(re.findall(r"'([^']+)'", m2.group(1)))


def load_builder(here):
    spec = importlib.util.spec_from_file_location('build_gap_cap_1', str(here / 'build_gap_cap_1.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def npcs_of(q):
    out = [('issuer', q['issuer']), ('receiver', q['receiver'])]
    for st in q['steps']:
        out += [('seq %d target' % st['seq'], n) for n in st['targetEnpc']]
    return out


def near(a, b, tol=0.01):
    return a is not None and b is not None and math.dist(a, b) <= tol


def check(defs_dir, repo, sheets=None, merged=False):
    errors, notes = [], []
    E = errors.append
    defs_dir, repo = Path(defs_dir), Path(repo)
    reg = jload(defs_dir / 'register.json')
    sheets = sheets or Sheets(repo)
    builder = load_builder(defs_dir)
    host, front = served_sets(repo)
    served = host & front
    playable = jload(repo / 'data/original-client/quests/playable.json')
    listed = {q['questId'] for q in playable['quests']}
    tm_ids = {x['questId'] for x in jload(repo / 'data/original-client/quests/trade-multi.json')['quests']}
    held = {h['questId']: h for h in reg['held']}
    if reg['register']:
        E('register is not empty: %s (this lane opens nothing)' % [r.get('questId') for r in reg['register']])
    files = {int(p.stem) for p in defs_dir.glob('*.json') if p.stem.isdigit()}
    if files != set(held):
        E('files %s != held %s' % (sorted(files), sorted(held)))
    for r in reg.get('alreadyListed', []):
        pq = next((x for x in playable['quests'] if x['questId'] == r['questId']), None)
        qr = sheets.quest([r['questId']]).get(r['questId'])
        if pq is None or qr is None or pq['name'] != qr['Name'] or r['name'] != qr['Name']:
            E('%d: alreadyListed quest is not in playable.json or its name differs from the Quest sheet' % r['questId'])
        elif not set(r['tokens']) <= set(pq.get('capabilities') or []):
            E('%d: playable.json capabilities %s lack the lane tokens %s' % (r['questId'], pq.get('capabilities'), r['tokens']))
        else:
            notes.append('%d %s: already listed in playable.json with %s (no second definition)' % (r['questId'], qr['Name'], pq.get('capabilities')))
    ids = sorted(held)
    qrows = sheets.quest(ids)
    # layout index for the EObj copy check
    layout = {}
    for f in sorted((repo / 'data/original-client/npcs').glob('*.json')):
        for e in jload(f).get('eobjs', []):
            layout.setdefault(e['eobjBaseId'], {})[(f.stem, e['instanceId'])] = e
    for qid in ids:
        h = held[qid]
        p = defs_dir / h['definition']
        if not p.exists():
            E('%d: definition file missing' % qid)
            continue
        q = jload(p)
        row = qrows.get(qid)
        if row is None:
            E('%d: no Quest sheet row' % qid)
            continue
        before = len(errors)
        for k in LOADCORE_QUEST_KEYS + FRONT_KEYS + ['e27gc1']:
            if k not in q:
                E('%d: missing key %s' % (qid, k))
        for k in LOADCORE_REQ_KEYS:
            if k not in q.get('requirements', {}):
                E('%d: missing requirements.%s' % (qid, k))
        for k in LOADCORE_REWARD_KEYS:
            if k not in q.get('rewards', {}):
                E('%d: missing rewards.%s' % (qid, k))
        for st in q.get('steps', []):
            for k in LOADCORE_STEP_KEYS:
                if k not in st:
                    E('%d seq %s: missing step key %s' % (qid, st.get('seq'), k))
        if len(errors) > before:
            continue
        g = q['e27gc1']
        story = jload(repo / ('data/story/scenes/%d.json' % qid))
        smap = jload(repo / 'data/original-client/quests' / q['sceneMapFile'])
        if not merged and qid in listed:
            E('%d: already in playable.json' % qid)
        # ---- sheet
        if q['name'] != row['Name'] or h['name'] != row['Name']:
            E('%d: name %r / register %r != Quest sheet %r' % (qid, q['name'], h['name'], row['Name']))
        if q['nativeId'] != row['Id']:
            E('%d: nativeId %r != %r' % (qid, q['nativeId'], row['Id']))
        if q['level'] != row['ClassJobLevel[0]']:
            E('%d: level %r != %r' % (qid, q['level'], row['ClassJobLevel[0]']))
        prev = [row['PreviousQuest[%d]' % i] for i in range(3) if row['PreviousQuest[%d]' % i]]
        if q['requirements']['previous'] != prev or h['previous'] != prev:
            E('%d: previous %r / register %r != sheet %r' % (qid, q['requirements']['previous'], h['previous'], prev))
        join = {1: 'all', 2: 'any'}.get(row['PreviousQuestJoin'])
        if prev and q['requirements']['previousJoin'] != join:
            E('%d: previousJoin %r != sheet %r' % (qid, q['requirements']['previousJoin'], join))
        if q['issuer']['enpcBaseId'] != row['IssuerStart'] or q['issuer'].get('levelRow') != row['IssuerLocation']:
            E('%d: issuer != Quest.IssuerStart/IssuerLocation' % qid)
        if q['receiver']['enpcBaseId'] != row['TargetEnd']:
            E('%d: receiver != Quest.TargetEnd' % qid)
        rw = q['rewards']

        def slots(item_key, count_key):
            out, i = [], 0
            while ('%s[%d]' % (item_key, i)) in row:
                if row['%s[%d]' % (item_key, i)]:
                    out.append((row['%s[%d]' % (item_key, i)], row.get('%s[%d]' % (count_key, i), 0)))
                i += 1
            return out
        if rw['gil'] != row['GilReward'] or rw['expFactor'] != row['ExpFactor']:
            E('%d: gil/expFactor mismatch' % qid)
        if [(i['itemId'], i['count']) for i in rw['items']] != slots('Reward', 'ItemCountReward'):
            E('%d: reward items != sheet' % qid)
        if [(i['itemId'], i['count']) for i in rw['optionalItems']] != slots('OptionalItemReward', 'OptionalItemCountReward'):
            E('%d: optional reward items != sheet' % qid)
        inames = sheets.item({i['itemId'] for i in rw['items'] + rw['optionalItems']})
        for i in rw['items'] + rw['optionalItems']:
            if inames.get(i['itemId'], {}).get('Column9') != i.get('name'):
                E('%d: item %d name %r != Item sheet %r' % (qid, i['itemId'], i.get('name'), inames.get(i['itemId'], {}).get('Column9')))
        cjc = sheets.class_job_category({row['ClassJobCategory0']}).get(row['ClassJobCategory0'], {}).get('Column0')
        if q['requirements']['categoryName'] != cjc:
            E('%d: categoryName %r != ClassJobCategory %r' % (qid, q['requirements']['categoryName'], cjc))
        # ---- npc
        people = npcs_of(q)
        actor_ids = {it['actorId'] for st in q['steps'] for it in st.get('interactions', []) if it['actorId'] < 2000000}
        enpc = sheets.enpc({n['enpcBaseId'] for _, n in people} | actor_ids)
        lv = sheets.level({n['levelRow'] for _, n in people if n.get('levelRow')})
        for where, n in people:
            e = enpc.get(n['enpcBaseId'])
            if e is None or e['Singular'] != n['name']:
                E('%d %s: NPC %d name %r != ENpcResident %r' % (qid, where, n['enpcBaseId'], n['name'], e and e['Singular']))
            if n.get('levelRow') is None:
                res = [r for r in g['npcPlacementsResolved'] if r['enpcBaseId'] == n['enpcBaseId'] and where == 'seq %d target' % r['seq']]
                ql = [c for r in res for c in r['layoutCandidates'] if c['questLayer']]
                if not ql and not any(o['code'] == 'npc-placement' for o in h['open']):
                    E('%d %s: NPC %d unplaced and no npc-placement open item' % (qid, where, n['enpcBaseId']))
                for c in ql:
                    cl = sheets.level({c['levelRow']}).get(c['levelRow']) if c.get('levelRow') else None
                    if cl is None or cl['Object'] != n['enpcBaseId'] or cl['Territory'] != c['territory'] or not near([cl['X'], cl['Y'], cl['Z']], c['position'], 0.01):
                        E('%d %s: layout candidate Level row %r does not match the sheet' % (qid, where, c.get('levelRow')))
                continue
            l = lv.get(n.get('levelRow'))
            if l is None:
                E('%d %s: NPC %d has no Level row %r' % (qid, where, n['enpcBaseId'], n.get('levelRow')))
                continue
            if l['Object'] != n['enpcBaseId'] or l['Territory'] != n.get('territoryId'):
                E('%d %s: Level %d Object/Territory mismatch' % (qid, where, n['levelRow']))
            if not near([l['X'], l['Y'], l['Z']], n.get('position')):
                E('%d %s: position %r != Level %r' % (qid, where, n.get('position'), [l['X'], l['Y'], l['Z']]))
        for st in q['steps']:
            for it in st.get('interactions', []):
                if it['actorId'] >= 2000000:
                    continue
                e = enpc.get(it['actorId'])
                # an actor without a name in the sheet is recorded with name None (event-only NPC rows have empty Singular)
                if e is None or (e['Singular'] or None) != (it['actorName'] or None):
                    E('%d seq %d: actor %d name %r != %r' % (qid, st['seq'], it['actorId'], it['actorName'], e and e['Singular']))
        # ---- listener
        lis = {}
        for i in range(64):
            who = row.get('QuestListenerParams[%d].Listener' % i)
            if who:
                lis.setdefault(row['QuestListenerParams[%d].ActorSpawnSeq' % i], set()).add(who)
        for st in q['steps']:
            if st['seq'] == 0:
                continue
            for n in st['targetEnpc']:
                if n['enpcBaseId'] not in lis.get(st['seq'], set()):
                    E('%d seq %d: target %d is not a listener of that sequence' % (qid, st['seq'], n['enpcBaseId']))
        # ---- text
        text = sheets.text(row['Id'])
        pre = 'TEXT_%s_' % row['Id'].upper()
        seq_texts = {v for k, v in text.items() if k.startswith(pre + 'SEQ_')}
        for st in q['steps']:
            for t in st.get('todos', []):
                if text.get('%sTODO_%02d' % (pre, t['index'])) != t['text']:
                    E('%d seq %d: ToDo %d text differs from the sheet' % (qid, st['seq'], t['index']))
            if st.get('journalText') and st['journalText'] not in seq_texts:
                E('%d seq %d: journalText not a SEQ_ row' % (qid, st['seq']))
        # ---- scenes
        story_scenes = {s['scene'] for s in story['scenes']}
        for st in q['steps']:
            for it in st.get('interactions', []):
                for n in [it['headScene']] + [pp['scene'] for pp in it['playPlan']]:
                    if n not in story_scenes:
                        E('%d seq %d actor %d: scene %r not in the decoded script' % (qid, st['seq'], it['actorId'], n))
                m = next((x for x in smap['interactions'] if x['sequence'] == st['seq'] and x['actor']['id'] == it['actorId'] and x['headScene'] == it['headScene']), None)
                if m is None:
                    E('%d seq %d actor %d scene %d: no matching scene-map interaction' % (qid, st['seq'], it['actorId'], it['headScene']))
        # ---- eobj
        qp_eobj = set(g['questParams']['eobjectIds'])
        qparams = sheets.quest([qid])[qid]
        sheet_params = [(qparams['QuestParams[%d].ScriptInstruction' % i], qparams['QuestParams[%d].ScriptArg' % i]) for i in range(128)
                        if ('QuestParams[%d].ScriptInstruction' % i) in qparams and qparams['QuestParams[%d].ScriptInstruction' % i]]
        if [(x['instruction'], x['arg']) for x in g['questParams']['instructions']] != sheet_params:
            E('%d: recorded QuestParams differ from the Quest sheet row' % qid)
        sheet_eobj = {v for k, v in sheet_params if re.fullmatch(r'EOBJECT\d+', k)}
        if qp_eobj != sheet_eobj:
            E('%d: recorded EOBJECT ids %s != sheet %s' % (qid, sorted(qp_eobj), sorted(sheet_eobj)))
        step_eobj_all = [e for st in q['steps'] for e in st.get('targetEobj') or []]   # every occurrence is checked (a quest lists an EObj in several steps)
        step_eobj = {e['eobjId']: e for e in step_eobj_all}
        en = sheets.eobj_name(set(step_eobj))
        eob_levels = sheets.level({e['levelRow'] for e in step_eobj.values() if e.get('levelRow')})
        for e in step_eobj_all:
            eid = e['eobjId']
            if eid not in sheet_eobj and not e.get('levelRow'):
                E('%d: step EObj %d is not a QuestParams EOBJECTn' % (qid, eid))
            nm = (en.get(eid) or {}).get('Column0') or None
            if nm != (e.get('name') or None):
                E('%d: EObj %d name %r != EObjName %r' % (qid, eid, e.get('name'), nm))
            if e.get('levelRow'):
                l = eob_levels.get(e['levelRow'])
                if l is None or l['Object'] != eid or l['Territory'] != e.get('territoryId') or not near([l['X'], l['Y'], l['Z']], e.get('position')):
                    E('%d: EObj %d Level row %r does not match the sheet' % (qid, eid, e['levelRow']))
            rec = g['eobjPlacements'].get(str(eid))
            if rec is None:
                E('%d: EObj %d has no recorded placement block' % (qid, eid))
                continue
            for c in rec['layoutCandidates']:
                src = layout.get(eid, {}).get((str(c['territory']), c['instanceId']))
                if src is None or not near(src['position'], c['position'], 0.001) or src['layer'] != c['layer']:
                    E('%d: EObj %d layout candidate %r is not in data/original-client/npcs' % (qid, eid, (c['territory'], c['instanceId'])))
            if not e.get('levelRow') and not rec['layoutCandidates']:
                if not any(o['code'] == 'eobj-placement' for o in h['open']):
                    E('%d: EObj %d is unplaced but no eobj-placement open item' % (qid, eid))
        # ---- enemies
        names_needed = {k['bnpcNameId'] for st in q['steps'] for k in st.get('kills') or []} | {r['bnpcNameId'] for r in g['questParams']['enemyRows'] if r['bnpcNameId'] is not None}
        bn = sheets.bnpc_name(names_needed)
        enemy_ids = {r['levelRow'] for r in g['questParams']['enemyRows']}
        sheet_enemy = [v for k, v in sheet_params if re.fullmatch(r'ENEMY\d+', k)]
        if [r['levelRow'] for r in g['questParams']['enemyRows']] != sheet_enemy:
            E('%d: recorded ENEMYn rows != sheet' % qid)
        elv = sheets.level(enemy_ids | {(k.get('eventEnemy') or {}).get('levelRow') for st in q['steps'] for k in st.get('kills') or [] if k.get('eventEnemy')})
        for st in q['steps']:
            for k in st.get('kills') or []:
                if (bn.get(k['bnpcNameId']) or {}).get('Column0') != k['name']:
                    E('%d seq %d: kill BNpcName %d %r != sheet %r' % (qid, st['seq'], k['bnpcNameId'], k['name'], (bn.get(k['bnpcNameId']) or {}).get('Column0')))
                ee = k.get('eventEnemy')
                if ee:
                    if ee['levelRow'] not in enemy_ids:
                        E('%d seq %d: kill Level row %d is not an ENEMYn of the quest' % (qid, st['seq'], ee['levelRow']))
                    l = elv.get(ee['levelRow'])
                    if l is None or l['Type'] != 9 or l['Object'] != k.get('bnpcBaseId'):
                        E('%d seq %d: kill Level row %d is not a type-9 row of BNpcBase %r' % (qid, st['seq'], ee['levelRow'], k.get('bnpcBaseId')))
        for r in g['questParams']['enemyRows']:
            l = elv.get(r['levelRow'])
            if l is None or l['Type'] != 9 or l['Object'] != r['bnpcBaseId'] or l['Territory'] != r['territory'] or not near([l['X'], l['Y'], l['Z']], r['position'], 0.002):
                E('%d: ENEMY row %d does not match the Level sheet' % (qid, r['levelRow']))
            if r['bnpcNameId'] is not None and (bn.get(r['bnpcNameId']) or {}).get('Column0') != r['name']:
                E('%d: ENEMY row %d name %r != BNpcName %d %r' % (qid, r['levelRow'], r['name'], r['bnpcNameId'], (bn.get(r['bnpcNameId']) or {}).get('Column0')))
        # ---- items
        titems = [(t['eventItemId'], t['name']) for st in q['steps'] for it in st['interactions'] for t in it.get('tradeItems') or []]
        if titems:
            ei = sheets.event_item({i for i, _ in titems})
            for iid, nm in titems:
                if (ei.get(iid) or {}).get('Column0') != nm:
                    E('%d: event item %d name %r != EventItem %r' % (qid, iid, nm, (ei.get(iid) or {}).get('Column0')))
        # ---- duty / quest battle
        if q.get('instances'):
            cf = sheets.cfc({x['cfcId'] for x in q['instances']})
            for x in q['instances']:
                if (cf.get(x['cfcId']) or {}).get('Column43') != x['name']:
                    E('%d: CFC %d name %r != ContentFinderCondition %r' % (qid, x['cfcId'], x['name'], (cf.get(x['cfcId']) or {}).get('Column43')))
        qbs = {it['startsQuestBattle']['questBattleId'] for st in q['steps'] for it in st['interactions'] if it.get('startsQuestBattle')}
        qbs |= {x['questBattleId'] for x in q.get('questBattles') or []}
        if qbs:
            qb = sheets.quest_battle(qbs)
            for b in qbs:
                if b not in qb:
                    E('%d: QuestBattle row %d missing' % (qid, b))
        # ---- tokens
        want, _ = builder.derive_tokens(json.loads(json.dumps(jload(repo / 'data/original-client/quests/definitions-e25d.json') and next(x for x in jload(repo / 'data/original-client/quests/definitions-e25d.json')['quests'] if x['questId'] == qid))), tm_ids, story)
        if h['requiresCapabilities'] != want or q['capabilities'] != want or g['requiresCapabilities'] != want:
            E('%d: tokens register %r / file %r / re-derived %r differ' % (qid, h['requiresCapabilities'], q['capabilities'], want))
        for t in want:
            if t not in builder.KNOWN_TOKENS:
                E('%d: unknown capability token %r' % (qid, t))
        closed_now = [t for t in want if t not in served]
        if h['closedTokens'] != [t for t in want if t not in served] and not merged:
            notes.append('%d: closed tokens changed since the build: recorded %s, now %s' % (qid, h['closedTokens'], closed_now))
        if not closed_now:
            notes.append('%d %s: NOW SERVABLE by capability (all tokens %s served); still check the open items before registering' % (qid, q['name'], want))
        # ---- open items
        for o in h['open']:
            if not (o.get('code') and o.get('detail') and o.get('label') in LABELS):
                E('%d: malformed open item %r' % (qid, o))
        if not h.get('shortestMeasurement') and want:
            E('%d: no shortest live measurement recorded' % qid)
        notes.append('%d %s: %d steps, %d NPC rows, %d EObj, %d ENEMY rows, tokens %s, %d open items' % (
            qid, q['name'], len(q['steps']), len(people), len(step_eobj), len(g['questParams']['enemyRows']), want, len(h['open'])))
    return errors, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--defs', default=str(Path(__file__).resolve().parent))
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--merged', action='store_true')
    a = ap.parse_args()
    errors, notes = check(a.defs, a.repo_root, merged=a.merged)
    if a.json:
        print(json.dumps({'errors': errors, 'notes': notes}, ensure_ascii=False, indent=1))
    else:
        for n in notes:
            print('ok  ', n)
        for e in errors:
            print('FAIL', e)
        print('%d error(s)' % len(errors))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
