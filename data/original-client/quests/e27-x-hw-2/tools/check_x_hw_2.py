"""e27 lane x-hw-2 checker: validates data/original-client/quests/e27-x-hw-2/ against the local TC sheets (read-only; engineering check, never client behaviour).
Sheets are re-read through tools/story/_msq_schema.py (as tools/story/build_msq.py does); data/story/** is used only for the decoded script and the
per-quest listener / content facts, and every name, id, level, previous quest, NPC, Level row, position, reward and text row is compared with the sheets.

  slice      order (ScenarioTree.Column6, Column0, id) of the Expansion-1 main quests, slice 2 of 4 = ordered[35:70] for N=138 (sizes 35,35,34,34), neighbours, station numbers
  inventory  Quest sheet: Name / Id / ClassJobLevel / PreviousQuest / join verbatim; issuer + receiver names (ENpcResident / EObjName)
  open       no definition file, not in playable.json, blocker kinds equal the recomputed ones (capability / territory / reward / scene-dispatch / placement)
  quests     LoadCore keys, sheet agreement, NPC + Level rows, listener membership, ToDo + journal text, scene ids, scene map == definition, step types limited
             to accept/talk/deliver-item/report, capabilities within FrontServedCapabilities, hook-chain dispatch re-solved, npcs rows, chain / needsTestGrant
  territory  rows equal the sheet (bg name, PlaceName, ExVersion); served flag == data/original-client/npcs/<t>.json exists
  inert      nothing under src/ or work/original-client-run/ names the folder
Usage: python -I -B -X utf8 check_x_hw_2.py --defs <e27-x-hw-2 dir> --repo-root <repo> [--merged] [--selftest]
Exit 0 = no error."""
import argparse
import json
import math
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import xhw2_common as X   # noqa: E402

SERVED_STEP_TYPES = {'accept', 'talk', 'deliver-item', 'report'}
LOADCORE_QUEST_KEYS = ['questId', 'name', 'level', 'requirements', 'issuer', 'receiver', 'steps', 'rewards']
LOADCORE_REQ_KEYS = ['categoryName', 'previous', 'previousJoin']
LOADCORE_STEP_KEYS = ['seq', 'type', 'targetEnpc', 'kills', 'interactions', 'todos', 'scenes', 'targetEobj']
LOADCORE_REWARD_KEYS = ['gil', 'expFactor', 'items', 'optionalItems']
FRONT_KEYS = ['capabilities', 'sceneMapFile', 'nativeId', 'needsTestGrant', 'prerequisitesInList']
SPECIAL_REWARD_KEYS = ['CurrencyReward', 'InstanceContentUnlock', 'EmoteReward', 'ActionReward', 'SystemReward[0]', 'SystemReward[1]', 'GCTypeReward']


def todo_levels(row):
    return [row['TodoParams[%d].ToDoLocation[%d]' % (i, j)] for i in range(24) for j in range(8) if row.get('TodoParams[%d].ToDoLocation[%d]' % (i, j))]


