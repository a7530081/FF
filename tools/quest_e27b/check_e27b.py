"""E27 msq-b: validate data/original-client/quests/e27-b/ against the local TC sheets (read-only; engineering check, never client behaviour).

Checks per registered quest (register.json "register"):
  keys      every key QuestCatalog.LoadCore (src/Reimagined.Runs/ClientQuests.cs) reads with GetProperty is present
  sheet     Quest row: Name verbatim, Id (nativeId), ClassJobLevel[0], PreviousQuest[] / PreviousQuestJoin, IssuerStart/IssuerLocation, TargetEnd
  npc       every issuer / receiver / step target / interaction actor: ENpcResident Singular verbatim; Level row exists, Level.Object = the NPC,
            Level.Territory = territoryId, position within 0.01
  listener  every step target NPC is a QuestListenerParams listener of that sequence (ActorSpawnSeq)
  text      every ToDo text = TEXT_<NATIVE>_TODO_<index> of the quest text sheet; journalText is a SEQ_ row of that sheet
  scenes    every scene id (step interactions, scene map) exists in data/story/scenes/<id>.json; the step interactions and the scene map agree
  speakers  one speaker key per actor across the quest and no key shared by two actors (scenes with several speakers are skipped)
  served    capabilities within FrontServedCapabilities (parsed from ClientQuests.cs); no kills, EObj, quest battle, trade, duty
  chain     previous quests are in playable.json or earlier in the register list; register list order follows the chain
  rewards   gil, expFactor, Reward[] / ItemCountReward[] and OptionalItemReward[] / OptionalItemCountReward[] of the Quest row; item names
            verbatim from Item Column9; categoryName = ClassJobCategory Column0 of ClassJobCategory0
  open      no OPEN quest has a definition file (closed content stays closed); OPEN names are the Quest sheet names
Usage: python -I -B -X utf8 check_e27b.py --defs <e27-b dir> --repo-root <repo> [--merged] [--json]
  --merged: verify the installed rows, shared scenes, scene index and blocked list
Exit 0 = no error.
"""
import argparse
import json
import math
import os
import re
import sys
from pathlib import Path

