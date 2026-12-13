"""E27 lane msq2x-24-25: validate data/original-client/quests/e27-msq2x-24-25/ against local TC data (read-only; engineering check,
never client behaviour). Sheet reads reuse tools/story/_msq_schema.py (as tools/story/build_msq.py and the e27 msq-b checker do).

Registered quests (register.json "quests"):
  keys      every key QuestCatalog.LoadCore (src/Reimagined.Runs/ClientQuests.cs) reads is present
  sheet     Quest row: Name verbatim, Id (nativeId), ClassJobLevel[0], PreviousQuest[]/PreviousQuestJoin, IssuerStart/IssuerLocation, TargetEnd
  rewards   GilReward, ExpFactor, Reward[]/OptionalItemReward[] + counts; item names verbatim (Item Column9); categoryName (ClassJobCategory Column0)
  npc       issuer / receiver / step targets / interaction actors: ENpcResident Singular verbatim; Level row Object/Territory/position (0.01)
  listener  each step target is a QuestListenerParams listener of that sequence
  text      ToDo text = TEXT_<NATIVE>_TODO_nn, journalText is a SEQ_ row
  scenes    every scene id exists in data/story/scenes/<id>.json; definition interactions == scene map interactions
  order     IsAcceptEvent true-branch order maps 1:1 onto the non-offer scenes (exact count) and every interaction uses its mapped scene;
            a single-speaker scene's speaker name (story speakers) equals the actor's ACTORn define name
  served    capabilities within FrontServedCapabilities; step types accept/talk/report; no kills, EObj, trade, quest battle, duty, order-dp, gates
  chain     previous quests are in playable.json, registered earlier, or listed in needsTestGrant; prerequisitesInList agrees
Open quests (register.json "open"): no definition file; name verbatim; not in playable.json; blocker kind backed by data
  (capability: a closed capability in definitions-e25d; scene-dispatch: event order is not an exact match; no-definition: no record).
Superseded quests (register.json "supersededBy"): owned by another lane; name verbatim; no definition file here; not also OPEN,
  registered or installed here; the owning lane is named. Their inPlayable flag may change when the owning lane merges.
Usage: python -I -B -X utf8 check_msq2x_24_25.py --defs <e27-msq2x-24-25 dir> --repo-root <repo> [--merged] [--json]
Exit 0 = no error.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

INSTALL_EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
QUEST_SCHEMA = 'state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml'
LEVEL_SCHEMA = 'tools/engine_route/town_schemas/Level.yml'
ENPC_SCHEMA = 'tools/engine_route/town_schemas/ENpcResident.yml'
SERVED_STEP_TYPES = {'accept', 'talk', 'report'}
LOADCORE_QUEST_KEYS = ['questId', 'name', 'level', 'requirements', 'issuer', 'receiver', 'steps', 'rewards']
LOADCORE_REQ_KEYS = ['categoryName', 'previous', 'previousJoin']
LOADCORE_STEP_KEYS = ['seq', 'type', 'targetEnpc', 'kills', 'interactions', 'todos', 'scenes', 'targetEobj']
LOADCORE_REWARD_KEYS = ['gil', 'expFactor', 'items', 'optionalItems']
FRONT_KEYS = ['capabilities', 'sceneMapFile', 'nativeId', 'needsTestGrant', 'prerequisitesInList']


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


class Sheets:
    def __init__(self, repo, exd=INSTALL_EXD):
        sys.path.insert(0, str(Path(repo) / 'tools' / 'story'))
        import _msq_schema as S   # noqa: E402
        self.S, self.repo, self.exd = S, Path(repo), Path(exd)
        self._q = {}

    def quest(self, ids):
        miss = set(ids) - set(self._q)
        if miss:
            self._q.update(self.S.read(self.exd, 'Quest', self.repo / QUEST_SCHEMA, rows=miss))
        return {i: self._q[i] for i in ids if i in self._q}

    def level(self, ids):
        return self.S.read(self.exd, 'Level', self.repo / LEVEL_SCHEMA, rows=set(ids))

    def enpc(self, ids):
        return self.S.read(self.exd, 'ENpcResident', self.repo / ENPC_SCHEMA, rows=set(ids), want={'Singular', 'Title'})

    def item(self, ids):
        return self.S.read(self.exd, 'Item', None, rows=set(ids), want={'Column9'})

    def class_job_category(self, ids):
        return self.S.read(self.exd, 'ClassJobCategory', None, rows=set(ids), want={'Column0'})

    def text(self, native):
        serial = int(native.rsplit('_', 1)[1])
        return {r.get('Column0', ''): r.get('Column1', '') for r in self.S.read(self.exd, 'quest/%03d/%s' % (serial // 100, native)).values()}


def served_capabilities(repo):
    src = (Path(repo) / 'src' / 'Reimagined.Runs' / 'ClientQuests.cs').read_text(encoding='utf-8')
    m = re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}', src)
    if not m:
        raise SystemExit('FrontServedCapabilities not found in ClientQuests.cs')
    return set(re.findall(r'"([^"]+)"', m.group(1)))


def listener_rows(sheets, qid):
    row = sheets.quest([qid])[qid]
    out = {}
    for i in range(64):
        who = row.get('QuestListenerParams[%d].Listener' % i)
        if who:
            out.setdefault((row['QuestListenerParams[%d].ActorSpawnSeq' % i], who), i)
    return out


def _seq(tok):
    return 255 if tok == 'SEQ_FINISH' else int(tok.split('_')[1])


def event_order(story, seq0_scenes):
    """IsAcceptEvent true branches in script order -> (seq, actorId); non-offer scenes in id order. exact = equal counts."""
    defines = story['defines']
    chain = []
    for st in story['hooks'].get('IsAcceptEvent', {}).get('steps', []):
        c = st.get('condition')
        if not c or st.get('args') != [True]:
            continue
        pos = [t for t in re.split(r'\s+and\s+', c) if not t.startswith('not ')]
        seq = [re.search(r'== (SEQ_\w+)', t).group(1) for t in pos if 'GetQuestSequence' in t]
        act = [re.search(r'p3 == (\w+)', t).group(1) for t in pos if 'p3 ==' in t]
        if len(seq) != 1 or len(act) != 1 or len(pos) != 2:
            chain.append(None)   # extra condition: not a plain (seq, actor) branch
            continue
        chain.append((_seq(seq[0]), defines[act[0]]['value'], act[0]))
    used0 = {s for v in seq0_scenes.values() for s in v}
    scenes = sorted(s['scene'] for s in story['scenes'] if s['scene'] not in used0)
    exact = None not in chain and len(chain) == len(scenes)
    mp = {(c[0], c[1]): sc for c, sc in zip(chain, scenes)} if exact else {}
    return dict(chain=chain, scenes=scenes, exact=exact, map=mp)


def npcs_of(q):
    out = [('issuer', q['issuer']), ('receiver', q['receiver'])]
    for st in q['steps']:
        out += [('seq %d target' % st['seq'], n) for n in st['targetEnpc']]
    return out


def check(defs_dir, repo, sheets=None, merged=False):
    errors, notes = [], []
    E = errors.append
    defs_dir, repo = Path(defs_dir), Path(repo)
    reg = jload(defs_dir / 'register.json')
    sheets = sheets or Sheets(repo)
    served = served_capabilities(repo)
    playable = jload(repo / 'data' / 'original-client' / 'quests' / 'playable.json')
    listed = {q['questId'] for q in playable['quests']}
    gen = {q['questId']: q for q in jload(repo / 'data/original-client/quests/definitions-e25d.json')['quests']}
    reg_ids = [r['questId'] for r in reg['quests']]
    open_ids = [o['questId'] for o in reg['open']]
    if set(reg_ids) & set(open_ids):
        E('quests and open overlap: %s' % sorted(set(reg_ids) & set(open_ids)))
    if not merged and set(reg_ids) & listed:
        E('already in playable.json: %s' % sorted(set(reg_ids) & listed))
    sup_ids = [s['questId'] for s in reg.get('supersededBy', [])]
    inst_ids = {i['questId'] for i in reg.get('installed', [])}
    for name, other in (('quests', set(reg_ids)), ('open', set(open_ids)), ('installed', inst_ids)):
        if set(sup_ids) & other:
            E('supersededBy and %s overlap: %s' % (name, sorted(set(sup_ids) & other)))
    inv_ids = [r['questId'] for r in reg.get('inventory', [])]
    if sorted(inv_ids) != sorted(set(reg_ids) | set(open_ids) | inst_ids | set(sup_ids)):
        E('inventory != quests + open + installed + supersededBy')
    qrows = sheets.quest(reg_ids + open_ids + inv_ids)
    for r in reg.get('inventory', []):
        row = qrows.get(r['questId'])
        if row is None or row['Name'] != r['name'] or row['Id'] != r['nativeId']:
            E('inventory %d: name/nativeId not verbatim from the Quest sheet' % r['questId'])
        if (r['questId'] in listed) != r['inPlayable'] and not merged and r['questId'] not in sup_ids:
            E('inventory %d: inPlayable flag stale' % r['questId'])
    # ---- superseded (owned by another lane)
    for s in reg.get('supersededBy', []):
        qid = s['questId']
        if (defs_dir / ('%d.json' % qid)).exists() or (defs_dir / 'scenes' / ('%d.json' % qid)).exists():
            E('superseded quest %d has a definition file in this lane' % qid)
        row = qrows.get(qid)
        if row is None or row['Name'] != s['name']:
            E('superseded quest %d name %r != sheet %r' % (qid, s['name'], row and row['Name']))
        if not s.get('lane') or not s.get('file') or 'e27-%s/' % s['lane'] not in s['file']:
            E('superseded quest %d: owning lane / file not named' % qid)
    # ---- open
    msq_by_id = {q['questId']: q for q in jload(repo / 'data/original-client/quests/msq-arr.json')['quests']}
    for o in reg['open']:
        qid = o['questId']
        if (defs_dir / ('%d.json' % qid)).exists() or (defs_dir / 'scenes' / ('%d.json' % qid)).exists():
            E('OPEN quest %d has a definition file' % qid)
        row = qrows.get(qid)
        if row is None or row['Name'] != o['name']:
            E('OPEN quest %d name %r != sheet %r' % (qid, o['name'], row and row['Name']))
        if qid in listed and not merged:
            E('OPEN quest %d is in playable.json' % qid)
        if not o.get('blocker'):
            E('OPEN quest %d has no blocker' % qid)
        g = gen.get(qid)
        if o['kind'] == 'capability':
            if not g or not (set(g.get('capabilities') or []) - served):
                E('OPEN quest %d kind capability but no closed capability in definitions-e25d' % qid)
        elif o['kind'] == 'no-definition':
            if g:
                E('OPEN quest %d kind no-definition but definitions-e25d has it' % qid)
        elif o['kind'] == 'quest-battle':
            battles = {b['questBattleId'] for b in msq_by_id[qid].get('questBattles') or []}
            if not battles or not g or not g.get('gates') or set(g.get('capabilities') or []) - served:
                E('OPEN quest %d needs a blocked quest battle and served capability' % qid)
            elif not all(('quest battle QB%d' % b) in o['blocker'] for b in battles):
                E('OPEN quest %d battle ID missing in blocker' % qid)
        elif o['kind'] == 'scene-dispatch':
            story = jload(repo / 'data' / 'story' / 'scenes' / ('%d.json' % qid))
            seq0 = {0: [s['scene'] for s in next(st for st in g['steps'] if st['seq'] == 0)['scenes']]}
            if event_order(story, seq0)['exact']:
                E('OPEN quest %d kind scene-dispatch but the event order is an exact match' % qid)
            if set(g.get('capabilities') or []) - served:
                E('OPEN quest %d kind scene-dispatch but has a closed capability (use kind capability)' % qid)
        else:
            E('OPEN quest %d: unknown kind %r' % (qid, o['kind']))
    # ---- registered
    seen = set()
    for r in reg['quests']:
        qid = r['questId']
        p = defs_dir / r['definition']
        if not p.exists():
            E('%d: definition file %s missing' % (qid, r['definition']))
            continue
        q = jload(p)
        smap = jload(defs_dir / r['sceneMap'])
        story = jload(repo / 'data' / 'story' / 'scenes' / ('%d.json' % qid))
        row = qrows.get(qid)
        if row is None:
            E('%d: no Quest sheet row' % qid)
            continue
        before = len(errors)
        for k in LOADCORE_QUEST_KEYS + FRONT_KEYS:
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
        for role in ('issuer', 'receiver'):
            if 'enpcBaseId' not in q.get(role, {}):
                E('%d: %s.enpcBaseId missing' % (qid, role))
        if len(errors) > before:
            continue
        if q['questId'] != qid or r.get('name') != q['name']:
            E('%d: register row / file mismatch' % qid)
        # sheet
        if q['name'] != row['Name']:
            E('%d: name %r != Quest sheet %r' % (qid, q['name'], row['Name']))
        if q.get('nativeId') != row['Id']:
            E('%d: nativeId %r != %r' % (qid, q.get('nativeId'), row['Id']))
        if q['level'] != row['ClassJobLevel[0]']:
            E('%d: level %r != %r' % (qid, q['level'], row['ClassJobLevel[0]']))
        prev = [row['PreviousQuest[%d]' % i] for i in range(3) if row['PreviousQuest[%d]' % i]]
        if q['requirements']['previous'] != prev or r['previous'] != prev:
            E('%d: previous %r / register %r != sheet %r' % (qid, q['requirements']['previous'], r['previous'], prev))
        join = {1: 'all', 2: 'any'}.get(row['PreviousQuestJoin'])
        if prev and q['requirements']['previousJoin'] != join:
            E('%d: previousJoin %r != sheet %r' % (qid, q['requirements']['previousJoin'], join))
        if q['issuer']['enpcBaseId'] != row['IssuerStart'] or q['issuer'].get('levelRow') != row['IssuerLocation']:
            E('%d: issuer != Quest.IssuerStart/IssuerLocation' % qid)
        if q['receiver']['enpcBaseId'] != row['TargetEnd']:
            E('%d: receiver != Quest.TargetEnd' % qid)
        # rewards
        rw = q['rewards']

        def slots(item_key, count_key):
            out, i = [], 0
            while ('%s[%d]' % (item_key, i)) in row:
                if row['%s[%d]' % (item_key, i)]:
                    out.append((row['%s[%d]' % (item_key, i)], row.get('%s[%d]' % (count_key, i), 0)))
                i += 1
            return out
        want_items, want_opt = slots('Reward', 'ItemCountReward'), slots('OptionalItemReward', 'OptionalItemCountReward')
        if rw['gil'] != row['GilReward'] or rw['expFactor'] != row['ExpFactor']:
            E('%d: gil/expFactor %r/%r != sheet %r/%r' % (qid, rw['gil'], rw['expFactor'], row['GilReward'], row['ExpFactor']))
        if [(i['itemId'], i['count']) for i in rw['items']] != want_items:
            E('%d: reward items != sheet %r' % (qid, want_items))
        if [(i['itemId'], i['count']) for i in rw['optionalItems']] != want_opt:
            E('%d: optional items != sheet %r' % (qid, want_opt))
        names = sheets.item({i['itemId'] for i in rw['items'] + rw['optionalItems']})
        for i in rw['items'] + rw['optionalItems']:
            if names.get(i['itemId'], {}).get('Column9') != i.get('name'):
                E('%d: item %d name %r != Item sheet %r' % (qid, i['itemId'], i.get('name'), names.get(i['itemId'], {}).get('Column9')))
        cjc = sheets.class_job_category({row['ClassJobCategory0']}).get(row['ClassJobCategory0'], {}).get('Column0')
        if q['requirements']['categoryName'] != cjc:
            E('%d: categoryName %r != ClassJobCategory %r' % (qid, q['requirements']['categoryName'], cjc))
        # npc
        people = npcs_of(q)
        actor_ids = {it['actorId'] for st in q['steps'] for it in st.get('interactions', [])}
        enpc = sheets.enpc({n['enpcBaseId'] for _, n in people} | actor_ids)
        lv = sheets.level({n['levelRow'] for _, n in people if n.get('levelRow')})
        for where, n in people:
            e = enpc.get(n['enpcBaseId'])
            if e is None or e['Singular'] != n['name']:
                E('%d %s: NPC %d name %r != ENpcResident %r' % (qid, where, n['enpcBaseId'], n['name'], e and e['Singular']))
            l_ = lv.get(n.get('levelRow'))
            if l_ is None:
                E('%d %s: NPC %d has no Level row %r' % (qid, where, n['enpcBaseId'], n.get('levelRow')))
                continue
            if l_['Object'] != n['enpcBaseId'] or l_['Territory'] != n.get('territoryId'):
                E('%d %s: Level %d Object/Territory mismatch' % (qid, where, n['levelRow']))
            if math.dist([l_['X'], l_['Y'], l_['Z']], n.get('position') or [1e9, 1e9, 1e9]) > 0.01:
                E('%d %s: position %r != Level %r' % (qid, where, n.get('position'), [l_['X'], l_['Y'], l_['Z']]))
        for st in q['steps']:
            for it in st.get('interactions', []):
                e = enpc.get(it['actorId'])
                if e is None or not e['Singular'] or e['Singular'] != it['actorName']:
                    E('%d seq %d: actor %d name %r != %r' % (qid, st['seq'], it['actorId'], it['actorName'], e and e['Singular']))
        # listener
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
        # text
        text = sheets.text(row['Id'])
        pre = 'TEXT_%s_' % row['Id'].upper()
        seq_texts = {v for k, v in text.items() if k.startswith(pre + 'SEQ_')}
        for st in q['steps']:
            for t in st.get('todos', []):
                want = text.get('%sTODO_%02d' % (pre, t['index']))
                if want != t['text']:
                    E('%d seq %d: ToDo %d text %r != sheet %r' % (qid, st['seq'], t['index'], t['text'], want))
            if st.get('journalText') and st['journalText'] not in seq_texts:
                E('%d seq %d: journalText not a SEQ_ row' % (qid, st['seq']))
        # scenes
        story_scenes = {s['scene'] for s in story['scenes']}
        for st in q['steps']:
            for sc in st.get('scenes', []):
                if sc['scene'] not in story_scenes:
                    E('%d seq %d: step scene %r not in the decoded script' % (qid, st['seq'], sc['scene']))
            if st['seq'] not in (0,) and st.get('scenes'):
                who = {n['enpcBaseId'] for n in st['targetEnpc']}
                it = next((i for i in st['interactions'] if i['actorId'] in who and i.get('completesStep')), None)
                if it is None or [s['scene'] for s in st['scenes']] != [p_['scene'] for p_ in it['playPlan']]:
                    E('%d seq %d: prefilled step scenes do not equal the completing interaction' % (qid, st['seq']))
            for it in st.get('interactions', []):
                for pp in [{'scene': it['headScene']}] + it['playPlan']:
                    if pp['scene'] not in story_scenes:
                        E('%d seq %d actor %d: scene %r not in the decoded script' % (qid, st['seq'], it['actorId'], pp['scene']))
                m = next((x for x in smap['interactions'] if x['sequence'] == st['seq'] and x['actor']['id'] == it['actorId']), None)
                if m is None or m['headScene'] != it['headScene'] or [p_['scene'] for p_ in m['playPlan']] != [p_['scene'] for p_ in it['playPlan']] \
                        or bool(m['completesStep']) != bool(it['completesStep']) or m['confidence'] != it['confidence']:
                    E('%d seq %d actor %d: step interaction and scene map disagree' % (qid, st['seq'], it['actorId']))
            completing = [i for i in st.get('interactions', []) if i.get('completesStep')]
            who = {n['enpcBaseId'] for n in st['targetEnpc']}
            if st['seq'] != 0 and not any(i['actorId'] in who for i in completing):
                E('%d seq %d: no completing interaction for the step target' % (qid, st['seq']))
        if smap.get('questId') != qid:
            E('%d: scene map questId mismatch' % qid)
        def_pairs = {(st['seq'], it['actorId']) for st in q['steps'] for it in st.get('interactions', [])}
        map_pairs = {(m['sequence'], m['actor']['id']) for m in smap['interactions']}
        if def_pairs != map_pairs:
            E('%d: interactions differ between definition and scene map: %s' % (qid, sorted(def_pairs ^ map_pairs)))
        for m in smap['interactions']:
            for s in m['scenes'] + m['playPlan']:
                if s['scene'] not in story_scenes:
                    E('%d scene map seq %d: scene %r not in the decoded script' % (qid, m['sequence'], s['scene']))
        # order
        seq0 = {0: [p_['scene'] for st in q['steps'] if st['seq'] == 0 for it in st['interactions'] for p_ in it['playPlan']]}
        eo = event_order(story, seq0)
        if not eo['exact']:
            E('%d: event order is not an exact count match (%d branches, %d scenes)' % (qid, len(eo['chain']), len(eo['scenes'])))
        else:
            for st in q['steps']:
                if st['seq'] == 0:
                    continue
                for it in st['interactions']:
                    want = eo['map'].get((st['seq'], it['actorId']))
                    if want is None or it['headScene'] != want:
                        E('%d seq %d actor %d: head scene %r != event-order scene %r' % (qid, st['seq'], it['actorId'], it['headScene'], want))
            spk = {s['scene']: {x.get('speakerKey') for x in s['steps'] if x.get('speakerKey')} for s in story['scenes']}
            dname = {v['value']: v.get('name') for k, v in story['defines'].items() if re.match(r'ACTOR\d+$', k)}
            for (sq, aid), sc in eo['map'].items():
                keys = spk.get(sc, set())
                if len(keys) == 1:
                    nm = (story.get('speakers') or {}).get(next(iter(keys)), {}).get('name')
                    if nm is not None and nm != dname.get(aid):
                        E('%d: scene %d speaker %s (%s) != event-order actor %d (%s)' % (qid, sc, next(iter(keys)), nm, aid, dname.get(aid)))
        # served
        bad = sorted(set(q.get('capabilities') or []) - served)
        if bad:
            E('%d: capabilities not served %s' % (qid, bad))
        for st in q['steps']:
            if st['type'] not in SERVED_STEP_TYPES:
                E('%d seq %d: step type %s not served' % (qid, st['seq'], st['type']))
            if st['kills'] or st.get('targetEobj'):
                E('%d seq %d: kills / EObj present' % (qid, st['seq']))
            for it in st.get('interactions', []):
                if it.get('startsQuestBattle') or it.get('tradeItems') or it.get('handsOverItems'):
                    E('%d seq %d: quest battle / trade interaction' % (qid, st['seq']))
                if it.get('confidence') == 'order-dp':
                    E('%d seq %d actor %d: still order-dp' % (qid, st['seq'], it['actorId']))
        if q.get('instances') or q.get('questBattles'):
            E('%d: duty / quest battle listed' % qid)
        if q.get('gates'):
            E('%d: generator gates remain %s' % (qid, q['gates']))
        # chain
        grant = set(q.get('needsTestGrant') or [])
        if grant != set(r.get('needsTestGrant') or []):
            E('%d: needsTestGrant differs between register and definition' % qid)
        for pq in prev:
            if pq not in listed and pq not in seen and pq not in grant:
                E('%d: previous %d neither in playable.json, registered earlier, nor in needsTestGrant' % (qid, pq))
            if pq in grant and (pq in listed or pq in seen):
                E('%d: needsTestGrant lists %d which is available' % (qid, pq))
        if bool(q.get('prerequisitesInList')) != (not grant):
            E('%d: prerequisitesInList disagrees with needsTestGrant' % qid)
        seen.add(qid)
        notes.append('%d %s: %d steps, %d NPC placements, event order %d/%d' % (qid, q['name'], len(q['steps']), len(people),
                                                                               len(eo['chain']), len(eo['scenes'])))
    notes.append('%d registered, %d OPEN, %d installed, %d superseded by another lane' % (len(reg_ids), len(open_ids), len(reg.get('installed', [])),
                                                                                       len(sup_ids)))
    return errors, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--defs', required=True)
    ap.add_argument('--repo-root', required=True)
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
