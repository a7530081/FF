"""E27 lane msq-a: validate data/original-client/quests/e27-a/ (register.json + per-quest definitions) against the local data.

Read-only. No game data is rescanned: the inputs are the decoded scripts data/story/scenes/<id>.json (tools/story static decode of the TC
luab + text sheet), the TC-derived tables msq-arr.json / npcs/<territory>.json / quests/scenes/<id>.json, and the two capability lists in
the code (src/Reimagined.Runs/ClientQuests.cs FrontServedCapabilities, work/original-client-run/event_flow.py SUPPORTED_CAPABILITIES).
Run: python -I -B -X utf8 tools/original-client/quests/check_e27a_register.py [repo root [e27-a folder]]   (exit 0 = no problem)
A passing check is engineering evidence only; it says nothing about client behaviour."""
import json
import os
import re
import sys

EQUIP_CALLS = ('IsItemsEquipped', 'GetNumOfItems')          # wear / carry checks: no served capability
HANDOVER_CALLS = ('GetNpcTradeItemInfo',)                     # NpcTrade answer: needs the hand-over capability
STEP_TYPES = {'accept', 'talk', 'report'}                     # step types served without a closed capability
HANDOVER_STEP_TYPES = {'deliver-item'}


def _load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def served_capabilities(root):
    """Both capability lists, parsed from the code; they must agree."""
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


class Sources:
    def __init__(self, root):
        self.root = root
        self.q = os.path.join(root, 'data', 'original-client', 'quests')
        self.msq = _load(os.path.join(self.q, 'msq-arr.json'))
        self.msq_q = {x['questId']: x for x in self.msq['quests']}
        self.playable_q = {x['questId']: x for x in _load(os.path.join(self.q, 'playable.json'))['quests']}
        self.playable = set(self.playable_q)
        self.served = served_capabilities(root)
        self._npcs, self._scripts, self._maps = {}, {}, {}

    def script(self, qid):
        if qid not in self._scripts:
            p = os.path.join(self.root, 'data', 'story', 'scenes', '%d.json' % qid)
            self._scripts[qid] = _load(p) if os.path.isfile(p) else None
        return self._scripts[qid]

    def scene_map(self, qid):
        if qid not in self._maps:
            p = os.path.join(self.q, 'scenes', '%d.json' % qid)
            self._maps[qid] = _load(p) if os.path.isfile(p) else None
        return self._maps[qid]

    def npcs(self, territory):
        if territory not in self._npcs:
            p = os.path.join(self.root, 'data', 'original-client', 'npcs', '%d.json' % territory)
            self._npcs[territory] = _load(p) if os.path.isfile(p) else None
        return self._npcs[territory]


def hook_calls(script):
    return set(re.findall(r'p\d:(\w+)\(', json.dumps(script.get('hooks', {}), ensure_ascii=False)))


def _scene(script, n):
    return next((s for s in script['scenes'] if s['scene'] == n), None)


def _speakers(sc):
    return {st.get('speakerKey') for st in sc['steps'] if st['kind'] == 'talk' and st.get('speakerKey')}


def check_npc(src, qid, who, npc, out):
    """ENpc: verbatim name in the decoded script defines, and a placement row in npcs/<territory>.json (same base, name, Level row)."""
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