def check(defs_dir, repo, merged=False, sheets=None):
    errors = []
    E = errors.append
    defs_dir, repo = Path(defs_dir), Path(repo)
    reg = X.jload(defs_dir / 'register.json')
    S = sheets or X.Sheets(repo)
    served_caps = X.served_capabilities(repo)
    served_terr = X.served_territories(repo)
    listed = {q['questId'] for q in X.jload(repo / 'data/original-client/quests/playable.json')['quests']}
    if sorted(reg.get('servedCapabilities', [])) != sorted(served_caps):
        E('servedCapabilities %r != ClientQuests.cs FrontServedCapabilities %r' % (reg.get('servedCapabilities'), sorted(served_caps)))
    if sorted(reg.get('servedTerritories', [])) != sorted(served_terr):
        E('servedTerritories differ from data/original-client/npcs/*.json')
    # ---- slice
    ids, (lo, hi), msq, tree = X.order_and_slice(S, repo)
    sl = reg['slice']
    if sl['total'] != len(ids) or sl['range0'] != [lo, hi] or sl['parts'] != 4 or sl['slice'] != 2:
        E('slice header %r != recomputed total %d range [%d,%d]' % (sl, len(ids), lo, hi))
    if (lo, hi) != (len(ids) // 4 + (1 if len(ids) % 4 > 0 else 0), len(ids) // 4 + (1 if len(ids) % 4 > 0 else 0) + len(ids) // 4 + (1 if len(ids) % 4 > 1 else 0)):
        E('slice 2 must be ordered[35:70] (sizes 35,35,34,34 for N=138)')
    want = ids[lo:hi]
    inv = reg['inventory']
    if [r['questId'] for r in inv] != want:
        E('inventory ids/order != recomputed slice %s' % want)
    if [r['station'] for r in inv] != list(range(lo + 1, hi + 1)):
        E('inventory stations are not %d..%d' % (lo + 1, hi))
    qrows = S.read('Quest', rows=set(want) | {ids[lo - 1], ids[hi]})
    for k, qid, st in (('previousInOrder', ids[lo - 1], lo), ('nextInOrder', ids[hi], hi + 1)):
        if sl[k] != {'station': st, 'id': qid, 'name': qrows[qid]['Name']}:
            E('%s %r != sheet' % (k, sl[k]))
    for qid in want:
        if tree[qid]['Column6'] != next(r['orderKey'] for r in inv if r['questId'] == qid):
            E('%d: orderKey differs from ScenarioTree' % qid)
    keys = [tree[q_]['Column6'] for q_ in want]
    if keys != sorted(keys):
        E('slice is not in ScenarioTree order')
    reg_ids = [r['questId'] for r in reg['quests']]
    open_ids = [o['questId'] for o in reg['open']]
    if sorted(reg_ids + open_ids) != sorted(want) or set(reg_ids) & set(open_ids):
        E('quests + open != slice (or they overlap)')
    # ---- sheets for inventory rows
    lvl_ids = set()
    for qid in want:
        r = qrows[qid]
        lvl_ids |= {r['IssuerLocation']} | set(todo_levels(r))
        if msq[qid]['target'].get('placement'):
            lvl_ids.add(msq[qid]['target']['placement']['levelId'])
    lvl_ids.discard(0)
    lv = S.read('Level', rows=lvl_ids)
    npc_ids = {qrows[q_]['IssuerStart'] for q_ in want} | {qrows[q_]['TargetEnd'] for q_ in want}
    enpc = S.read('ENpcResident', rows={i for i in npc_ids if i < 2000000}, want={'Singular', 'Title'})
    eobjn = S.read('EObjName', rows={i for i in npc_ids if i >= 2000000}, schema=False, want={'Column0'})

    def who(i):
        return enpc[i]['Singular'] if i in enpc else ('EObj ' + eobjn.get(i, {}).get('Column0', '?'))
    for r in inv:
        qid, row = r['questId'], qrows[r['questId']]
        if row['Name'] != r['name'] or row['Id'] != r['nativeId']:
            E('%d: name/nativeId not verbatim from the Quest sheet (%r)' % (qid, row['Name']))
        if r['level'] != row['ClassJobLevel[0]']:
            E('%d: level %r != %r' % (qid, r['level'], row['ClassJobLevel[0]']))
        prev = [row['PreviousQuest[%d]' % i] for i in range(3) if row['PreviousQuest[%d]' % i]]
        if r['previous'] != prev or (prev and r['previousJoin'] != {1: 'all', 2: 'any'}.get(row['PreviousQuestJoin'])):
            E('%d: previous/join != sheet %r' % (qid, prev))
        if (r['issuer']['id'], r['issuer']['name']) != (row['IssuerStart'], who(row['IssuerStart'])) or (r['receiver']['id'], r['receiver']['name']) != (row['TargetEnd'], who(row['TargetEnd'])):
            E('%d: issuer/receiver != Quest sheet + ENpcResident/EObjName' % qid)
        if r['issuer']['territory'] != lv[row['IssuerLocation']]['Territory']:
            E('%d: issuer territory != Level row %d' % (qid, row['IssuerLocation']))
        rows_ = {row['IssuerLocation']} | set(todo_levels(row))
        if msq[qid]['target'].get('placement'):
            rows_.add(msq[qid]['target']['placement']['levelId'])
        rows_.discard(0)
        terr = sorted({lv[x]['Territory'] for x in rows_})
        if r['territories'] != terr or r['unservedTerritories'] != [t for t in terr if t not in served_terr]:
            E('%d: territories %r != Level rows %r' % (qid, r['territories'], terr))
        if r['inPlayable'] != (qid in listed) and not merged:
            E('%d: inPlayable flag stale' % qid)
        # recompute blockers
        story = X.jload(repo / ('data/story/scenes/%d.json' % qid))
        req, closed = X.quest_capabilities(msq[qid], story)
        if r['capabilities'] != req or r['closedCapabilities'] != closed:
            E('%d: capabilities differ from recomputation' % qid)
        if set(closed) & served_caps:
            E('%d: a closed capability is in FrontServedCapabilities' % qid)
        if set(req) - served_caps:
            E('%d: required capability %r not served but not listed as closed' % (qid, set(req) - served_caps))
        kinds = [b['kind'] for b in r['blockers']]
        want_k = ['capability'] * len(closed) + (['territory'] if r['unservedTerritories'] else []) + (['reward'] if [k for k in SPECIAL_REWARD_KEYS if row.get(k)] else [])
        got_early = [k for k in kinds if k in ('capability', 'territory', 'reward')]
        if got_early != want_k:
            E('%d: blockers %r != recomputed %r' % (qid, got_early, want_k))
        if (r['status'] == 'REGISTERED') != (qid in reg_ids):
            E('%d: status vs quests[] mismatch' % qid)
        if r['status'] == 'OPEN' and not r['blockers']:
            E('%d: OPEN without blocker' % qid)
        if ('quest-battle' in req) != ('quest-battle-review' in kinds):
            E('%d: per-quest battle review drift' % qid)
        if (r['status'] == 'REGISTERED') != (qid == 67531):
            E('%d: candidate set drift' % qid)
        if not want_k and 'quest-battle' not in req:
            solved, why = X.solve_dispatch(story, row['IssuerStart'])
            if solved is None and 'scene-dispatch' not in kinds:
                E('%d: dispatch cannot be solved (%s) but no scene-dispatch blocker' % (qid, why))
            if solved is not None and 'scene-dispatch' in kinds:
                E('%d: scene-dispatch blocker but the dispatch solves' % qid)
            if solved is not None:
                bad = X.placement_gate(repo, qid, msq[qid], {row['IssuerStart'], row['TargetEnd']} | {p[2] for p in solved['pairs']})
                if not bad and qid != 67531 and 'candidate-review' not in kinds:
                    E('%d: missing review hold' % qid)
                if bool(bad) != ('placement' in kinds):
                    E('%d: placement blocker flag differs from the npcs rows (%s)' % (qid, bad))
    for o in reg['open']:
        qid = o['questId']
        if (defs_dir / ('%d.json' % qid)).exists() or (defs_dir / 'scenes' / ('%d.json' % qid)).exists():
            E('OPEN quest %d has a definition file' % qid)
        if qid in listed and not merged:
            E('OPEN quest %d is in playable.json' % qid)
        if o['name'] != qrows[qid]['Name']:
            E('OPEN quest %d name != sheet' % qid)
        r = next(x for x in inv if x['questId'] == qid)
        if o['kind'] != r['blockers'][0]['kind']:
            E('OPEN quest %d kind %r != first blocker %r' % (qid, o['kind'], r['blockers'][0]['kind']))
    # ---- territories
    tt = S.read('TerritoryType', rows={t['territoryType'] for t in reg['territories']})
    pn = S.read('PlaceName', rows={v['PlaceName'] for v in tt.values()}, schema=False, want={'Column0'})
    need = {t for r in inv for t in r['territories']} | {d['territoryId'] for r in inv for d in r['duties']} | {t for r in inv for b in r['questBattles'] for t in b['territoryIds']}
    if {t['territoryType'] for t in reg['territories']} != need:
        E('territories table != union over the slice')
    for t in reg['territories']:
        row = tt.get(t['territoryType'])
        if row is None or row['Name'] != t['bg'] or pn.get(row['PlaceName'], {}).get('Column0') != t['placeName'] or row['ExVersion'] != t['exVersion']:
            E('territory %d: row != TerritoryType/PlaceName sheet' % t['territoryType'])
        if t['served'] != (t['territoryType'] in served_terr):
            E('territory %d: served flag != npcs file presence' % t['territoryType'])
    # ---- registered
    for r in reg['quests']:
        check_quest(defs_dir, repo, S, r, reg, listed, served_caps, served_terr, msq, merged, E)
    # ---- inert
    if not merged:
        for base in ('src', 'work/original-client-run'):
            for p in (repo / base).rglob('*'):
                if p.suffix in ('.cs', '.py') and p.is_file() and X.FOLDER in p.read_text(encoding='utf-8', errors='ignore'):
                    E('inert violated: %s names %s' % (p, X.FOLDER))
    return errors


def check_quest(defs_dir, repo, S, r, reg, listed, served_caps, served_terr, msq, merged, E):
    qid = r['questId']
    q = X.jload(defs_dir / r['definition'])
    smap = X.jload(defs_dir / r['sceneMap'])
    story = X.jload(repo / ('data/story/scenes/%d.json' % qid))
    row = S.read('Quest', rows={qid})[qid]
    for k in LOADCORE_QUEST_KEYS + FRONT_KEYS:
        if k not in q:
            E('%d: missing key %s' % (qid, k))
    for k in LOADCORE_REQ_KEYS:
        if k not in q['requirements']:
            E('%d: missing requirements.%s' % (qid, k))
    for k in LOADCORE_REWARD_KEYS:
        if k not in q['rewards']:
            E('%d: missing rewards.%s' % (qid, k))
    for st in q['steps']:
        for k in LOADCORE_STEP_KEYS:
            if k not in st:
                E('%d seq %s: missing step key %s' % (qid, st.get('seq'), k))
    if q['name'] != row['Name'] or q['nativeId'] != row['Id'] or q['level'] != row['ClassJobLevel[0]']:
        E('%d: name/nativeId/level != Quest sheet' % qid)
    prev = [row['PreviousQuest[%d]' % i] for i in range(3) if row['PreviousQuest[%d]' % i]]
    if q['requirements']['previous'] != prev or r['previous'] != prev:
        E('%d: previous != sheet %r' % (qid, prev))
    if q['requirements']['previousJoin'] != {1: 'all', 2: 'any'}.get(row['PreviousQuestJoin']):
        E('%d: previousJoin != sheet' % qid)
    cjc = S.read('ClassJobCategory', rows={row['ClassJobCategory0']}, schema=False, want={'Column0'})[row['ClassJobCategory0']]['Column0']
    if q['requirements']['categoryName'] != cjc:
        E('%d: categoryName != ClassJobCategory' % qid)
    # rewards
    def slots(k, c):
        out, i = [], 0
        while '%s[%d]' % (k, i) in row:
            if row['%s[%d]' % (k, i)]:
                out.append((row['%s[%d]' % (k, i)], row.get('%s[%d]' % (c, i), 0)))
            i += 1
        return out
    rw = q['rewards']
    if rw['gil'] != row['GilReward'] or rw['expFactor'] != row['ExpFactor']:
        E('%d: gil/expFactor != sheet' % qid)
    if [(i['itemId'], i['count']) for i in rw['items']] != slots('Reward', 'ItemCountReward') or \
            [(i['itemId'], i['count']) for i in rw['optionalItems']] != slots('OptionalItemReward', 'OptionalItemCountReward'):
        E('%d: reward items != sheet' % qid)
    for k in SPECIAL_REWARD_KEYS:
        if row.get(k):
            E('%d: special reward column %s is set (not representable here)' % (qid, k))
    names = S.read('Item', rows={i['itemId'] for i in rw['items'] + rw['optionalItems']}, schema=False, want={'Column9'}) if rw['items'] + rw['optionalItems'] else {}
    for i in rw['items'] + rw['optionalItems']:
        if names.get(i['itemId'], {}).get('Column9') != i['name']:
            E('%d: item %d name != Item sheet' % (qid, i['itemId']))
    # npc / level rows
    people = [('issuer', q['issuer']), ('receiver', q['receiver'])] + [('seq %d target' % st['seq'], n) for st in q['steps'] for n in st['targetEnpc']]
    actor_ids = {it['actorId'] for st in q['steps'] for it in st['interactions']}
    enpc = S.read('ENpcResident', rows={n['enpcBaseId'] for _, n in people} | actor_ids, want={'Singular', 'Title'})
    lv = S.read('Level', rows={n['levelRow'] for _, n in people})
    for where, n in people:
        e = enpc.get(n['enpcBaseId'])
        if e is None or e['Singular'] != n['name']:
            E('%d %s: NPC %d name %r != ENpcResident %r' % (qid, where, n['enpcBaseId'], n['name'], e and e['Singular']))
        l_ = lv.get(n['levelRow'])
        if l_ is None or l_['Object'] != n['enpcBaseId'] or l_['Territory'] != n['territoryId']:
            E('%d %s: Level row %r Object/Territory mismatch' % (qid, where, n['levelRow']))
        elif math.dist([l_['X'], l_['Y'], l_['Z']], n['position']) > 0.01:
            E('%d %s: position != Level row' % (qid, where))
        if n['territoryId'] not in served_terr:
            E('%d %s: territory %d is not served' % (qid, where, n['territoryId']))
    if q['issuer']['enpcBaseId'] != row['IssuerStart'] or q['issuer']['levelRow'] != row['IssuerLocation'] or q['receiver']['enpcBaseId'] != row['TargetEnd']:
        E('%d: issuer/receiver != Quest.IssuerStart/IssuerLocation/TargetEnd' % qid)
    for st in q['steps']:
        for it in st['interactions']:
            e = enpc.get(it['actorId'])
            if e is None or e['Singular'] != it['actorName']:
                E('%d seq %d: actor %d name != ENpcResident' % (qid, st['seq'], it['actorId']))
    # listeners
    lis = {}
    for i in range(64):
        who_ = row.get('QuestListenerParams[%d].Listener' % i)
        if who_:
            lis.setdefault(row['QuestListenerParams[%d].ActorSpawnSeq' % i], set()).add(who_)
    for st in q['steps']:
        if st['seq'] and any(n['enpcBaseId'] not in lis.get(st['seq'], set()) for n in st['targetEnpc']):
            E('%d seq %d: a target is not a listener of that sequence' % (qid, st['seq']))
        if st['type'] not in SERVED_STEP_TYPES:
            E('%d seq %d: step type %r is not served' % (qid, st['seq'], st['type']))
        if st['kills'] or st['targetEobj'] or st['areaRows']:
            E('%d seq %d: kills / EObj / area rows present' % (qid, st['seq']))
    # text
    text = S.text(row['Id'])
    pre = 'TEXT_%s_' % row['Id'].upper()
    seq_texts = {v for k, v in text.items() if k.startswith(pre + 'SEQ_')}
    for st in q['steps']:
        for t in st['todos']:
            if text.get('%sTODO_%02d' % (pre, t['index'])) != t['text']:
                E('%d seq %d: ToDo text != sheet' % (qid, st['seq']))
        if st.get('journalText') not in seq_texts:
            E('%d seq %d: journalText is not a SEQ_ row' % (qid, st['seq']))
    # capabilities
    caps = set(q['capabilities'])
    if caps - served_caps:
        E('%d: capabilities %r outside FrontServedCapabilities' % (qid, caps - served_caps))
    if sorted(caps) != X.quest_capabilities(msq[qid], story)[0] or X.quest_capabilities(msq[qid], story)[1]:
        E('%d: capabilities != recomputation (or a closed capability exists)' % qid)
    if q['questBattles'] or q['instances'] or q['gates']:
        E('%d: questBattles/instances/gates must be empty' % qid)
    # scene dispatch re-solved
    solved, why = X.solve_dispatch(story, row['IssuerStart'])
    if solved is None:
        E('%d: dispatch no longer solves: %s' % (qid, why))
        return
    story_scenes = {s['scene'] for s in story['scenes']}
    want_pairs = {(p[0], p[2]): p[3] for p in solved['pairs']}
    got_pairs = {(st['seq'], it['actorId']): it['headScene'] for st in q['steps'] if st['seq'] for it in st['interactions']}
    if want_pairs != got_pairs:
        E('%d: interactions %r != solved hook chain %r' % (qid, got_pairs, want_pairs))
    for st in q['steps']:
        for it in st['interactions']:
            for pp in [{'scene': it['headScene']}] + it['playPlan']:
                if pp['scene'] not in story_scenes:
                    E('%d: scene %r not in the decoded script' % (qid, pp['scene']))
            if it['handsOverItems'] and it['playPlan'][1]['scene'] != solved['cont'].get(it['headScene']):
                E('%d: hand-over continuation scene mismatch' % qid)
            m = next((x for x in smap['interactions'] if x['sequence'] == st['seq'] and x['actor']['id'] == it['actorId']), None)
            if m is None or m['headScene'] != it['headScene'] or [p['scene'] for p in m['playPlan']] != [p['scene'] for p in it['playPlan']] \
                    or bool(m['completesStep']) != bool(it['completesStep']) or m['confidence'] != it['confidence']:
                E('%d seq %d actor %d: step interaction and scene map disagree' % (qid, st['seq'], it['actorId']))
        if st['seq']:
            tg = {n['enpcBaseId'] for n in st['targetEnpc']}
            comp = [i for i in st['interactions'] if i['completesStep']]
            if not comp or not all(i['actorId'] in tg for i in comp):
                E('%d seq %d: completing interaction missing / not a target' % (qid, st['seq']))
            elif [s['scene'] for s in st['scenes']] != [p['scene'] for p in comp[0]['playPlan']]:
                E('%d seq %d: step scenes != completing interaction play plan' % (qid, st['seq']))
    if {(st['seq'], it['actorId']) for st in q['steps'] for it in st['interactions']} != {(m['sequence'], m['actor']['id']) for m in smap['interactions']}:
        E('%d: interaction sets differ between definition and scene map' % qid)
    if smap['questId'] != qid or smap['name'] != row['Name']:
        E('%d: scene map identity mismatch' % qid)
    # chain
    need = [p for p in prev if p not in listed]
    if sorted(q['needsTestGrant']) != sorted(need) or sorted(r['needsTestGrant']) != sorted(need):
        E('%d: needsTestGrant %r != previous quests missing from playable.json %r' % (qid, q['needsTestGrant'], need))
    if q['prerequisitesInList'] != (not need):
        E('%d: prerequisitesInList disagrees' % qid)
    if qid in listed and not merged:
        E('%d: already in playable.json' % qid)


def selftest(defs_dir, repo):
    """Mutate a copy and require the checker to notice: renamed quest, wrong blocker kind, wrong scene id, wrong territory flag."""
    bad = 0
    muts = {
        'rename': lambda reg, tmp: reg['inventory'][0].__setitem__('name', reg['inventory'][0]['name'] + 'X'),
        'blocker': lambda reg, tmp: reg['open'][0].__setitem__('kind', 'scene-dispatch' if reg['open'][0]['kind'] != 'scene-dispatch' else 'capability'),
        'served': lambda reg, tmp: reg['territories'][0].__setitem__('served', not reg['territories'][0]['served']),
        'scene': lambda reg, tmp: _mut_scene(tmp, reg),
    }
    for name, fn in muts.items():
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t) / X.FOLDER
            shutil.copytree(defs_dir, tmp, ignore=shutil.ignore_patterns('tools', '__pycache__'))
            reg = X.jload(tmp / 'register.json')
            fn(reg, tmp)
            with open(tmp / 'register.json', 'w', encoding='utf-8', newline='\n') as f:
                json.dump(reg, f, ensure_ascii=False, indent=1)
            errs = check(tmp, repo, merged=True)
            if not errs:
                print('SELFTEST FAIL: mutation %s was not detected' % name)
                bad += 1
            else:
                print('selftest ok: %s -> %d error(s)' % (name, len(errs)))
    return bad


def _mut_scene(tmp, reg):
    if not reg['quests']:
        return
    p = tmp / reg['quests'][0]['definition']
    d = X.jload(p)
    d['steps'][1]['interactions'][0]['headScene'] += 1
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--defs', required=True)
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--merged', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    errs = check(a.defs, a.repo_root, merged=a.merged)
    for e in errs:
        print('ERROR', e)
    reg = X.jload(Path(a.defs) / 'register.json')
    print('%d registered, %d open, %d inventory rows, %d errors' % (len(reg['quests']), len(reg['open']), len(reg['inventory']), len(errs)))
    bad = selftest(a.defs, a.repo_root) if a.selftest else 0
    sys.exit(1 if errs or bad else 0)


if __name__ == '__main__':
    main()
