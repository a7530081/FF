"""E27 lane msq2x-21-23: validate data/original-client/quests/e27-msq2x-21-23/ (main story 2.1-2.3 = msq-arr convergence stations 142-179).

Read-only. Inputs: msq-arr.json / definitions-e25d.json / playable.json / quests/scenes/<id>.json / npcs/<territory>.json (TC-derived tables),
data/story/scenes/<id>.json (static decode of the TC luab + text sheet), and the two capability lists in the code (ClientQuests.cs
FrontServedCapabilities, event_flow.py SUPPORTED_CAPABILITIES). Nothing is rescanned or extracted.
Run: python -I -B -X utf8 tools/original-client/quests/e27_msq2x_21_23/check.py [repo root [lane folder]] [--merged]   (exit 0 = no problem)
A passing check is engineering evidence only; it says nothing about client behaviour."""
import json
import os
import re
import sys

LANE = 'e27-msq2x-21-23'
FIRST, LAST = 142, 179
SPLIT = {'2.1': (142, 151), '2.2': (152, 165), '2.3': (166, 179)}           # INFERRED (register.json patchSplit)
STEP_TYPES = {'accept', 'talk', 'report'}
EQUIP_CALLS = ('IsItemsEquipped', 'GetNumOfItems')
KINDS = {'unserved-capability', 'quest-battle', 'instance', 'emote-todo', 'deliver-multi', 'wrong-speaker', 'no-definition'}


def _load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def served_capabilities(root):
    cs = open(os.path.join(root, 'src', 'Reimagined.Runs', 'ClientQuests.cs'), encoding='utf-8').read()
    m = re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}', cs)
    py = open(os.path.join(root, 'work', 'original-client-run', 'event_flow.py'), encoding='utf-8').read()
    n = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', py, re.M)
    if not m or not n:
        raise ValueError('capability list not found in ClientQuests.cs / event_flow.py')
    a, b = set(re.findall(r'"([^"]+)"', m.group(1))), set(re.findall(r"'([^']+)'", n.group(1)))
    if a != b:
        raise ValueError('capability lists differ: host %s front %s' % (sorted(a), sorted(b)))
    return a


def patch_of(station):
    return next((k for k, (a, b) in SPLIT.items() if a <= station <= b), None)


class Sources:
    def __init__(self, root, folder):
        self.root, self.folder = root, folder
        self.q = os.path.join(root, 'data', 'original-client', 'quests')
        self.msq = _load(os.path.join(self.q, 'msq-arr.json'))
        self.msq_q = {x['questId']: x for x in self.msq['quests']}
        self.defs = {x['questId']: x for x in _load(os.path.join(self.q, 'definitions-e25d.json'))['quests']}
        self.playable_q = {x['questId']: x for x in _load(os.path.join(self.q, 'playable.json'))['quests']}
        self.served = served_capabilities(root)
        self.suffix = self.msq['convergenceSuffix']
        self._npcs, self._scripts = {}, {}

    def script(self, qid):
        if qid not in self._scripts:
            p = os.path.join(self.root, 'data', 'story', 'scenes', '%d.json' % qid)
            self._scripts[qid] = _load(p) if os.path.isfile(p) else None
        return self._scripts[qid]

    def scene_map(self, qid, replace=None):
        p = os.path.join(self.folder, replace) if replace else os.path.join(self.q, 'scenes', '%d.json' % qid)
        return _load(p) if os.path.isfile(p) else None

    def npcs(self, territory):
        if territory not in self._npcs:
            p = os.path.join(self.root, 'data', 'original-client', 'npcs', '%d.json' % territory)
            self._npcs[territory] = _load(p) if os.path.isfile(p) else None
        return self._npcs[territory]


def _scene(script, n):
    return next((s for s in script['scenes'] if s['scene'] == n), None)


def _keys(s):
    out = []
    for x in (s or {}).get('steps', []):
        if x['kind'] == 'talk' and x.get('speakerKey') and x['speakerKey'] not in out:
            out.append(x['speakerKey'])
    return out


