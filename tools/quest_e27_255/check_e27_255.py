"""E27 lane msq2x-255: validate data/original-client/quests/e27-msq2x-255/ against the local TC sheets (read-only; engineering check, never
client behaviour). Derived from the msq-b lane checker (work/e27/lanes/msq-b, tools/quest_e27b/check_e27b.py in that lane's patch), with these
changes: multi-scene play plans, a speaker rule that also covers multi-speaker scenes, needsTestGrant chains, the block inventory (station
order, nativeId block, installed / open / registered partition), POPRANGE relocation rows and the scene-map proposal of an installed quest.

Checks per registered quest (register.json "register"):
  keys      every key QuestCatalog.LoadCore (src/Reimagined.Runs/ClientQuests.cs) reads with GetProperty is present
  sheet     Quest row: Name verbatim, Id (nativeId), ClassJobLevel[0], PreviousQuest[] / PreviousQuestJoin, IssuerStart/IssuerLocation, TargetEnd
  npc       every issuer / receiver / step target / interaction actor: ENpcResident Singular verbatim; Level row exists, Level.Object = the NPC,
            Level.Territory = territoryId, position within 0.01
  listener  every step target NPC is a QuestListenerParams listener of that sequence (ActorSpawnSeq)
  text      every ToDo text = TEXT_<NATIVE>_TODO_<index> of the quest text sheet; journalText is a SEQ_ row of that sheet
  scenes    every scene id (step interactions, scene map) exists in data/story/scenes/<id>.json; the step interactions and the scene map agree
  speakers  the head scene of every talk interaction has a talk speaker; a speaker key with a known name (data/story/scenes speakers[].name)
            never heads an interaction of an NPC with another name; a single-key talk scene key is owned by NPCs of one name only
  coverage  every scene of the decoded script is used by exactly one interaction (no unused scene, none used twice)
  served    capabilities within FrontServedCapabilities (parsed from ClientQuests.cs); no kills, EObj, quest battle, trade, duty, order-dp
  chain     previous quests are in playable.json, earlier in the register list, or in needsTestGrant (then prerequisitesInList false)
  rewards   gil, expFactor, Reward[] / ItemCountReward[] and OptionalItemReward[] / OptionalItemCountReward[] of the Quest row; item names
            verbatim from Item Column9; categoryName = ClassJobCategory Column0 of ClassJobCategory0
  reloc     every e27_255 relocation row: the define exists in the decoded script with that Level row; Level Territory / position match
  open      no OPEN or installed quest has a definition file (closed content stays closed); names verbatim from the Quest sheet
  block     installed + open + register = the 16 stations 206-221 of msq-arr.json convergenceSuffix, station numbers right, installed ones
            listed in playable.json and the others not, nativeIds in the 6xx block
  order     head scenes ascend along sequence order and the decoded IsAcceptEvent actor order (offer first)
  merged    (--merged) playable.json entry and scenes/<id>.json equal the lane files; no follower keeps the quest in needsTestGrant
  proposal  each proposal scene map: quest listed, questId matches, every decoded scene used, playPlan scenes exist
Usage: python -I -B -X utf8 check_e27_255.py --defs <e27-msq2x-255 dir> --repo-root <repo> [--merged] [--json]
  --merged: the quests are already merged into playable.json (skips only the "not yet listed" rule)
Exit 0 = no error.
"""
import argparse
import json
import math
import os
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
LOADCORE_STEP_KEYS = ['seq', 'type', 'targetEnpc', 'kills', 'interactions', 'todos', 'scenes', 'targetEobj']   # last four: front (QuestPlans)
LOADCORE_REWARD_KEYS = ['gil', 'expFactor', 'items', 'optionalItems']
FRONT_KEYS = ['capabilities', 'sceneMapFile', 'nativeId']


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