# Default: the read-only TC install export. Override with --exd or the E27B_EXD environment variable.
INSTALL_EXD = Path(os.environ.get('E27B_EXD') or 'D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
# Repo-relative pinned Quest schema (same file tools/story/build_msq.py uses). It lives under state/, which git does not track;
# override with --quest-schema or E27B_QUEST_SCHEMA (absolute or repo-relative) on a clean clone.
QUEST_SCHEMA = os.environ.get('E27B_QUEST_SCHEMA') or 'state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml'
LEVEL_SCHEMA = 'tools/engine_route/town_schemas/Level.yml'
ENPC_SCHEMA = 'tools/engine_route/town_schemas/ENpcResident.yml'
SERVED_STEP_TYPES = {'accept', 'talk', 'report'}
LOADCORE_QUEST_KEYS = ['questId', 'name', 'level', 'requirements', 'issuer', 'receiver', 'steps', 'rewards']
LOADCORE_REQ_KEYS = ['categoryName', 'previous', 'previousJoin']
LOADCORE_STEP_KEYS = ['seq', 'type', 'targetEnpc', 'kills', 'interactions', 'todos', 'scenes', 'targetEobj']   # last four: front (QuestPlans)
LOADCORE_REWARD_KEYS = ['gil', 'expFactor', 'items', 'optionalItems']
FRONT_KEYS = ['capabilities', 'sceneMapFile', 'nativeId']


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


class Sheets:
    """Row-filtered reads through tools/story/_msq_schema.py (the reader tools/story/build_msq.py uses)."""

    def __init__(self, repo, exd=None, quest_schema=None):
        sys.path.insert(0, str(Path(repo) / 'tools' / 'story'))
        import _msq_schema as S   # noqa: E402
        self.S, self.repo, self.exd = S, Path(repo), Path(exd or INSTALL_EXD)
        self.quest_schema = Path(repo) / (quest_schema or QUEST_SCHEMA)   # an absolute path stays absolute

    def quest(self, ids):
        return self.S.read(self.exd, 'Quest', self.quest_schema, rows=set(ids))

    def level(self, ids):
        return self.S.read(self.exd, 'Level', self.repo / LEVEL_SCHEMA, rows=set(ids))

    def enpc(self, ids):
        return self.S.read(self.exd, 'ENpcResident', self.repo / ENPC_SCHEMA, rows=set(ids), want={'Singular', 'Title'})

    def item(self, ids):
        return self.S.read(self.exd, 'Item', None, rows=set(ids), want={'Column9'})   # Column9 = name (build_msq.py CHECKS)

    def class_job_category(self, ids):
        return self.S.read(self.exd, 'ClassJobCategory', None, rows=set(ids), want={'Column0'})

    def text(self, native):
        serial = int(native.rsplit('_', 1)[1])
        name = 'quest/%03d/%s' % (serial // 100, native)
        return {r.get('Column0', ''): r.get('Column1', '') for r in self.S.read(self.exd, name).values()}


def served_capabilities(repo):
    src = (Path(repo) / 'src' / 'Reimagined.Runs' / 'ClientQuests.cs').read_text(encoding='utf-8')
    m = re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}', src)
    if not m:
        raise SystemExit('FrontServedCapabilities not found in ClientQuests.cs')
    return set(re.findall(r'"([^"]+)"', m.group(1)))


def npcs_of(q):
    out = [('issuer', q['issuer']), ('receiver', q['receiver'])]
    for st in q['steps']:
        out += [('seq %d target' % st['seq'], n) for n in st['targetEnpc']]
    return out


def check_merged(base, playable, qid, definition, scenes, error):
    positions = [i for i, row in enumerate(playable['quests']) if row['questId'] == qid]
    if len(positions) != 1:
        error('%d: registered %d times in playable.json' % (qid, len(positions)))
    else:
        expected = dict(definition, order=positions[0])
        expected.pop('gates', None)
        expected.pop('e27b', None)
        if qid == 66284:
            expected['capabilities'] = ['quest-var-sync']
        if playable['quests'][positions[0]] != expected:
            error('%d: merged definition differs from the registered source' % qid)
    shared = base / 'scenes' / ('%d.json' % qid)
    if not shared.is_file() or jload(shared) != scenes:
        error('%d: missing or stale shared scene' % qid)
    index = [r for r in jload(base / 'scenes/index.json')['quests'] if r['questId'] == qid]
    weak = {s['sequence'] for s in scenes['interactions'] if s.get('confidence') == 'speaker-pair'}
    if (len(index) != 1 or index[0].get('interactions') != len(scenes['interactions'])
            or index[0].get('name') != definition.get('name')
            or not weak.issubset(index[0].get('weakSteps', []))
            or (weak and index[0].get('mappedButUnconfirmed') is not True)):
        error('%d: missing or stale scene index' % qid)
    if any(row['questId'] == qid for row in jload(base / 'playable-blocked-e25d.json')['blocked']):
        error('%d: registered quest still blocked' % qid)


def check(defs_dir, repo, sheets=None, merged=False):
    errors, notes = [], []
    E = errors.append
    defs_dir, repo = Path(defs_dir), Path(repo)
    reg = jload(defs_dir / 'register.json')
    sheets = sheets or Sheets(repo)
    served = served_capabilities(repo)
    playable = jload(repo / 'data' / 'original-client' / 'quests' / 'playable.json')
    listed = {q['questId'] for q in playable['quests']}
    reg_ids = [r['questId'] for r in reg['register']]
    open_ids = [o['questId'] for o in reg['open']]
    if set(reg_ids) & set(open_ids):
        E('register and open overlap: %s' % sorted(set(reg_ids) & set(open_ids)))
    if not merged and set(reg_ids) & listed:
        E('already in playable.json: %s' % sorted(set(reg_ids) & listed))
    qrows = sheets.quest(reg_ids + open_ids)
    # ---- open: closed content stays closed, names verbatim
    for o in reg['open']:
        if (defs_dir / ('%d.json' % o['questId'])).exists() or (defs_dir / 'scenes' / ('%d.json' % o['questId'])).exists():
            E('OPEN quest %d has a definition file' % o['questId'])
        row = qrows.get(o['questId'])
        if row is None or row['Name'] != o['name']:
            E('OPEN quest %d name %r != sheet %r' % (o['questId'], o['name'], row and row['Name']))
        if not o.get('blocker'):
            E('OPEN quest %d has no blocker' % o['questId'])
    # ---- registered quests
    seen = set()
    for r in reg['register']:
        qid = r['questId']
        p = defs_dir / r['definition']
        if not p.exists():
            E('%d: definition file %s missing' % (qid, r['definition']))
            continue
        q = jload(p)
        smap = jload(defs_dir / r['sceneMap'])
        if merged:
            check_merged(repo / 'data/original-client/quests', playable, qid, q, smap, E)
        story = jload(repo / 'data' / 'story' / 'scenes' / ('%d.json' % qid))
        row = qrows.get(qid)
        if row is None:
            E('%d: no Quest sheet row' % qid)
            continue
        # keys (a quest with a missing key is not checked further: the catalog would refuse the whole list)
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
        if q.get('questId') != qid or r.get('name') != q.get('name'):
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
            E('%d: reward items %r != sheet %r' % (qid, [(i['itemId'], i['count']) for i in rw['items']], want_items))
        if [(i['itemId'], i['count']) for i in rw['optionalItems']] != want_opt:
            E('%d: optional items %r != sheet %r' % (qid, [(i['itemId'], i['count']) for i in rw['optionalItems']], want_opt))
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
            l = lv.get(n.get('levelRow'))
            if l is None:
                E('%d %s: NPC %d has no Level row %r' % (qid, where, n['enpcBaseId'], n.get('levelRow')))
                continue
            if l['Object'] != n['enpcBaseId'] or l['Territory'] != n.get('territoryId'):
                E('%d %s: Level %d Object/Territory %r/%r != %r/%r' % (qid, where, n['levelRow'], l['Object'], l['Territory'], n['enpcBaseId'], n.get('territoryId')))
            if math.dist([l['X'], l['Y'], l['Z']], n.get('position') or [1e9, 1e9, 1e9]) > 0.01:
                E('%d %s: position %r != Level %r' % (qid, where, n.get('position'), [l['X'], l['Y'], l['Z']]))
        for st in q['steps']:
            for it in st.get('interactions', []):
                e = enpc.get(it['actorId'])
                if e is None or e['Singular'] != it['actorName']:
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
                E('%d seq %d: journalText not a SEQ_ row of %s' % (qid, st['seq'], row['Id']))
        # scenes
        story_scenes = {s['scene'] for s in story['scenes']}
        def sc_ok(where, n):
            if n not in story_scenes:
                E('%d %s: scene %r not in data/story/scenes/%d.json' % (qid, where, n, qid))
        for st in q['steps']:
            for it in st.get('interactions', []):
                sc_ok('seq %d actor %d head' % (st['seq'], it['actorId']), it['headScene'])
                for pp in it['playPlan']:
                    sc_ok('seq %d actor %d playPlan' % (st['seq'], it['actorId']), pp['scene'])
                if it.get('repeatScene') is not None:
                    sc_ok('seq %d actor %d repeat' % (st['seq'], it['actorId']), it['repeatScene'])
                m = next((x for x in smap['interactions'] if x['sequence'] == st['seq'] and x['actor']['id'] == it['actorId']), None)
                if m is None or m['headScene'] != it['headScene'] or [p_['scene'] for p_ in m['playPlan']] != [p_['scene'] for p_ in it['playPlan']] \
                        or bool(m['completesStep']) != bool(it['completesStep']):
                    E('%d seq %d actor %d: step interaction and scene map disagree' % (qid, st['seq'], it['actorId']))
        if smap.get('questId') != qid:
            E('%d: scene map questId mismatch' % qid)
        for m in smap['interactions']:
            for s in m['scenes']:
                sc_ok('scene map seq %d actor %d' % (m['sequence'], m['actor']['id']), s['scene'])
            for pp in m['playPlan']:
                sc_ok('scene map playPlan', pp['scene'])
        # speakers: decoded speaker keys of each scene, one key per actor, no key on two actors
        spk = {s['scene']: {st_.get('speakerKey') for st_ in s['steps'] if st_.get('speakerKey')} for s in story['scenes']}
        by_actor = {}
        for m in smap['interactions']:
            scs = [s['scene'] for s in m['scenes']] + ([m['repeatScene']] if m.get('repeatScene') is not None else [])
            for n in scs:
                keys = spk.get(n, set())
                if len(keys) == 1:
                    by_actor.setdefault(m['actor']['id'], set()).update(keys)
        for a, keys in by_actor.items():
            if len(keys) > 1:
                E('%d: actor %d speaks as several keys %s' % (qid, a, sorted(keys)))
        owners = {}
        for a, keys in by_actor.items():
            for k in keys:
                owners.setdefault(k, set()).add(a)
        for k, a in owners.items():
            if len(a) > 1:
                E('%d: speaker key %s on several actors %s' % (qid, k, sorted(a)))
        # served
        bad = sorted(set(q.get('capabilities') or []) - served)
        if bad:
            E('%d: capabilities not served %s' % (qid, bad))
        for st in q['steps']:
            if st['type'] not in SERVED_STEP_TYPES:
                E('%d seq %d: step type %s not in %s' % (qid, st['seq'], st['type'], sorted(SERVED_STEP_TYPES)))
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
        for pq in prev:
            if pq not in listed and pq not in seen:
                E('%d: previous %d neither in playable.json nor registered before it' % (qid, pq))
        seen.add(qid)
        notes.append('%d %s: %d steps, %d NPC placements checked' % (qid, q['name'], len(q['steps']), len(people)))
    return errors, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--defs', required=True)
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--merged', action='store_true')
    ap.add_argument('--exd', default=None, help='TC EXD export folder (default: E27B_EXD or the install export)')
    ap.add_argument('--quest-schema', default=None, help='pinned Quest.yml (default: E27B_QUEST_SCHEMA or the state/ copy)')
    a = ap.parse_args()
    errors, notes = check(a.defs, a.repo_root, sheets=Sheets(a.repo_root, a.exd, a.quest_schema), merged=a.merged)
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
