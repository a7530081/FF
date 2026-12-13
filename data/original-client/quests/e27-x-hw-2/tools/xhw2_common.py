"""e27 lane x-hw-2 shared helpers (read-only on the repo; engineering data, never client behaviour).

Population and order come from the local TC sheets (Quest + ScenarioTree via tools/story/_msq_schema.py), the per-quest facts from
data/story/quests/quests/<id>.json (built from the same sheets by tools/story/build_msq.py --all-quests) and the decoded client script
data/story/scenes/<id>.json. Names are verbatim from the sheets; every value is re-read from the sheets by check_x_hw_2.py.
"""
import glob
import json
import os
import re
import sys
from pathlib import Path

SCHEMA = {
    'Quest': 'state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml',
    'Level': 'tools/engine_route/town_schemas/Level.yml',
    'ENpcResident': 'tools/engine_route/town_schemas/ENpcResident.yml',
    'TerritoryType': 'state/test-work/story-schemas/TerritoryType.yml',
    'ContentFinderCondition': 'state/test-work/story-schemas/ContentFinderCondition.yml',
}
HW_EXPANSION = 1          # ExVersion row 1 = 蒼天伊修加爾德 (TerritoryType.ExVersion 1 for r2t1/r2t2; story record expansion.id 1)
SLICES = 4
SLICE_NO = 2
FOLDER = 'e27-x-hw-2'
CLOSED_ORDER = ['quest-battle', 'instance-duty', 'event-enemies', 'enter-area', 'unclassified-step']


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