class Sheets:
    """Row-filtered reads through tools/story/_msq_schema.py (the reader tools/story/build_msq.py uses)."""

    def __init__(self, repo, exd=INSTALL_EXD):
        sys.path.insert(0, str(Path(repo) / 'tools' / 'story'))
        import _msq_schema as S   # noqa: E402
        self.S, self.repo, self.exd = S, Path(repo), Path(exd)

    def quest(self, ids):
        return self.S.read(self.exd, 'Quest', self.repo / QUEST_SCHEMA, rows=set(ids))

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


BLOCK = (206, 221)          # stations of the msq-arr.json convergenceSuffix (work/e26/plan/msq-c.md numbering)
NON_PERSON_KEYS = re.compile(r'^(SYSTEM|Q\d*|A\d*|.*_Q\d+|.*_A\d+)$')


def talk_speakers(story, n):
    s = next((s for s in story['scenes'] if s['scene'] == n), None)
    if s is None:
        return set()
    return {st['speakerKey'] for st in s['steps'] if st['kind'] == 'talk' and st.get('speakerKey') and not NON_PERSON_KEYS.match(st['speakerKey'])}


def speaker_rule(smap, story, enpc):
    """Head talk scene has a speaker; a named key never heads another-named NPC; single-key scene keys belong to NPCs of one name."""
    out = []
    named = {k: v.get('name') for k, v in story.get('speakers', {}).items() if v.get('name')}
    owners = {}
    for m in smap['interactions']:
        aid = m['actor']['id']
        aname = (enpc.get(aid) or {}).get('Singular', m['actor'].get('name'))
        talk_scenes = [s['scene'] for s in m['scenes'] if not s['isCutscene'] and s['role'] in ('talk', 'accepted', 'reward')]
        if m['trigger'] != 'talk-issuer' and not talk_scenes:
            out.append('seq %d actor %d: no talk scene in the plan' % (m['sequence'], aid))
            continue
        if m['scenes'] and m['scenes'][0]['isCutscene'] and m['trigger'] == 'talk':
            out.append('seq %d actor %d: plan starts with a speaker-less cutscene scene %d' % (m['sequence'], aid, m['scenes'][0]['scene']))
        if not talk_scenes:
            continue
        head_keys = talk_speakers(story, talk_scenes[0])
        if not head_keys:
            out.append('seq %d actor %d: head talk scene %d has no speaker' % (m['sequence'], aid, talk_scenes[0]))
        for k in head_keys:
            if k in named and named[k] != aname and len(head_keys) == 1:
                out.append('seq %d actor %d %s: head scene %d is spoken by %s (%s)' % (m['sequence'], aid, aname, talk_scenes[0], k, named[k]))
        for n in talk_scenes:
            keys = talk_speakers(story, n)
            if len(keys) == 1:
                owners.setdefault(next(iter(keys)), set()).add(aname)
    for k, names in owners.items():
        if len(names) > 1:
            out.append('speaker key %s on NPCs of different names %s' % (k, sorted(names)))
    return out


def coverage(smap, story):
    out = []
    used = [s['scene'] for m in smap['interactions'] for s in m['scenes']]
    every = [s['scene'] for s in story['scenes']]
    for n in every:
        if used.count(n) == 0:
            out.append('scene %d is used by no interaction' % n)
        elif used.count(n) > 1:
            out.append('scene %d is used by %d interactions' % (n, used.count(n)))
    for m in smap['interactions']:
        names = [s['scene'] for s in m['scenes']]
        if [p['scene'] for p in m['playPlan']] != names:
            out.append('seq %d actor %d: playPlan %s != scenes %s' % (m['sequence'], m['actor']['id'], [p['scene'] for p in m['playPlan']], names))
        for i, p in enumerate(m['playPlan']):
            if (i == 0) != (p['playAfter'] is None) or (i > 0 and p['playAfter'] != m['playPlan'][i - 1]['scene']):
                out.append('seq %d actor %d: playPlan chain broken at scene %d' % (m['sequence'], m['actor']['id'], p['scene']))
    return out


