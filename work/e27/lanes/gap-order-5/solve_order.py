"""gap-order-5: static constraint solver for 'order-dp' scene-to-step rows (PATCH LANE; reads the repo, writes nothing).

Question: which OnSceneNNNNN does the server play for a (sequence, ACTOR/EOBJECT) interaction?  The client Lua never says
(work/lane-scenes/PATCH.md).  Re-uses the E25-C building blocks (work/e25c/tools/scene_event_order.py: event table from the
client hook IsAcceptEvent, structural scene units, anchors from structure/join/scene-define rows) and adds content constraints
taken from the decoded scene bodies (data/story/scenes/<id>.json):

  K1 monotone  events in IsAcceptEvent order take strictly increasing units          (E25-C F2: 411/413 on confident quests)
  K2 speaker   an ACTOR event takes a unit whose Talk(target) speaker key fits it: one actor keeps one key, two actors with
               different names never share a key (coupled inside the quest; keys come from the anchors, never guessed by name)
  K3 kind      an EOBJECT event never takes a unit in which an actor talks to the player; an ACTOR event on a content-free
               handler is allowed but costed, and only minimum-cost assignments are kept (parsimony)
  K4 use       every unit with a Talk(target) speaker (NpcTrade units excepted: they belong to a deliver step) is owned by an event
               (measured on 159 fully confident quests: 634/644 talk units and 50/53 trade units are used, so K4 is an assumption)
  P2 (second tier only) among the remaining solutions, those that own the fewest content-free handlers
               (measured: 6 of 67 content-free handlers are used on the 159 confident quests)

An interaction is PINNED when every kept solution gives it the same head unit.  Tier 'strict' = K1..K4, tier 'parsimony' = + P2.
Usage: solve_order.py <questId>...   (JSON lines on stdout)"""
import sys, os, json, re, collections
ROOT = os.environ.get('GAP_ROOT', 'D:/Download/remake')
sys.dont_write_bytecode = True
sys.path.insert(0, ROOT + '/work/e25c/tools'); sys.path.insert(0, ROOT + '/work/lane-scenes')
import scene_event_order as SEO   # noqa: E402  (read-only import)
import scene_mapper as SM         # noqa: E402

SYS = {'SYSTEM', 'SYSETM', 'POP_MESSAGE', 'ADV', 'Q', 'SYSTEM_TALK'}
AE = ('ACTOR', 'EOBJECT')
NODES = int(os.environ.get('GAP_NODES', '400000'))
CAP = int(os.environ.get('GAP_CAP', '20000'))


def target_keys(lua, unit):
    ks = set()
    for sc in lua['scenes']:
        if sc['scene'] in unit['scenes']:
            for st in sc['steps']:
                if st.get('speakerKey') and st.get('actor') == 'target' and st['speakerKey'] not in SYS:
                    ks.add(st['speakerKey'])
    return frozenset(ks)


def load_quest(q):
    Q = SEO.Quest(q, 'merged')
    Q.map = json.load(open('%s/data/original-client/quests/scenes/%d.json' % (ROOT, q), encoding='utf-8'))
    return Q