def _rows(s):
    """Text-sheet row numbers of the scene's talk lines (TEXT_<quest>_<KEY>_000_<row>)."""
    return [int(x['textKey'].rsplit('_', 1)[1]) for x in (s or {}).get('steps', []) if x['kind'] == 'talk' and x.get('textKey')]


def speaker_problems(script, q):
    """(1) every key of a completing head scene has a name join and none is the actor; (2) a single-speaker head-scene key shared by two actors."""
    out = []
    names = {k: v.get('name') for k, v in script.get('speakers', {}).items()}
    owners = {}
    for st in q['steps']:
        for it in st['interactions']:
            ks = _keys(_scene(script, it['headScene']))
            if len(ks) == 1 and it.get('actorName'):
                owners.setdefault(ks[0], set()).add(it['actorName'])
    for st in q['steps']:
        for it in st['interactions']:
            if not it['completesStep']:
                continue
            ks = _keys(_scene(script, it['headScene']))
            if ks and all(names.get(k) for k in ks) and it['actorName'] not in {names[k] for k in ks}:
                out.append('seq %d: %s head scene %d speaks %s (named %s)' % (st['seq'], it['actorName'], it['headScene'], ks, [names[k] for k in ks]))
            elif len(ks) == 1 and len(owners.get(ks[0], ())) > 1:
                out.append('seq %d: %s head scene %d speaker key %s also heads scenes of %s' % (
                    st['seq'], it['actorName'], it['headScene'], ks[0], sorted(owners[ks[0]] - {it['actorName']})))
    return out


def todo_qty(st):
    return max([t.get('qty') or 0 for t in st['todos']] + [0])


def check_npc(src, qid, who, npc, out):
    script = src.script(qid)
    base, name, terr, row = npc.get('enpcBaseId'), npc.get('name'), npc.get('territoryId'), npc.get('levelRow')
    actors = {d['value']: d.get('name') for k, d in script['defines'].items() if k.startswith('ACTOR') and 'value' in d}
    if actors.get(base) != name:
        out.append('%d %s: ENpc %s name %r is not the script define name %r' % (qid, who, base, name, actors.get(base)))
    table = src.npcs(terr) if isinstance(terr, int) else None
    if table is None:
        out.append('%d %s: ENpc %s territory %r has no npcs table' % (qid, who, base, terr))
        return
    rows = [e for e in table['npcs'] if e['enpcBaseId'] == base and (e.get('levelRow') or {}).get('row') == row]
    if not rows:
        out.append('%d %s: ENpc %s %s has no placement with Level row %r in npcs/%s.json' % (qid, who, base, name, row, terr))
        return
    e = rows[0]
    if e['name'] != name:
        out.append('%d %s: ENpc %s placement name %r != %r' % (qid, who, base, e['name'], name))
    sp = e.get('spawn') or {}
    if sp.get('policy') == 'quest-gated' and qid not in (sp.get('questIds') or []):
        out.append('%d %s: ENpc %s is on a quest layer not gated for this quest (%s)' % (qid, who, base, sp.get('questIds')))
    if sp.get('policy') == 'skip':
        out.append('%d %s: ENpc %s placement is skipped by the spawn policy (%s)' % (qid, who, base, sp.get('reason')))


