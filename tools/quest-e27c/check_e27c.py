"""E27 lane msq-c checker: validates data/original-client/quests/e27-c/ against the installed TC sheets and the decoded client scripts.

Run:  python -I -B -X utf8 tools/quest-e27c/check_e27c.py [e27c_dir]        exit 0 = all checks pass, 1 = a failure (listed)

Read-only. Sources:
  TC EXD sheets Quest / ENpcResident / Level through work/quest-data/common.py (D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd)
  data/story/scenes/<id>.json (decoded quest Lua), data/original-client/quests/msq-arr.json routes (station order),
  data/original-client/quests/playable.json (must not already list the quest), src/Reimagined.Runs/ClientQuests.cs FrontServedCapabilities
  and work/original-client-run/event_flow.py SUPPORTED_CAPABILITIES (capability set).
Checks (per quest of register.json):
  names   quest Name / Id / level / PreviousQuest / IssuerStart / IssuerLocation / TargetEnd equal the Quest row;
          every ENpc name equals ENpcResident.Singular; every placement equals its Level row (Object, Territory, X/Y/Z)
  actors  every interaction actor is an ACTOR define of the Quest row (QuestParams) and of the decoded script
  scenes  every played scene exists in the decoded script; the quest object and its scene map agree; every script scene is used or listed
          unused with its role; a 'join' head scene's first speaker key resolves to the actor name across the decoded quests; a
          'structure' report/accept head chain contains the QuestReward / QuestOffer scene; cutscene ids equal the Quest row's CUT_* args
  chain   requirements.previous is the preceding quest of every msq route; the station number is the convergence position
  caps    capabilities are served by both the host and the front list; the quest is not in playable.json
  host    the keys src/Reimagined.Runs/ClientQuests.cs LoadCore (lines 171-247 at HEAD 7c7035c) reads without a default are present
  ref     where a SapphireServer 3.3 script exists (work/lane-scenes/sapphire_ref.py, reference tier), every rebound head equals its
          onTalk trigger scene and every chained scene equals its SceneNNNNNReturn chain; a 'reference' binding needs that script
Every interaction actor (idle ones too) needs a Level row whose Object is the actor (any territory).
"""
import collections
import json
import os
import re
import sys

ROOT = os.environ.get('E27C_ROOT') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
QDIR = os.path.join(ROOT, 'data', 'original-client', 'quests')
LUA = os.path.join(ROOT, 'data', 'story', 'scenes')
EPS = 0.01


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def sheets():
    sys.path.insert(0, os.path.join(ROOT, 'work', 'quest-data'))
    import common as C   # noqa: E402  (sheet reader only; writes nothing)
    return C.rd('Quest'), C.rd('ENpcResident'), C.rd('Level')


def served_caps():
    cs = open(os.path.join(ROOT, 'src', 'Reimagined.Runs', 'ClientQuests.cs'), encoding='utf-8').read()
    m = re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}', cs)
    host = set(re.findall(r'"([\w-]+)"', m.group(1))) if m else set()
    ef = open(os.path.join(ROOT, 'work', 'original-client-run', 'event_flow.py'), encoding='utf-8').read()
    m2 = re.search(r'SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', ef)
    front = set(re.findall(r"'([\w-]+)'", m2.group(1))) if m2 else set()
    return host & front, host, front


def speaker_names(keys):
    """speaker key -> (resolved name | None, why). Rule: a key is resolved when every decoded quest that names it (QuestReward/QuestOffer
    join or global-consistent) gives one name, or the candidate lists of all decoded quests that list it intersect in one name."""
    named = collections.defaultdict(collections.Counter)
    cands = collections.defaultdict(list)
    for f in os.listdir(LUA):
        if not f.endswith('.json'):
            continue
        try:
            d = jload(os.path.join(LUA, f))
        except (OSError, ValueError):
            continue
        for k, v in (d.get('speakers') or {}).items():
            if k not in keys:
                continue
            if v.get('name'):
                named[k][v['name']] += 1
            if v.get('candidates'):
                cands[k].append(set(v['candidates']))
    out = {}
    for k in keys:
        if len(named[k]) == 1:
            n = next(iter(named[k]))
            out[k] = (n, 'named by %d decoded quests' % named[k][n])
        elif cands[k] and len(set.intersection(*cands[k])) == 1:
            out[k] = (next(iter(set.intersection(*cands[k]))), 'candidate intersection over %d decoded quests' % len(cands[k]))
        else:
            out[k] = (None, 'unresolved (%s)' % (dict(named[k]) or 'no name'))
    return out