def solve(Q, exclude=None, k4=True):
    """exclude = index into Q.map['interactions'] whose anchor is dropped (leave-one-out validation)"""
    q = Q.q
    res = dict(questId=q, name=Q.map['name'])
    anc = Q.anchors(exclude)
    if anc is None:
        res['status'] = 'anchor-conflict'
        return res
    units = Q.units
    tk = [target_keys(Q.lua, u) for u in units]
    iscut = [any(x['cutscene'] for x in u['info']) for u in units]
    istrade = [any(x['trade'] for x in u['info']) for u in units]
    must = [bool(tk[i]) and not istrade[i] for i in range(len(units))]
    if not k4:
        must = [False] * len(units)
    names = {k: v.get('name') for k, v in Q.lua['defines'].items() if re.match(r'(ACTOR|EOBJECT)\d+$', k)}
    ev = Q.events
    n = len(ev)
    fixed = {e: u for e, u, l in anc if 0 <= e < n}
    owned_fixed = {u for e, u, l in anc if u < len(units)}
    free = [i for i, e in enumerate(ev) if i not in fixed and e['kind'] in AE and e['target']]
    free_set = set(free)
    res['undefinedEvents'] = [(ev[i]['seq'], ev[i].get('actorId')) for i in range(n) if i not in fixed and ev[i]['kind'] in AE and not ev[i]['target']]
    keys_of, key_owner = {}, {}

    def same(a, b):
        return a == b or (names.get(a) and names.get(a) == names.get(b))

    for e, u in fixed.items():
        d, k = ev[e]['target'], tk[u]
        if k and not iscut[u]:
            keys_of.setdefault(d, k)
            for kk in k:
                key_owner.setdefault(kk, d)
    sols = []
    nodes = [0]

    def rec(i, last, assign, kos, kof):
        nodes[0] += 1
        if len(sols) >= CAP or nodes[0] > NODES:
            return
        if i == n:
            own = set(assign.values()) | owned_fixed
            if any(must[u] and u not in own for u in range(len(units))):
                return
            sols.append(dict(assign))
            return
        if i in fixed:
            if fixed[i] > last and not any(must[u] and u not in owned_fixed for u in range(last + 1, fixed[i])):
                rec(i + 1, fixed[i], assign, kos, kof)
            return
        if i not in free_set:
            rec(i + 1, last, assign, kos, kof)
            return
        hi = next((fixed[j] for j in range(i + 1, n) if j in fixed), len(units))
        e = ev[i]
        d = e['target']
        left = sum(1 for j in range(i + 1, n) if j in free_set and j < next((j2 for j2 in range(i + 1, n) if j2 in fixed), n))
        for u in range(last + 1, hi):
            if u > last + 1 and any(must[x] and x not in owned_fixed for x in range(last + 1, u)):
                break        # a skipped unit with a target speaker could never be owned (monotone)
            if hi - u - 1 < left:
                break
            if e['kind'] == 'EOBJECT' and tk[u]:
                continue
            k = tk[u]
            kos2, kof2 = kos, kof
            if k and not iscut[u]:
                if d in kof and kof[d] != k:
                    continue
                if any(kos.get(kk) is not None and not same(kos[kk], d) for kk in k):
                    continue
                kos2, kof2 = dict(kos), dict(kof)
                for kk in k:
                    kos2.setdefault(kk, d)
                kof2[d] = k
            assign[i] = u
            rec(i + 1, u, assign, kos2, kof2)
            del assign[i]

    rec(0, -1, {}, dict(key_owner), dict(keys_of))
    res['status'] = 'ok'
    res['capHit'] = len(sols) >= CAP or nodes[0] > NODES
    res['nodes'] = nodes[0]
    res['solutionsAll'] = len(sols)

    def cost_actor_empty(s):
        return sum(1 for i, u in s.items() if ev[i]['kind'] == 'ACTOR' and units[u]['empty'])

    def empties(s):
        return sum(1 for i, u in s.items() if units[u]['empty'])
    strict = sols
    if strict:
        mc = min(cost_actor_empty(s) for s in strict)
        strict = [s for s in strict if cost_actor_empty(s) == mc]
        res['minActorOnEmpty'] = mc
    pars = strict
    if pars:
        me = min(empties(s) for s in pars)
        pars = [s for s in pars if empties(s) == me]
    res['solutionsStrict'] = len(strict)
    res['solutionsParsimony'] = len(pars)
    res['events'] = [dict(idx=i, seq=ev[i]['seq'], target=ev[i]['target'], kind=ev[i]['kind']) for i in free]

    def cands(S):
        c = {i: set() for i in free}
        for s in S:
            for i, u in s.items():
                c[i].add(units[u]['head'])
        return {i: sorted(v) for i, v in c.items()}
    res['candStrict'] = cands(strict)
    res['candParsimony'] = cands(pars)
    cap = res['capHit']
    res['pinStrict'] = {i: v[0] for i, v in res['candStrict'].items() if len(v) == 1 and not cap}
    res['pinParsimony'] = {i: v[0] for i, v in res['candParsimony'].items() if len(v) == 1 and not cap}
    return res


if __name__ == '__main__':
    for a in sys.argv[1:]:
        print(json.dumps(solve(load_quest(int(a))), ensure_ascii=False))