def check_quest(src, q, reg, out, merged=False, notes=None):
    qid = q['questId']
    script = src.script(qid)
    mq = src.msq_q.get(qid)
    if script is None or mq is None:
        out.append('%d: no decoded script / msq-arr row' % qid)
        return
    for label, name in (('definition', q['name']), ('register', reg.get('name'))):
        if name != script['name'] or name != mq['name']:
            out.append('%d: %s name %r != script %r / msq-arr %r' % (qid, label, name, script['name'], mq['name']))
    # after the merge the playable.json entry must be the lane file unchanged, apart from the list key `order` the integrator sets
    if qid in src.playable_q and {k: v for k, v in src.playable_q[qid].items() if k != 'order'} != {k: v for k, v in q.items() if k != 'order'}:
        out.append('%d: in playable.json with a different definition' % qid)
    if merged and qid not in src.playable_q:
        out.append('%d: --merged but not in playable.json' % qid)
    # station / patch
    st_no = reg.get('station')
    if not isinstance(st_no, int) or not (FIRST <= st_no <= LAST) or src.suffix[st_no - 1] != qid:
        out.append('%d: station %r is not its convergenceSuffix position' % (qid, st_no))
    elif reg.get('patch') != patch_of(st_no):
        out.append('%d: patch %r != split %r' % (qid, reg.get('patch'), patch_of(st_no)))
    # capabilities and content
    caps = set(q.get('capabilities') or [])
    if caps - src.served:
        out.append('%d: capabilities not served: %s' % (qid, sorted(caps - src.served)))
    if q.get('questBattles') or mq.get('questBattles') or q.get('instances') or mq.get('instances'):
        out.append('%d: quest battle / instance listed' % qid)
    calls = set(re.findall(r'p\d:(\w+)\(', json.dumps(script.get('hooks', {}), ensure_ascii=False)))
    if calls & set(EQUIP_CALLS):
        out.append('%d: hooks check worn/carried items %s' % (qid, sorted(calls & set(EQUIP_CALLS))))
    check_npc(src, qid, 'issuer', q['issuer'], out)
    check_npc(src, qid, 'receiver', q['receiver'], out)
    seqs = [s['seq'] for s in q['steps']]
    if seqs != sorted(seqs) or seqs[0] != 0 or seqs[-1] != 255:
        out.append('%d: step sequence order %s' % (qid, seqs))
    scene_ids = {s['scene'] for s in script['scenes']}
    smap = src.scene_map(qid, reg.get('sceneMapReplace'))
    if smap is None:
        out.append('%d: no scene map (%s)' % (qid, reg.get('sceneMapReplace') or 'scenes/%d.json' % qid))
    defines = {d['value']: k for k, d in script['defines'].items() if k.startswith('ACTOR') and 'value' in d}
    used_heads = {}
    for st in q['steps']:
        for it in st['interactions']:
            for k in _keys(_scene(script, it['headScene'])):
                used_heads.setdefault(k, set()).add(it['actorId'])
    for p in speaker_problems(script, q):
        out.append('%d %s' % (qid, p))
    for st in q['steps']:
        seq = st['seq']
        allowed = STEP_TYPES | ({'deliver-item'} if 'hand-over' in caps else set())
        if st['type'] not in allowed:
            out.append('%d seq %d: step type %s not served' % (qid, seq, st['type']))
        if st.get('kills'):
            out.append('%d seq %d: kill targets' % (qid, seq))
        for t in st['todos']:
            if '情感動作' in t['text']:
                out.append('%d seq %d: emote ToDo %r (emote is not served)' % (qid, seq, t['text']))
        if st['type'] == 'deliver-item' and todo_qty(st) > 1:
            out.append('%d seq %d: deliver-item ToDo qty %d: the HEAD hand-over rule advances on the first trade' % (qid, seq, todo_qty(st)))
        if st.get('targetEobj'):
            out.append('%d seq %d: EObj targets on a served step' % (qid, seq))
        for n in st['targetEnpc']:
            check_npc(src, qid, 'seq %d target' % seq, n, out)
        targets = {n['enpcBaseId'] for n in st['targetEnpc']}
        done = [i for i in st['interactions'] if i['completesStep'] and i['actorId'] in targets]
        if not done:
            out.append('%d seq %d: no completing interaction for a target ENpc' % (qid, seq))
        if st['type'] == 'talk' and todo_qty(st) > 1 and len(done) < todo_qty(st):
            out.append('%d seq %d: ToDo qty %d but %d completing targets' % (qid, seq, todo_qty(st), len(done)))
        for it in st['interactions']:
            for p in it['playPlan']:
                if p['scene'] not in scene_ids:
                    out.append('%d seq %d: actor %d plays scene %d, not in the decoded script' % (qid, seq, it['actorId'], p['scene']))
            head = _scene(script, it['headScene'])
            if head is None:
                out.append('%d seq %d: head scene %d not in the decoded script' % (qid, seq, it['headScene']))
                continue
            if smap is not None:
                m = [x for x in smap['interactions'] if x['sequence'] == seq and x['actor']['id'] == it['actorId']]
                if not m or m[0]['headScene'] != it['headScene'] or [p['scene'] for p in m[0]['playPlan']] != [p['scene'] for p in it['playPlan']]:
                    out.append('%d seq %d: scene map disagrees for actor %d' % (qid, seq, it['actorId']))
            if notes is not None and any(x['kind'] == 'menu' for x in head['steps']):
                notes.append('%d seq %d: scene %d (%s) has a Menu' % (qid, seq, it['headScene'], it['actorName']))
            if not it['completesStep']:
                continue
            kinds = {x['kind'] for x in head['steps']}
            if seq == 0 and 'quest_offer' not in kinds:
                out.append('%d seq 0: head scene %d has no QuestOffer' % (qid, it['headScene']))
            if seq == 255 and it['actorId'] == q['receiver']['enpcBaseId'] and 'quest_reward' not in {x['kind'] for p in it['playPlan'] for x in _scene(script, p['scene'])['steps']}:
                out.append('%d seq 255: receiver plan has no QuestReward' % qid)
            if seq not in (0, 255) and 'talk' not in kinds:
                out.append('%d seq %d: completing scene %d has no Talk' % (qid, seq, it['headScene']))
            if it.get('confidence') in ('order-dp', 'speaker-pair'):
                own = _keys(head)
                if not own or any(used_heads.get(k, set()) - {it['actorId']} for k in own if len(own) == 1):
                    out.append('%d seq %d: %s scene %d has no speaker key of its own (%s)' % (qid, seq, it['confidence'], it['headScene'], own))
                if not it.get('e27Basis'):
                    out.append('%d seq %d: %s interaction without e27Basis' % (qid, seq, it['confidence']))
            if it.get('confidence') == 'speaker-pair':
                rep = it.get('repeatScene')
                if rep is not None:
                    rs = _scene(script, rep)
                    if rs is None or _keys(rs) != _keys(head) or not _rows(rs) or min(_rows(rs)) <= min(_rows(head)):
                        out.append('%d seq %d: repeat scene %r is not a later-row scene of the same speaker as %d' % (qid, seq, rep, it['headScene']))
        # define order = scene-group order for the remapped multi-target steps
        pairs = sorted((int(defines.get(i['actorId'], 'ACTOR999')[5:]), i['headScene']) for i in done if i.get('confidence') == 'speaker-pair')
        if any(b[1] <= a[1] for a, b in zip(pairs, pairs[1:])):
            out.append('%d seq %d: speaker-pair head scenes do not follow the actor define order %s' % (qid, seq, pairs))
    # chain
    prev = q['requirements']['previous']
    if prev != [p['id'] for p in mq['requirements']['previousQuests']] or prev != reg.get('previous') or q['requirements']['previousJoin'] != reg.get('previousJoin'):
        out.append('%d: previous %s / register %s / msq-arr %s disagree' % (qid, prev, reg.get('previous'), mq['requirements']['previousQuests']))
    for name, route in src.msq['routes'].items():
        if qid not in route:
            out.append('%d: not in route %s' % (qid, name))
            continue
        i = route.index(qid)
        if any(p not in route or route.index(p) >= i for p in prev):
            out.append('%d: a previous quest is not earlier in route %s' % (qid, name))
        if reg.get('next') is not None and (i + 1 >= len(route) or route[i + 1] != reg['next']):
            out.append('%d: next %s is not the following entry of route %s' % (qid, reg.get('next'), name))
    missing = sorted(p for p in prev if p not in src.playable_q)
    if missing != sorted(q.get('needsTestGrant', [])) or missing != sorted(reg.get('needsTestGrant', [])):
        out.append('%d: needsTestGrant %s / %s != previous quests outside playable.json %s' % (qid, q.get('needsTestGrant'), reg.get('needsTestGrant'), missing))
    if q.get('prerequisitesInList') != (not missing):
        out.append('%d: prerequisitesInList %s' % (qid, q.get('prerequisitesInList')))