def check_quest(src, q, reg, out):
    qid = q['questId']
    script = src.script(qid)
    if script is None:
        out.append('%d: no decoded script data/story/scenes/%d.json' % (qid, qid))
        return
    mq = src.msq_q.get(qid)
    # names verbatim (decoded TC text sheet / msq-arr client-sheet)
    for label, name in (('definition', q['name']), ('register', reg.get('name'))):
        if name != script['name'] or (mq and name != mq['name']):
            out.append('%d: %s name %r != script %r / msq-arr %r' % (qid, label, name, script['name'], mq and mq['name']))
    # after the integrator's merge the playable.json entry must be the registered definition unchanged
    if qid in src.playable and src.playable_q[qid] != q:
        out.append('%d: already in playable.json with a different definition' % qid)
    # capabilities and hook calls
    caps = set(q.get('capabilities') or [])
    if caps - src.served:
        out.append('%d: capabilities not served: %s' % (qid, sorted(caps - src.served)))
    calls = hook_calls(script)
    if calls & set(EQUIP_CALLS):
        out.append('%d: script hooks check worn/carried items (%s): no served capability' % (qid, sorted(calls & set(EQUIP_CALLS))))
    if calls & set(HANDOVER_CALLS) and 'hand-over' not in caps:
        out.append('%d: script hooks read NpcTrade (%s) but hand-over is not a capability' % (qid, sorted(calls & set(HANDOVER_CALLS))))
    if q.get('questBattles') or (mq and mq.get('questBattles')) or q.get('instances') or (mq and mq.get('instances')):
        out.append('%d: quest battle / instance listed' % qid)
    # placements
    check_npc(src, qid, 'issuer', q['issuer'], out)
    check_npc(src, qid, 'receiver', q['receiver'], out)
    scene_ids = {s['scene'] for s in script['scenes']}
    smap = src.scene_map(qid)
    seqs = [s['seq'] for s in q['steps']]
    if seqs != sorted(seqs) or seqs[0] != 0 or seqs[-1] != 255:
        out.append('%d: step sequence order %s' % (qid, seqs))
    for st in q['steps']:
        seq = st['seq']
        allowed = STEP_TYPES | (HANDOVER_STEP_TYPES if 'hand-over' in caps else set())
        if st['type'] not in allowed:
            out.append('%d seq %d: step type %s not served' % (qid, seq, st['type']))
        if st.get('kills'):
            out.append('%d seq %d: kill targets' % (qid, seq))
        for n in st['targetEnpc']:
            check_npc(src, qid, 'seq %d target' % seq, n, out)
        if not st.get('scenes'):
            out.append('%d seq %d: scenes[] empty' % (qid, seq))
        for sc in st.get('scenes', []):
            if sc['scene'] not in scene_ids:
                out.append('%d seq %d: scene %d not in the decoded script' % (qid, seq, sc['scene']))
        targets = {n['enpcBaseId'] for n in st['targetEnpc']}
        done = [i for i in st['interactions'] if i['completesStep'] and i['actorId'] in targets]
        if not done:
            out.append('%d seq %d: no completing interaction for a target ENpc' % (qid, seq))
        for it in st['interactions']:
            for p in it['playPlan']:
                if p['scene'] not in scene_ids:
                    out.append('%d seq %d: actor %d plays scene %d, not in the decoded script' % (qid, seq, it['actorId'], p['scene']))
        for it in done:
            head = _scene(script, it['headScene'])
            if head is None:
                continue
            kinds = {x['kind'] for x in head['steps']}
            if seq == 0 and 'quest_offer' not in kinds:
                out.append('%d seq 0: head scene %d has no QuestOffer' % (qid, it['headScene']))
            if seq == 255 and 'quest_reward' not in kinds:
                out.append('%d seq 255: head scene %d has no QuestReward' % (qid, it['headScene']))
            if seq not in (0, 255) and 'talk' not in kinds:
                out.append('%d seq %d: completing scene %d has no Talk' % (qid, seq, it['headScene']))
            if st.get('scenes') and st['scenes'][0]['scene'] != it['playPlan'][0]['scene']:
                out.append('%d seq %d: scenes[] %d != completing interaction scene %d' % (qid, seq, st['scenes'][0]['scene'], it['playPlan'][0]['scene']))
            if smap is not None:
                m = [x for x in smap['interactions'] if x['sequence'] == seq and x['actor']['id'] == it['actorId']]
                if not m or m[0]['headScene'] != it['headScene']:
                    out.append('%d seq %d: scene map quests/scenes/%d.json disagrees for actor %d' % (qid, seq, qid, it['actorId']))
            if it.get('confidence') == 'order-dp':
                # order alone is not enough: require a speaker key used by no other scene of the same sequence
                own = _speakers(head)
                others = set()
                for x in st['interactions']:
                    if x is not it:
                        for p in x['playPlan']:
                            o = _scene(script, p['scene'])
                            if o is not None:
                                others |= _speakers(o)
                if not own or own & others:
                    out.append('%d seq %d: order-dp scene %d has no speaker key of its own (%s / %s)' % (qid, seq, it['headScene'], sorted(own), sorted(others)))
                if not it.get('e27Basis'):
                    out.append('%d seq %d: order-dp interaction without e27Basis' % (qid, seq))
        # EObjs listed on a talk step must be untargetable in that sequence (they would need eobj-interact otherwise)
        if st['type'] == 'talk' and st.get('targetEobj'):
            tp = json.dumps(script.get('hooks', {}).get('IsTargetingPossible', {}), ensure_ascii=False)
            ids = {d['value']: k for k, d in script['defines'].items() if k.startswith('EOBJECT') and 'value' in d}
            for e in st['targetEobj']:
                key = ids.get(e['eobjId'])
                pat = r'"args": \[false\], "condition": "[^"]*== SEQ_%d and[^"]*GetBaseId\(\) == %s"' % (seq, key)
                if key is None or not re.search(pat, tp):
                    out.append('%d seq %d: EObj %s is not shown untargetable at SEQ_%d (IsTargetingPossible)' % (qid, seq, e['eobjId'], seq))
    # chain order against the msq route
    route = src.msq['routes'].get(reg.get('route'), [])
    if qid not in route:
        out.append('%d: not in route %r' % (qid, reg.get('route')))
    else:
        i = route.index(qid)
        prev = q['requirements']['previous']
        if prev != reg.get('previous') or q['requirements']['previousJoin'] != reg.get('previousJoin'):
            out.append('%d: register previous %s/%s != definition %s/%s' % (qid, reg.get('previous'), reg.get('previousJoin'), prev, q['requirements']['previousJoin']))
        if mq and [p['id'] for p in mq['requirements']['previousQuests']] != prev:
            out.append('%d: previous %s != msq-arr %s' % (qid, prev, mq['requirements']['previousQuests']))
        for p in prev:
            if p not in route or route.index(p) >= i:
                out.append('%d: previous %d is not earlier in route %s' % (qid, p, reg.get('route')))
        if reg.get('next') is not None and (i + 1 >= len(route) or route[i + 1] != reg['next']):
            out.append('%d: next %s is not the following route entry' % (qid, reg.get('next')))
        missing = [p for p in prev if p not in src.playable]
        if sorted(missing) != sorted(q.get('needsTestGrant', [])) or sorted(missing) != sorted(reg.get('needsTestGrant', [])):
            out.append('%d: needsTestGrant %s != previous quests outside playable.json %s' % (qid, q.get('needsTestGrant'), missing))
        if q.get('prerequisitesInList') != (not missing):
            out.append('%d: prerequisitesInList %s' % (qid, q.get('prerequisitesInList')))