class Sheets:
    def __init__(self, repo, exd=None):
        if exd is None:
            exd = os.environ.get('E27_EXD', '').strip()
        if not exd:
            raise ValueError('Set E27_EXD to the local named_tables/exd directory (read-only TC sheet export)')
        sys.path.insert(0, str(Path(repo) / 'tools' / 'story'))
        import _msq_schema as S   # noqa: E402
        self.S, self.repo, self.exd = S, Path(repo), Path(exd)
        self._c = {}

    def read(self, name, rows=None, want=None, schema=True):
        key = (name, None if rows is None else tuple(sorted(rows)), None if want is None else tuple(sorted(want)))
        if key not in self._c:
            sch = self.repo / SCHEMA[name] if schema and name in SCHEMA else None
            self._c[key] = self.S.read(self.exd, name, sch, rows=None if rows is None else set(rows), want=want)
        return self._c[key]

    def text(self, native):
        serial = int(native.rsplit('_', 1)[1])
        return {r.get('Column0', ''): r.get('Column1', '') for r in self.S.read(self.exd, 'quest/%03d/%s' % (serial // 100, native)).values()}


def served_capabilities(repo):
    src = (Path(repo) / 'src' / 'Reimagined.Runs' / 'ClientQuests.cs').read_text(encoding='utf-8')
    m = re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}', src)
    if not m:
        raise SystemExit('FrontServedCapabilities not found in ClientQuests.cs')
    served = set(re.findall(r'"([^"]+)"', m.group(1)))
    front = (Path(repo) / 'work/original-client-run/event_flow.py').read_text(encoding='utf-8')
    match = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', front, re.M)
    if not match or set(re.findall(r"'([^']+)'", match.group(1))) != served or len(served) != 7:
        raise ValueError('front/rules capability snapshot drift')
    return served


def served_territories(repo):
    """A territory is served when the front can load data/original-client/npcs/<territory>.json (work/original-client-run/bridge_front.py:818,
    event_flow.py:301-306). INFERRED proxy: no other 'served territory' list exists in the repo."""
    return {int(os.path.basename(f)[:-5]) for f in glob.glob(str(Path(repo) / 'data/original-client/npcs/*.json'))}


def slice_bounds(n, k=SLICE_NO, parts=SLICES):
    """First n % parts slices take one extra quest (N=138 -> sizes 35, 35, 34, 34), the same rule as x-hw-1, x-hw-3 and x-hw-4,
    so the four lanes tile without overlap or gap (the first release used n*k//parts: 34/35/34/35, which put 67150 in two lanes and left 67181 in none)."""
    q, r = divmod(n, parts)
    sizes = [q + (1 if i < r else 0) for i in range(parts)]
    lo = sum(sizes[:k - 1])
    return (lo, lo + sizes[k - 1])


def load_story_msq(repo):
    out = {}
    for f in glob.glob(str(Path(repo) / 'data/story/quests/quests/*.json')):
        q = jload(f)
        if q.get('inMsq') and q['expansion']['id'] == HW_EXPANSION:
            out[q['id']] = q
    return out


def order_and_slice(sheets, repo):
    tree = sheets.read('ScenarioTree', schema=False)
    msq = load_story_msq(repo)
    missing = sorted(set(msq) - set(tree))
    if missing:
        raise SystemExit('story MSQ quests missing from ScenarioTree: %s' % missing)
    ids = sorted(msq, key=lambda i: (tree[i]['Column6'], tree[i]['Column0'], i))
    lo, hi = slice_bounds(len(ids))
    return ids, (lo, hi), msq, tree


# ----------------------------------------------------------------- step classification (from the story record)
def seq_kinds(q):
    """seq -> list of (kind, detail). kinds: talk, report, kill, enter-area, content-entry, content-result, unclassified."""
    out = {}
    content = bool(q['content']['instanceContent'] or q['content']['questBattles'])
    for sq in q['objectives']['sequences']:
        seq = sq['seq']
        if seq == 0:
            continue
        ks = []
        for l in sq['listeners']:
            kind, role = l['kind'], l['role']
            if role in ('present', 'present-indexed'):
                continue
            if kind == 'ENpcResident' and role == 'target':
                ks.append('report' if seq == 255 else 'talk')
            elif role in ('enemy', 'enemy-target') or (kind == 'special' and role == 'enemy-group'):
                ks.append('kill')
            elif role == 'area-target':
                ks.append('enter-area')
            elif kind == 'special' and role == 'content-result':
                nm = l.get('name') or ''
                if 'duty-or-battle-entry' in nm:
                    ks.append('content-entry')
                else:
                    ks.append('content-result')
            else:
                ks.append('unclassified')
        if not ks:
            ks = ['unclassified']
        out[seq] = sorted(set(ks))
    return out


def quest_capabilities(q, story):
    """(required, closed) capability tags. Tag names follow definitions-e25d.json / FrontServedCapabilities where one exists."""
    req, closed = set(), set()
    kinds = seq_kinds(q)
    allk = {k for v in kinds.values() for k in v}
    if q['cutscenes']:
        req.add('cutscene')
    if 'GetNpcTradeItems' in story['hooks'] and any(st['kind'] == 'trade' for sc in story['scenes'] for st in sc['steps']):
        req.add('hand-over')
    if q['content']['questBattles']:
        req.add('quest-battle')
    if q['content']['instanceContent']:
        closed.add('instance-duty')
    if 'kill' in allk:
        closed.add('event-enemies')
    if 'enter-area' in allk:
        closed.add('enter-area')
    if 'content-result' in allk and not (q['content']['instanceContent'] or q['content']['questBattles']):
        closed.add('enter-area')      # zone/area arrival listener (pseudo listener 5020000 with a POPRANGE): range event, OF_QUEST_RANGE
    if 'content-entry' in allk and not q['content']['instanceContent'] and not q['content']['questBattles']:
        req.add('quest-battle')    # entry pseudo listener without a content link: emote/area-type entry, no served path
    if 'unclassified' in allk:
        closed.add('unclassified-step')
    return sorted(req), sorted(closed, key=lambda c: CLOSED_ORDER.index(c))


# ----------------------------------------------------------------- scene dispatch (hook chain with speaker validation)
def _strip_not(c):
    """Remove every `not ( ... )` group (balanced parentheses, any depth)."""
    out, i = [], 0
    while i < len(c):
        if c.startswith('not (', i):
            depth, j = 0, i + 4
            while j < len(c):
                if c[j] == '(':
                    depth += 1
                elif c[j] == ')':
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            i = j + 1
            continue
        out.append(c[i])
        i += 1
    return ''.join(out)


def hook_chain(story):
    """IsAcceptEvent branches that return true: [(seq, actorDefine, actorId, guardedByUI8AL)] in script order."""
    h = story['hooks'].get('IsAcceptEvent')
    out = []
    for st in (h or {}).get('steps', []):
        if st.get('args') != [True]:
            continue
        pos = _strip_not(st.get('condition') or '')
        sq = re.findall(r'== (SEQ_\w+)', pos)
        ac = re.findall(r'p3 == (ACTOR\d+)', pos)
        if len(sq) != 1 or len(ac) != 1:
            return None
        seq = 255 if sq[0] == 'SEQ_FINISH' else int(sq[0].split('_')[1])
        out.append((seq, ac[0], story['defines'][ac[0]]['value']))
    return out


def scene_info(story):
    info = {}
    for sc in story['scenes']:
        kinds = [s['kind'] for s in sc['steps']]
        keys = []
        for s in sc['steps']:
            k = s.get('speakerKey')
            if s['kind'] == 'talk' and k and k not in keys:
                keys.append(k)
        info[sc['scene']] = dict(kinds=kinds, speakers=keys, offer='quest_offer' in kinds, accepted='quest_accepted' in kinds,
                                 reward='quest_reward' in kinds, trade='trade' in kinds, cutscene='cutscene' in kinds,
                                 talk='talk' in kinds)
    return info


def solve_dispatch(story, issuer_id):
    """Exact dispatch for plain talk / report / hand-over quests, or (None, reason).
    Rule (INFERRED from the script structure, validated by speaker keys; never a client observation):
      - scenes that call QuestOffer / QuestAccepted are the issuer's accept scenes (script order);
      - the remaining scenes, in numeric order, are consumed one per IsAcceptEvent true-branch (script order) after dropping the issuer@SEQ_0
        pair; a scene that contains the NpcTrade call (hand-over) also consumes the next scene as its post-hand-over continuation;
      - every branch/scene pair must agree on the speaker key: one key per actor, a different key for a different actor, a key whose
        decoded name (story speakers, basis R1-R3) exists must equal the actor's ACTOR define name;
      - a scene with no talk (cutscene only) cannot be matched to a branch -> not exact.
    """
    chain = hook_chain(story)
    if chain is None:
        return None, 'IsAcceptEvent has a branch with extra conditions'
    info = scene_info(story)
    accept = sorted(s for s, i in info.items() if i['offer'] or i['accepted'])
    rest = [s for s in sorted(info) if s not in accept]
    if issuer_id is not None:
        chain = [c for c in chain if not (c[0] == 0 and c[2] == issuer_id)]
    pairs, scenes_used, i = [], [], 0
    cont = {}
    sc_iter = list(rest)
    k = 0
    for c in chain:
        if k >= len(sc_iter):
            return None, 'more branches (%d) than scenes' % len(chain)
        s = sc_iter[k]
        k += 1
        if info[s]['trade'] and k < len(sc_iter):
            cont[s] = sc_iter[k]
            k += 1
        pairs.append((c, s))
    if k != len(sc_iter):
        return None, 'unmatched scenes %s (branches %d, scenes %s)' % (sc_iter[k:], len(chain), rest)
    # speaker validation
    actor_key, key_actor = {}, {}
    spk = story.get('speakers', {})
    for (seq, define, aid), s in pairs:
        if not info[s]['talk']:
            return None, 'scene %d has no talk step (cutscene only)' % s
        keys = [x for x in info[s]['speakers']]
        if len(keys) != 1:
            return None, 'scene %d has %d speaker keys' % (s, len(keys))
        key = re.sub(r'_\d+$', '', keys[0])
        if actor_key.setdefault(aid, key) != key or key_actor.setdefault(key, aid) != aid:
            return None, 'speaker key %s conflicts for actor %d' % (key, aid)
        nm = (spk.get(key) or {}).get('name')
        if nm and nm != story['defines'][define]['name']:
            return None, 'speaker %s name %r != actor %r' % (key, nm, story['defines'][define]['name'])
    return dict(pairs=[(c[0], c[1], c[2], s) for c, s in pairs], accept=accept, cont=cont, speakers=actor_key), None


def placement_gate(repo, qid, q, actor_ids):
    """Every actor of the dispatch must stand in a served territory: a Level-row candidate (data/story record, from the Level sheet) with a row in
    data/original-client/npcs/<territory>.json whose spawn policy is standing, or quest-gated with this quest id. Returns a list of problems."""
    served = served_territories(repo)
    cands = {a['id']: a.get('placementCandidates', []) for a in q['scriptActors'] if a['kind'] == 'ENpcResident'}
    docs, problems = {}, []
    for aid in sorted(actor_ids):
        ok = False
        for c in cands.get(aid, []):
            t = c['territoryId']
            if t not in served:
                continue
            if t not in docs:
                docs[t] = jload(Path(repo) / ('data/original-client/npcs/%d.json' % t))['npcs']
            for n in docs[t]:
                if n['enpcBaseId'] == aid and (n.get('levelRow') or {}).get('row') == c['levelId']:
                    sp = n.get('spawn') or {}
                    if sp.get('policy') == 'standing' or (sp.get('policy') == 'quest-gated' and qid in sp.get('questIds', [])):
                        ok = True
        if not ok:
            problems.append(aid)
    return problems