_POS = re.compile(r'(?<!not \()(?:p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_(\w+)|p3 == ACTOR(\d+))')


def accept_event_order(story):
    """(sequence, ACTOR index) in the order of the decoded IsAcceptEvent chain: the positive terms of each 'return true' condition."""
    out = []
    for st in (story.get('hooks', {}).get('IsAcceptEvent') or {}).get('steps', []):
        if st.get('args') != [True] or not st.get('condition'):
            continue
        seq = actor = None
        for sq, ac in _POS.findall(st['condition']):
            if sq:
                seq = sq
            if ac:
                actor = int(ac)
        if seq is not None and actor is not None:
            out.append((255 if seq == 'FINISH' else int(seq), actor))
    return out


def event_order_rule(smap, story):
    """Head scenes ascend along (sequence order, IsAcceptEvent actor order); the offer interaction comes first."""
    out = []
    actor_ids = {int(k[5:]): v.get('value') for k, v in story['defines'].items() if re.match(r'^ACTOR\d+$', k) and isinstance(v, dict)}
    order = accept_event_order(story)
    heads = []
    for m in smap['interactions']:
        if m['trigger'] == 'talk-issuer':
            heads.append(((-1, -1), m['headScene'], m['sequence'], m['actor']['id']))
    for i, (seq, a) in enumerate(order):
        m = next((x for x in smap['interactions'] if x['sequence'] == seq and x['actor']['id'] == actor_ids.get(a)
                  and x['trigger'] != 'talk-issuer'), None)
        if m is None:
            out.append('IsAcceptEvent seq %d ACTOR%d has no interaction' % (seq, a))
            continue
        heads.append(((seq, i), m['headScene'], seq, m['actor']['id']))
    heads.sort()
    for x, y in zip(heads, heads[1:]):
        if y[1] <= x[1]:
            out.append('event order: seq %d actor %d head %d is not after seq %d actor %d head %d' % (y[2], y[3], y[1], x[2], x[3], x[1]))
    return out