def kinds_seen(src, qid):
    """Blocker kinds visible in the data for an unregistered quest."""
    d, mq = src.defs.get(qid), src.msq_q[qid]
    if d is None:
        return {'no-definition'}
    k = set()
    if set(d['capabilities']) - src.served:
        k.add('unserved-capability')
    if mq.get('questBattles'):
        k.add('quest-battle')
    if mq.get('instances'):
        k.add('instance')
    for st in d['steps']:
        if any('情感動作' in t['text'] for t in st['todos']):
            k.add('emote-todo')
        if st['type'] == 'deliver-item' and todo_qty(st) > 1:
            k.add('deliver-multi')
    sc = src.script(qid)
    if sc is not None and speaker_problems(sc, d):
        k.add('wrong-speaker')
    return k


def run(root, folder=None, register=None, quests=None, merged=False, notes=None):
    """Problems as a list. `register` / `quests` (questId -> definition) override the files (tests)."""
    folder = folder or os.path.join(root, 'data', 'original-client', 'quests', LANE)
    src = Sources(root, folder)
    if register is None:
        register = _load(os.path.join(folder, 'register.json'))
    out, seen = [], {}
    for reg in register['quests']:
        qid = reg['questId']
        if qid in seen:
            out.append('%d: listed twice' % qid)
        seen[qid] = 'registered'
        q = quests.get(qid) if quests is not None else (_load(os.path.join(folder, reg['file'])) if os.path.isfile(os.path.join(folder, reg.get('file', ''))) else None)
        if q is None or q.get('questId') != qid:
            out.append('%d: definition file %s missing or wrong id' % (qid, reg.get('file')))
            continue
        check_quest(src, q, reg, out, merged, notes)
    for e in register.get('installed', []):
        qid = e['questId']
        if qid in seen:
            out.append('%d: listed twice' % qid)
        seen[qid] = 'installed'
        if qid not in src.playable_q:
            out.append('%d: listed as installed but not in playable.json' % qid)
    for e in register.get('notRegistered', []):
        qid = e['questId']
        if qid in seen:
            out.append('%d: listed twice' % qid)
        seen[qid] = 'open'
        mq, sc = src.msq_q.get(qid), src.script(qid)
        if mq is None or e['name'] != mq['name'] or (sc is not None and e['name'] != sc['name']):
            out.append('%d: OPEN entry name %r is not the TC name' % (qid, e['name']))
        if qid in src.playable_q:
            out.append('%d: OPEN entry is in playable.json' % qid)
        ks = set(e.get('blockerKinds') or [])
        if not ks or ks - KINDS:
            out.append('%d: blockerKinds %s empty or unknown' % (qid, sorted(ks)))
        missing = ks - kinds_seen(src, qid)
        if missing:
            out.append('%d: claimed blocker kinds not visible in the data: %s' % (qid, sorted(missing)))
    for e in register['quests'] + register.get('installed', []) + register.get('notRegistered', []):
        s = e.get('station')
        if not isinstance(s, int) or not (FIRST <= s <= LAST) or src.suffix[s - 1] != e['questId'] or e.get('patch') != patch_of(s):
            out.append('%d: station/patch %r/%r do not match the convergence suffix and split' % (e['questId'], s, e.get('patch')))
    want = set(src.suffix[FIRST - 1:LAST])
    if set(seen) != want:
        out.append('stations %d-%d not covered exactly: missing %s, extra %s' % (FIRST, LAST, sorted(want - set(seen)), sorted(set(seen) - want)))
    return out


def main(argv):
    flags = [a for a in argv[1:] if a.startswith('--')]
    args = [a for a in argv[1:] if not a.startswith('--')]
    root = os.path.abspath(args[0]) if args else os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
    folder = os.path.abspath(args[1]) if len(args) > 1 else os.path.join(root, 'data', 'original-client', 'quests', LANE)
    notes = []
    problems = run(root, folder, merged='--merged' in flags, notes=notes)
    reg = _load(os.path.join(folder, 'register.json'))
    for n in notes:
        print('NOTE', n)
    for p in problems:
        print('PROBLEM', p)
    print('%s: %d registered, %d installed, %d OPEN, %d problems' % (LANE, len(reg['quests']), len(reg.get('installed', [])), len(reg.get('notRegistered', [])), len(problems)))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