def sapphire():
    sys.path.insert(0, os.path.join(ROOT, 'work', 'lane-scenes'))
    import sapphire_ref as SR   # noqa: E402  (reads the evidence pack jsonl only)
    return SR


def first_speaker(sc):
    for s in sc['steps']:
        if s.get('kind') == 'talk' and s.get('speakerKey'):
            return s['speakerKey']
    return None


def check(e27c_dir, quest_sheet=None, enpc=None, level=None, speakers=None, sapph=None):
    errs = []
    notes = []

    def need(ok, msg):
        if not ok:
            errs.append(msg)
        return ok

    reg = jload(os.path.join(e27c_dir, 'register.json'))
    need(reg.get('enabled') is False and reg.get('registered') is False, 'register.json must stay enabled=false / registered=false')
    if quest_sheet is None:
        quest_sheet, enpc, level = sheets()
    caps, host, front = served_caps()
    by_object = collections.defaultdict(list)
    for k, v in level.items():
        by_object[v['Object']].append(k)
    if sapph is None:
        SR = sapphire()
        ms = SR.load_methods()
        sapph = {r['questId']: SR.parse_quest(ms[r['questId']]) for r in reg['quests'] if r['questId'] in ms}
    need(bool(host) and bool(front), 'capability lists not found in ClientQuests.cs / event_flow.py')
    playable = {q['questId'] for q in jload(os.path.join(QDIR, 'playable.json'))['quests']}
    routes = jload(os.path.join(QDIR, 'msq-arr.json'))['routes']
    first = next(iter(routes.values()))
    suffix = first[first.index(65781):]
    luas, docs, maps = {}, {}, {}
    for r in reg['quests']:
        qid = r['questId']
        docs[qid] = jload(os.path.join(e27c_dir, '%d.json' % qid))
        maps[qid] = jload(os.path.join(e27c_dir, 'scenes', '%d.json' % qid))
        luas[qid] = jload(os.path.join(LUA, '%d.json' % qid))
    if speakers is None:
        keys = set()
        for qid, lua in luas.items():
            keys |= {first_speaker(sc) for sc in lua['scenes']} - {None}
        speakers = speaker_names(keys)
    for r in reg['quests']:
        qid = r['questId']
        q, smap, lua = docs[qid], maps[qid], luas[qid]
        tag = '%d %s' % (qid, q['name'])
        row = quest_sheet.get(qid)
        if not need(row is not None, '%s: no Quest row' % tag):
            continue
        # ---- names / sheet
        need(q['name'] == row['Name'] == r['name'] == lua['name'], '%s: name differs from Quest.Name %r' % (tag, row['Name']))
        need(q['nativeId'] == row['Id'], '%s: nativeId %r != Quest.Id %r' % (tag, q['nativeId'], row['Id']))
        need(q['level'] == row['ClassJobLevel[0]'] == r['level'], '%s: level != ClassJobLevel[0] %r' % (tag, row['ClassJobLevel[0]']))
        prev = [row.get('PreviousQuest[%d]' % i, 0) for i in range(3)]
        need(q['requirements']['previous'] == [p for p in prev if p] == r['previous'], '%s: previous != PreviousQuest %r' % (tag, prev))
        need(q['issuer']['enpcBaseId'] == row['IssuerStart'] and q['issuer']['levelRow'] == row['IssuerLocation'],
             '%s: issuer != IssuerStart/IssuerLocation' % tag)
        need(q['receiver']['enpcBaseId'] == row['TargetEnd'], '%s: receiver != TargetEnd' % tag)
        refs = [('issuer', q['issuer']), ('receiver', q['receiver'])]
        for st in q['steps']:
            refs += [('seq %d target' % st['seq'], n) for n in st['targetEnpc']]
        for where, n in refs:
            e = enpc.get(n['enpcBaseId'])
            need(e is not None and e['Singular'] == n['name'], '%s %s: name %r != ENpcResident %r' % (tag, where, n['name'], e and e['Singular']))
            lv = level.get(n.get('levelRow'))
            if need(lv is not None, '%s %s: no Level row %r' % (tag, where, n.get('levelRow'))):
                need(lv['Object'] == n['enpcBaseId'] and lv['Territory'] == n['territoryId'], '%s %s: Level row object/territory mismatch' % (tag, where))
                need(all(abs(a - b) < EPS for a, b in zip(n['position'], (lv['X'], lv['Y'], lv['Z']))), '%s %s: position != Level row' % (tag, where))
        # ---- host keys (ClientQuests.cs LoadCore)
        try:
            for k in ('categoryName', 'previous', 'previousJoin'):
                q['requirements'][k]
            q['issuer']['enpcBaseId'], q['receiver']['enpcBaseId']
            for st in q['steps']:
                st['seq'], st['type'], [t['enpcBaseId'] for t in st['targetEnpc']]
                need(st['kills'] == [] and isinstance(st['todos'], list), '%s seq %d: kills / todos for the host' % (tag, st['seq']))
            q['rewards']['gil'], q['rewards']['expFactor']
            [(i['itemId'], i['count']) for n in ('items', 'optionalItems') for i in q['rewards'][n]]
        except (KeyError, TypeError) as e:
            need(False, '%s: key %s missing for the host loader' % (tag, e))
        # ---- actors
        sheet_actors = {row['QuestParams[%d].ScriptArg' % i] for i in range(50)
                        if str(row.get('QuestParams[%d].ScriptInstruction' % i) or '').startswith('ACTOR')}
        lua_actors = {v['value']: v['name'] for k, v in lua['defines'].items() if k.startswith('ACTOR') and isinstance(v, dict) and 'value' in v}
        raw = {sc['scene']: sc for sc in lua['scenes']}
        used = set()
        smap_by = {(i['sequence'], i['actor']['id']): i for i in smap['interactions']}
        trig, chain = sapph.get(qid, (None, None))
        changed = {(c['seq'], c['actorId']) for c in q['e27c']['changes'] if c['action'] == 'rebound'}
        for st in q['steps']:
            for sd in st.get('scenes') or []:
                need(sd['scene'] in raw, '%s seq %d: step scene %d not in the decoded script' % (tag, st['seq'], sd['scene']))
            for it in st['interactions']:
                w = '%s seq %d %s' % (tag, st['seq'], it['actorName'])
                need(bool(by_object.get(it['actorId'])), '%s: actor %d has no Level row (no placement)' % (w, it['actorId']))
                need(it['actorId'] in sheet_actors and it['actorId'] in lua_actors, '%s: actor %d not an ACTOR define' % (w, it['actorId']))
                e = enpc.get(it['actorId'])
                need(e is not None and e['Singular'] == it['actorName'] == lua_actors.get(it['actorId']), '%s: actor name != ENpcResident' % w)
                plan = [p['scene'] for p in it['playPlan']]
                need(plan and plan[0] == it['headScene'], '%s: playPlan does not start at headScene' % w)
                for i, p in enumerate(it['playPlan']):
                    need(p['scene'] in raw, '%s: scene %d not in the decoded script' % (w, p['scene']))
                    need(p['playAfter'] == (None if i == 0 else plan[i - 1]), '%s: playAfter of scene %d' % (w, p['scene']))
                    need(i == 0 or (p['when'] or {}).get('op') in ('any', '==', '!='), '%s: unknown when op' % w)
                if not all(p in raw for p in plan):
                    continue
                used |= set(plan)
                m = smap_by.get((st['seq'], it['actorId']))
                if need(m is not None, '%s: no scene-map interaction' % w):
                    need([s['scene'] for s in m['scenes']] == plan and [p['scene'] for p in m['playPlan']] == plan and m['headScene'] == it['headScene']
                         and m['confidence'] == it['confidence'] and m['completesStep'] == it['completesStep'], '%s: quest object and scene map disagree' % w)
                need(it['confidence'] not in ('order-dp', 'none'), '%s: still bound by order alone (%s)' % (w, it['confidence']))
                head = raw[plan[0]]
                kinds = {s['kind'] for sc in plan for s in raw[sc]['steps']}
                define = next((k for k, v in lua['defines'].items() if k.startswith('ACTOR') and isinstance(v, dict) and v.get('value') == it['actorId']), None)
                if trig is not None and (st['seq'], it['actorId']) in changed:
                    want = sorted({t['scene'] for t in trig if t['hook'] == 'onTalk' and t['seq'] == st['seq'] and (t['actor'] or '').upper() == define})
                    need(want == [plan[0]], '%s: head %d != SapphireServer onTalk %s seq %d -> %s' % (w, plan[0], define, st['seq'], want))
                    for a, b in zip(plan, plan[1:]):
                        need(chain.get(a) == [b], '%s: chain %d -> %d != SapphireServer chain %s' % (w, a, b, chain.get(a)))
                if it['confidence'] == 'reference':
                    need(trig is not None and (st['seq'], it['actorId']) in changed, '%s: reference binding without a SapphireServer script' % w)
                    need('quest_reward' in {s['kind'] for s in raw[plan[-1]]['steps']} or st['seq'] != 255, '%s: report chain does not end in QuestReward' % w)
                if it['confidence'] in ('join', 'order-exact') or (it['confidence'] == 'structure' and not (
                        {s['kind'] for s in head['steps']} & {'quest_offer', 'quest_reward'})):
                    k = first_speaker(head)
                    n, why = speakers.get(k, (None, 'no speaker'))
                    need(n == it['actorName'], '%s: head scene %d speaker %s resolves to %r (%s)' % (w, plan[0], k, n, why))
                    notes.append('%s: head %d speaker %s = %s (%s)' % (w, plan[0], k, n, why))
                if it['confidence'] == 'structure':
                    need(('quest_offer' in kinds) if st['seq'] == 0 and it['trigger'] == 'talk-issuer' else ('quest_reward' in kinds),
                         '%s: structure binding without QuestOffer / QuestReward scene' % w)
                need('yes_no_battle' not in kinds and 'NpcTrade' not in {s.get('method') for sc in plan for s in raw[sc]['steps']},
                     '%s: plays a quest-battle prompt or NpcTrade (not a served capability of this lane)' % w)
                for sc in plan:
                    for c in [a['define'] for s in raw[sc]['steps'] if s['kind'] == 'cutscene' for a in s.get('args') or [] if isinstance(a, dict) and 'define' in a]:
                        sheet_cut = next((row['QuestParams[%d].ScriptArg' % i] for i in range(50) if row.get('QuestParams[%d].ScriptInstruction' % i) == c), None)
                        need(sheet_cut is not None and sheet_cut == lua['defines'][c].get('value'), '%s: cutscene %s not in the Quest row' % (w, c))
                        need('cutscene' in q['capabilities'], '%s: plays a cutscene without capability cutscene' % w)
        for n, sc in raw.items():
            listed = {u['scene']: u['role'] for u in smap['unusedScenes']}
            need(n in used or n in listed, '%s: script scene %d neither used nor listed unused' % (tag, n))
            need(not (n in used and n in listed), '%s: scene %d both used and listed unused' % (tag, n))
        # ---- chain
        for name, route in routes.items():
            if qid in route:
                i = route.index(qid)
                need(i > 0 and [route[i - 1]] == q['requirements']['previous'], '%s: previous is not the preceding quest of route %s' % (tag, name))
        need(qid in suffix and suffix.index(qid) + 1 == r['station'] == q['e27c']['station'], '%s: station number != convergence position' % tag)
        # ---- capabilities / registration
        need(set(q['capabilities']) <= caps, '%s: capabilities %s not all served (%s)' % (tag, q['capabilities'], sorted(caps)))
        need(qid not in playable, '%s: already in playable.json' % tag)
        need(q['sceneMapFile'] == r['sceneMapFile'] == 'e27-c/scenes/%d.json' % qid, '%s: sceneMapFile' % tag)
        need(not q.get('gates'), '%s: open gates %s' % (tag, q.get('gates')))
    return errs, notes


if __name__ == '__main__':
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(QDIR, 'e27-c')
    errs, notes = check(d)
    for n in notes:
        print('  ok', n)
    for e in errs:
        print('FAIL', e)
    print('check_e27c: %d failure(s), %d quest(s)' % (len(errs), len(jload(os.path.join(d, 'register.json'))['quests'])))
    sys.exit(1 if errs else 0)