def check_not_registered(src, entry, out):
    """Each OPEN entry: the stated blocker kind must be visible in the data."""
    qid = entry['questId']
    script = src.script(qid)
    mq = src.msq_q.get(qid)
    if script is None or mq is None:
        out.append('%d: OPEN entry without script / msq-arr row' % qid)
        return
    if entry['name'] != script['name'] or entry['name'] != mq['name']:
        out.append('%d: OPEN entry name %r != %r' % (qid, entry['name'], script['name']))
    if qid in src.playable:
        out.append('%d: OPEN entry is in playable.json' % qid)
    kind = entry['blockerKind']
    if kind == 'equip-check':
        if not hook_calls(script) & set(EQUIP_CALLS):
            out.append('%d: equip-check claimed but no %s in hooks' % (qid, EQUIP_CALLS))
    elif kind == 'capability':
        defs = src.definitions()
        caps = set(defs[qid]['capabilities']) if qid in defs else set()
        if not (caps - src.served) and not mq.get('questBattles') and not mq.get('instances'):
            out.append('%d: capability blocker claimed but every capability is served' % qid)
    else:
        out.append('%d: unknown blockerKind %r' % (qid, kind))


def _definitions(self):
    if not hasattr(self, '_defs'):
        self._defs = {x['questId']: x for x in _load(os.path.join(self.q, 'definitions-e25d.json'))['quests']}
    return self._defs


Sources.definitions = _definitions


def run(root, register=None, quests=None, folder=None):
    """Returns the list of problems. `register` / `quests` (questId -> definition) / `folder` override the files (tests)."""
    src = Sources(root)
    folder = folder or os.path.join(src.q, 'e27-a')
    if register is None:
        register = _load(os.path.join(folder, 'register.json'))
    out = []
    seen = set()
    for reg in register['quests']:
        qid = reg['questId']
        if qid in seen:
            out.append('%d: registered twice' % qid)
        seen.add(qid)
        q = quests.get(qid) if quests is not None else (_load(os.path.join(folder, reg['file'])) if os.path.isfile(os.path.join(folder, reg['file'])) else None)
        if q is None or q.get('questId') != qid:
            out.append('%d: definition file %s missing or wrong id' % (qid, reg.get('file')))
            continue
        check_quest(src, q, reg, out)
    for e in register.get('notRegistered', []):
        if e['questId'] in seen:
            out.append('%d: both registered and OPEN' % e['questId'])
        check_not_registered(src, e, out)
    return out


def main(argv):
    root = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
    folder = os.path.abspath(argv[2]) if len(argv) > 2 else os.path.join(root, 'data', 'original-client', 'quests', 'e27-a')
    problems = run(root, folder=folder)
    reg = _load(os.path.join(folder, 'register.json'))
    for p in problems:
        print('PROBLEM', p)
    print('e27-a: %d registered, %d OPEN, %d problems' % (len(reg['quests']), len(reg.get('notRegistered', [])), len(problems)))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