def merged_rule(defs_dir, repo, reg):
    """After the merge: the shared scene map and the playable entry are the lane files; 65964 flags flipped."""
    out = []
    qroot = Path(repo) / 'data' / 'original-client' / 'quests'
    pl = {q['questId']: q for q in jload(qroot / 'playable.json')['quests']}
    for r in reg['register']:
        qid = r['questId']
        lane = jload(Path(defs_dir) / r['definition'])
        got = pl.get(qid)
        if got is None:
            out.append('merged: %d not in playable.json' % qid)
            continue
        if {k: v for k, v in got.items() if k != 'order'} != {k: v for k, v in lane.items() if k != 'order'}:
            out.append('merged: playable.json %d differs from the lane definition' % qid)
        if jload(qroot / 'scenes' / ('%d.json' % qid)) != jload(Path(defs_dir) / r['sceneMap']):
            out.append('merged: scenes/%d.json is not the lane scene map (half merge: the order-dp map would play)' % qid)
        for f in pl.values():
            if qid in (f.get('requirements') or {}).get('previous', []) and qid in (f.get('needsTestGrant') or []):
                out.append('merged: %d still lists %d in needsTestGrant' % (f['questId'], qid))
    return out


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
    reg_ids = [r['questId'] for r in reg['register']]
    open_ids = [o['questId'] for o in reg['open']]
    inst_ids = [o['questId'] for o in reg.get('installed', [])]
    if set(reg_ids) & set(open_ids) or set(inst_ids) & (set(reg_ids) | set(open_ids)):
        E('register / open / installed overlap')
    if not merged and set(reg_ids) & listed:
        E('already in playable.json: %s' % sorted(set(reg_ids) & listed))
    qrows = sheets.quest(reg_ids + open_ids + inst_ids)
    # ---- block: the 2.55 stations of the shared numbering (work/e26/plan/msq-c.md section 0)
    arr = jload(repo / 'data' / 'original-client' / 'quests' / 'msq-arr.json')
    suffix = arr['convergenceSuffix']
    block = suffix[BLOCK[0] - 1:BLOCK[1]]
    entries = reg['register'] + reg['open'] + reg.get('installed', [])
    if sorted(e['questId'] for e in entries) != sorted(block):
        E('block partition != stations %d-%d of convergenceSuffix' % BLOCK)
    for e in entries:
        if e['questId'] in suffix and e.get('station') != suffix.index(e['questId']) + 1:
            E('%d: station %r != %d' % (e['questId'], e.get('station'), suffix.index(e['questId']) + 1))
        row = qrows.get(e['questId'])
        if row is None or row['Name'] != e['name']:
            E('%d: name %r != Quest sheet %r' % (e['questId'], e['name'], row and row['Name']))
        elif not re.match(r'^(GaiUse6\d\d|XxcUse6\d\d)_\d+$', row['Id']):
            E('%d: nativeId %s outside the 6xx block' % (e['questId'], row['Id']))
    for i in inst_ids:
        if i not in listed:
            E('installed %d is not in playable.json' % i)
        if (defs_dir / ('%d.json' % i)).exists() or (defs_dir / 'scenes' / ('%d.json' % i)).exists():
            E('installed quest %d has a definition file' % i)
    for i in open_ids:
        if i in listed:
            E('OPEN %d is in playable.json' % i)
    # ---- proposals (installed quests only, never registered)
    for pr in reg.get('proposals', []):
        if pr['questId'] not in listed or pr.get('registered'):
            E('proposal %d: quest not listed or marked registered' % pr['questId'])
        pm = jload(defs_dir / pr['file'])
        pstory = jload(repo / 'data' / 'story' / 'scenes' / ('%d.json' % pr['questId']))
        if pm.get('questId') != pr['questId']:
            E('proposal %d: questId mismatch' % pr['questId'])
        for msg in coverage(pm, pstory):
            E('proposal %d: %s' % (pr['questId'], msg))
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
        for msg in speaker_rule(smap, story, enpc):
            E('%d: %s' % (qid, msg))
        for msg in coverage(smap, story):
            E('%d: %s' % (qid, msg))
        for msg in event_order_rule(smap, story):
            E('%d: %s' % (qid, msg))
        # relocations (POPRANGE defines -> Level rows)
        for rl in (q.get('e27_255') or {}).get('relocations', []):
            d = story['defines'].get(rl['define'], {})
            if d.get('value') != rl['levelRow']:
                E('%d: %s = %r in the script, not %r' % (qid, rl['define'], d.get('value'), rl['levelRow']))
            l = sheets.level({rl['levelRow']}).get(rl['levelRow'])
            if l is None or l['Territory'] != rl['territoryId'] or math.dist([l['X'], l['Y'], l['Z']], rl['position']) > 0.01:
                E('%d: relocation %s Level row mismatch' % (qid, rl['define']))
            if rl['afterScene'] not in story_scenes:
                E('%d: relocation %s afterScene %r not a scene' % (qid, rl['define'], rl['afterScene']))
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
        grant = q.get('needsTestGrant') or []
        for pq in prev:
            if pq not in listed and pq not in seen and pq not in grant:
                E('%d: previous %d neither in playable.json, registered before it, nor in needsTestGrant' % (qid, pq))
        if bool(q.get('prerequisitesInList')) == bool(grant) or sorted(grant) != sorted(r.get('needsTestGrant', [])):
            E('%d: needsTestGrant / prerequisitesInList inconsistent' % qid)
        seen.add(qid)
        notes.append('%d %s: %d steps, %d NPC placements checked' % (qid, q['name'], len(q['steps']), len(people)))
    if merged:
        errors += merged_rule(defs_dir, repo, reg)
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
