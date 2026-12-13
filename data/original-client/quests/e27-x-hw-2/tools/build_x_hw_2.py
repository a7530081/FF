"""e27 lane x-hw-2: build data/original-client/quests/e27-x-hw-2/ (Heavensward main story 3.0-3.56, slice 2 of 4). Read-only on the repo,
writes only below --out (a folder that receives data/original-client/quests/e27-x-hw-2/).
Usage: python -I -B -X utf8 build_x_hw_2.py --repo-root <repo> --out <dir> [--md <inventory.md>]
Engineering data only: nothing here was played in the original client."""
import argparse
import glob
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import xhw2_common as X   # noqa: E402

LANE = X.FOLDER
SPECIAL_REWARD_KEYS = ['CurrencyReward', 'InstanceContentUnlock', 'EmoteReward', 'ActionReward', 'SystemReward[0]', 'SystemReward[1]', 'GCTypeReward']


def jdump(obj, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def todo_levels(row):
    out = []
    for i in range(24):
        for j in range(8):
            v = row.get('TodoParams[%d].ToDoLocation[%d]' % (i, j))
            if v:
                out.append(v)
    return out


def listener_index(row, seq, actor):
    for i in range(64):
        if row.get('QuestListenerParams[%d].Listener' % i) == actor and row.get('QuestListenerParams[%d].ActorSpawnSeq' % i) == seq:
            return i
    return None


def placement(enpc, lv, base, level_row):
    l_ = lv[level_row]
    assert l_['Object'] == base, (base, level_row)
    return {'enpcBaseId': base, 'name': enpc[base]['Singular'], 'territoryId': l_['Territory'], 'levelRow': level_row,
            'position': [round(l_['X'], 3), round(l_['Y'], 3), round(l_['Z'], 3)], 'evidence': 'client-sheet'}


def returns_of(sc):
    return [{'cond': s.get('condition'), 'args': json.dumps(s.get('args'), ensure_ascii=False)} for s in sc['steps'] if s['kind'] == 'return']


def scene_entry(sc, role, info):
    kinds = [s['kind'] for s in sc['steps']]
    methods = [s.get('method') for s in sc['steps'] if s['kind'] == 'fade']
    keys = []
    for s in sc['steps']:
        k = s.get('speakerKey')
        if s['kind'] == 'talk' and k:
            k = re.sub(r'_\d+$', '', k)
            if k not in keys:
                keys.append(k)
    cuts = [c for s in sc['steps'] if s['kind'] == 'cutscene' for c in s.get('cutsceneIds', [])]
    return {'scene': sc['scene'], 'role': role, 'returns': returns_of(sc), 'isCutscene': 'cutscene' in kinds, 'cutscenes': cuts,
            'fadeOutWithoutFadeIn': 'FadeOut' in methods and 'FadeIn' not in methods, 'hasFade': bool(methods),
            'handsOverItems': 'trade' in kinds, 'startsQuestBattle': None, 'speakers': keys,
            'talkLines': sum(1 for k in kinds if k == 'talk'), 'offer': info['offer'], 'accepted': info['accepted'],
            'reward': info['reward'], 'completed': 'quest_completed' in kinds,
            'empty': not any(k in ('talk', 'cutscene', 'trade', 'yes_no') for k in kinds)}


def event_item_vars(story):
    out = []
    for st in (story['hooks'].get('GetEventItems') or {}).get('steps', []):
        c = st.get('condition') or ''
        m = re.search(r'== SEQ_(\d+)', c)
        a = st.get('args') or []
        if not m or len(a) < 2 or not isinstance(a[0], dict) or 'define' not in a[0]:
            continue
        v = re.search(r'Get(Quest\w+)\(', a[1].get('expr', '')) if isinstance(a[1], dict) else None
        if not v:
            continue
        out.append({'sequence': int(m.group(1)), 'items': [{'define': a[0]['define'], 'eventItemId': story['defines'][a[0]['define']]['value'],
                                                           'var': v.group(1).replace('Quest', '')}], 'label': 'client-lua-static'})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--md')
    a = ap.parse_args()
    repo = Path(a.repo_root)
    S = X.Sheets(repo)
    ids, (lo, hi), msq, tree = X.order_and_slice(S, repo)
    slice_ids = ids[lo:hi]
    served_terr = X.served_territories(repo)
    served_caps = X.served_capabilities(repo)
    playable = X.jload(repo / 'data/original-client/quests/playable.json')
    listed = {q['questId'] for q in playable['quests']}
    qrows = S.read('Quest', rows=set(slice_ids) | {ids[lo - 1], ids[hi]})
    lvl_ids = set()
    for qid in slice_ids:
        r = qrows[qid]
        lvl_ids |= {r['IssuerLocation']} | set(todo_levels(r))
        t = msq[qid]['target']
        if t.get('placement'):
            lvl_ids.add(t['placement']['levelId'])
    lvl_ids.discard(0)
    lv = S.read('Level', rows=lvl_ids)
    npc_ids = set()
    for qid in slice_ids:
        r = qrows[qid]
        npc_ids |= {r['IssuerStart'], r['TargetEnd']}
        for sq in msq[qid]['objectives']['sequences']:
            npc_ids |= {l['id'] for l in sq['listeners'] if l['kind'] == 'ENpcResident'}
        story = X.jload(repo / ('data/story/scenes/%d.json' % qid))
        npc_ids |= {v['value'] for k, v in story['defines'].items() if k.startswith('ACTOR') and isinstance(v, dict) and v.get('value')}
    enpc = S.read('ENpcResident', rows={i for i in npc_ids if i < 2000000}, want={'Singular', 'Title'})
    eobjn = S.read('EObjName', rows={i for i in npc_ids if i >= 2000000}, schema=False, want={'Column0'})

    def who(i):
        return enpc[i]['Singular'] if i in enpc else ('EObj ' + eobjn.get(i, {}).get('Column0', '?'))
    qterr, terr_all = {}, set()
    for qid in slice_ids:
        r = qrows[qid]
        rows_ = {r['IssuerLocation']} | set(todo_levels(r))
        t = msq[qid]['target']
        if t.get('placement'):
            rows_.add(t['placement']['levelId'])
        rows_.discard(0)
        qterr[qid] = sorted({lv[x]['Territory'] for x in rows_ if x in lv})
        terr_all |= set(qterr[qid])
        cont = msq[qid]['content']
        terr_all |= {c['territoryId'] for c in cont['instanceContent']}
        for b in cont['questBattles']:
            terr_all |= set(b['territoryIds'])
    tt = S.read('TerritoryType', rows=terr_all)
    pn = S.read('PlaceName', rows={v['PlaceName'] for v in tt.values()}, schema=False, want={'Column0'})
    cjc = S.read('ClassJobCategory', schema=False, want={'Column0'})
    duty_idx = {d['cfc'] for d in X.jload(repo / 'data/original-client/duties/index.json')['duties']}
    qb_files = {int(os.path.basename(f)[:-5]) for f in glob.glob(str(repo / 'data/original-client/quest-battles/*.json')) if os.path.basename(f)[:-5].isdigit()}

    def tname(t):
        r = tt.get(t)
        return pn.get(r['PlaceName'], {}).get('Column0', '') if r else ''

    inventory, quests, openq = [], [], []
    for n, qid in enumerate(slice_ids):
        q, row = msq[qid], qrows[qid]
        story = X.jload(repo / ('data/story/scenes/%d.json' % qid))
        req, closed = X.quest_capabilities(q, story)
        kinds = X.seq_kinds(q)
        station = lo + n + 1
        prev = [row['PreviousQuest[%d]' % i] for i in range(3) if row['PreviousQuest[%d]' % i]]
        unserved = [t for t in qterr[qid] if t not in served_terr]
        duties = [{'cfc': c['cfcId'], 'instanceContentId': c['instanceContentId'], 'name': c['name'], 'territoryId': c['territoryId'],
                   'contentType': c['contentType'], 'levelRequired': c['levelRequired'], 'dataFile': c['cfcId'] in duty_idx}
                  for c in q['content']['instanceContent']]
        qbs = [{'questBattleId': b['questBattleId'], 'territoryIds': b['territoryIds'], 'dataFile': b['questBattleId'] in qb_files}
               for b in q['content']['questBattles']]
        blockers = [{'kind': 'capability', 'detail': c} for c in closed]
        if 'quest-battle' in req:
            blockers.append({'kind': 'quest-battle-review', 'detail': 'OPEN: per-quest entry and completion not verified'})
        if unserved:
            blockers.append({'kind': 'territory', 'detail': unserved})
        special = [k for k in SPECIAL_REWARD_KEYS if row.get(k)]
        if special:
            blockers.append({'kind': 'reward', 'detail': special})
        solved = None
        if not blockers:
            solved, why = X.solve_dispatch(story, row['IssuerStart'])
            if solved is None:
                blockers.append({'kind': 'scene-dispatch', 'detail': why})
            else:
                actors = {row['IssuerStart'], row['TargetEnd']} | {p_[2] for p_ in solved['pairs']}
                bad = X.placement_gate(repo, qid, q, actors)
                if bad:
                    solved = None
                    blockers.append({'kind': 'placement', 'detail': 'no standing / quest-gated npcs row for %s' % bad})
        if solved and qid != 67531:
            blockers.append({'kind': 'candidate-review', 'detail': 'OPEN: new NPC coverage; independent scene and entry replay required'})
            solved = None
        inv = {'station': station, 'questId': qid, 'name': row['Name'], 'nativeId': row['Id'], 'level': row['ClassJobLevel[0]'],
               'orderKey': tree[qid]['Column6'], 'previous': prev, 'previousJoin': {1: 'all', 2: 'any'}.get(row['PreviousQuestJoin']),
               'issuer': {'id': row['IssuerStart'], 'name': who(row['IssuerStart']), 'territory': lv[row['IssuerLocation']]['Territory']},
               'receiver': {'id': row['TargetEnd'], 'name': who(row['TargetEnd'])},
               'targets': [{'seq': sq['seq'], 'names': [l['name'] for l in sq['listeners'] if l['kind'] == 'ENpcResident' and l['role'] == 'target']}
                           for sq in q['objectives']['sequences'] if sq['seq'] != 0],
               'territories': qterr[qid], 'unservedTerritories': unserved,
               'stepKinds': {str(k): v for k, v in sorted(kinds.items(), key=lambda kv: (kv[0] == 255, kv[0]))},
               'capabilities': req, 'closedCapabilities': closed, 'duties': duties, 'questBattles': qbs,
               'cutscenes': len(q['cutscenes']), 'enemyGroups': len(q['enemies']), 'inPlayable': qid in listed,
               'status': 'REGISTERED' if solved else 'OPEN', 'blockers': blockers}
        inventory.append(inv)
        if solved is None:
            kind = blockers[0]['kind'] if blockers else 'scene-dispatch'
            openq.append({'questId': qid, 'name': row['Name'], 'kind': kind,
                          'blocker': '; '.join('%s: %s' % (b['kind'], b['detail']) for b in blockers)})
            continue
        quests.append(register_quest(repo, a.out, S, qid, q, story, row, solved, station, enpc, lv, cjc, prev, listed))

    terr_rows = []
    for t in sorted(terr_all):
        r = tt.get(t, {})
        users = [qid for qid in slice_ids if t in qterr[qid]]
        duty_users = [qid for qid in slice_ids if any(c['territoryId'] == t for c in msq[qid]['content']['instanceContent'])
                      or any(t in b['territoryIds'] for b in msq[qid]['content']['questBattles'])]
        terr_rows.append({'territoryType': t, 'bg': r.get('Name'), 'placeName': tname(t), 'exVersion': r.get('ExVersion'), 'served': t in served_terr,
                          'levelRowQuests': users, 'contentQuests': duty_users})
    reg = {'schema': 'e27-x-hw-2-register/1', 'lane': 'x-hw-2', 'status': 'ENGINEERING DATA; nothing was played in the original client; inert until merged',
           'slice': {'expansion': 'ExVersion 1 蒼天伊修加爾德', 'total': len(ids), 'parts': X.SLICES, 'slice': X.SLICE_NO, 'range0': [lo, hi],
                     'rule': 'order = ScenarioTree.Column6, then Column0, then quest id; slice sizes = divmod(N,4) with the first N%4 slices one larger (N=138 -> 35,35,34,34): ordered[0:35], [35:70], [70:104], [104:138]',
                     'firstStation': lo + 1, 'lastStation': hi,
                     'previousInOrder': {'station': lo, 'id': ids[lo - 1], 'name': qrows[ids[lo - 1]]['Name']},
                     'nextInOrder': {'station': hi + 1, 'id': ids[hi], 'name': qrows[ids[hi]]['Name']}},
           'servedCapabilities': sorted(served_caps), 'servedTerritoriesBasis': 'data/original-client/npcs/<territory>.json exists; file coverage only. NpcTable.runtime_path gates expansion placements behind OF_E27_EXPANSION_NPCS=1 (default off)',
           'servedTerritories': sorted(served_terr), 'quests': quests, 'open': openq, 'installed': [i['questId'] for i in inventory if i['inPlayable']],
           'territories': terr_rows, 'inventory': inventory}
    jdump(reg, os.path.join(a.out, 'data/original-client/quests', LANE, 'register.json'))
    if a.md:
        write_md(a.md, reg)
    print('slice stations %d-%d: %d quests, %d registered, %d open' % (lo + 1, hi, len(slice_ids), len(quests), len(openq)))


def register_quest(repo, out, S, qid, q, story, row, solved, station, enpc, lv, cjc, prev, listed):
    """Definition (playable.json entry shape) + scene map for one plain talk / report / hand-over quest."""
    info = X.scene_info(story)
    scenes = {sc['scene']: sc for sc in story['scenes']}
    text = S.text(row['Id'])
    pre = 'TEXT_%s_' % row['Id'].upper()
    seq_text = [text.get('%sSEQ_%02d' % (pre, i)) for i in range(8)]
    seqs = sorted({sq['seq'] for sq in q['objectives']['sequences']} | {0}, key=lambda s: (s == 255, s))
    defs = story['defines']
    define_of = {v['value']: k for k, v in defs.items() if k.startswith('ACTOR') and isinstance(v, dict) and v.get('value')}
    ivars = event_item_vars(story)
    trade_items = [{'define': it['instruction'], 'eventItemId': it['eventItemId'], 'name': it['name']} for it in q['itemsUsed']]
    cont, accept = solved['cont'], solved['accept']
    issuer = placement(enpc, lv, row['IssuerStart'], row['IssuerLocation'])
    receiver = placement(enpc, lv, row['TargetEnd'], q['target']['placement']['levelId'])
    todo_by_seq = {t_['completesSeq']: t_ for t_ in q['objectives']['todos']}

    def targets_of(seq):
        res = []
        for sq in q['objectives']['sequences']:
            if sq['seq'] == seq:
                res += [l['id'] for l in sq['listeners'] if l['kind'] == 'ENpcResident' and l['role'] == 'target']
        return res

    steps, interactions_doc = [], []
    for si, seq in enumerate(seqs):
        pairs = [p for p in solved['pairs'] if p[0] == seq]
        tg = targets_of(seq) if seq else [row['IssuerStart']]
        step_type = 'accept' if seq == 0 else ('report' if seq == 255 else 'talk')
        its = []
        if seq == 0:
            sc0 = [scene_entry(scenes[s], 'offer' if info[s]['offer'] else 'accepted', info[s]) for s in accept]
            plan = [{'scene': accept[0], 'playAfter': None, 'when': None},
                    {'scene': accept[1], 'playAfter': accept[0], 'when': {'returnIndex': 0, 'op': '==', 'value': 1, 'meaning': 'offer accepted'}}]
            its.append({'actorId': row['IssuerStart'], 'actorName': issuer['name'], 'trigger': 'talk-issuer', 'headScene': accept[0], 'confidence': 'structure',
                        'playPlan': plan, 'hasCutscene': False, 'handsOverItems': False, 'tradeItems': [], 'startsQuestBattle': None, 'completesStep': True,
                        'scenes': sc0, 'listenerRow': None, 'define': define_of.get(row['IssuerStart'])})
        for (_, define, aid, s) in pairs:
            hand = info[s]['trade']
            plan = [{'scene': s, 'playAfter': None, 'when': None}]
            sl = [scene_entry(scenes[s], 'item-hand-over' if hand else ('reward' if info[s]['reward'] else 'talk'), info[s])]
            if hand:
                c = cont[s]
                plan.append({'scene': c, 'playAfter': s, 'when': {'returnIndex': 0, 'op': '==', 'value': 1,
                                                                  'meaning': 'hand-over confirmed (ret#NpcTrade == 1 in the Lua)'}})
                sl.append(scene_entry(scenes[c], 'talk', info[c]))
                if aid in tg:
                    step_type = 'deliver-item'
            its.append({'actorId': aid, 'actorName': enpc[aid]['Singular'], 'trigger': 'talk', 'headScene': s, 'confidence': 'order-exact', 'playPlan': plan,
                        'hasCutscene': info[s]['cutscene'], 'handsOverItems': hand, 'tradeItems': trade_items if hand else [], 'startsQuestBattle': None,
                        'completesStep': aid in tg, 'scenes': sl, 'listenerRow': listener_index(row, seq, aid), 'define': define,
                        'e27Basis': ['e27:hook-chain order (IsAcceptEvent true branches vs non-offer scenes, trade continuation consumed), '
                                     'validated by speaker key %s' % solved['speakers'][aid]]})
        tgt_places = []
        for aid in tg:
            if seq == 0:
                lrow = row['IssuerLocation']
            elif seq == 255 and aid == row['TargetEnd']:
                lrow = receiver['levelRow']
            else:
                td = todo_by_seq.get(seq)
                cand = [x for x in (td['levels'] if td else []) if lv.get(x, {}).get('Object') == aid]
                lrow = cand[0] if cand else None
            if lrow:
                tgt_places.append(placement(enpc, lv, aid, lrow))
        if seq != 0:
            td = todo_by_seq.get(seq)
            todos = [{'index': td['index'], 'text': td['text'], 'qty': 0 if step_type == 'deliver-item' else td['qty'], 'counter': 'UI8AL', 'counterMax': 0}] if td else []
        else:
            todos = []
        comp = [i for i in its if i['completesStep']]
        steps.append({'seq': seq, 'type': step_type, 'targetEnpc': tgt_places, 'todos': todos, 'kills': [],
                      'scenes': [{'scene': p['scene'], 'offer': seq == 0 and p['scene'] == accept[0], 'accepted': seq == 0 and p['scene'] == accept[1],
                                  'reward': False, 'completed': False} for p in (comp[0]['playPlan'] if comp else [])],
                      'interactions': [{k: v for k, v in i.items() if k not in ('scenes', 'listenerRow', 'define')} for i in its],
                      'targetEobj': [], 'areaRows': [], 'journalText': seq_text[si] if si < len(seq_text) else None})
        for i in its:
            interactions_doc.append({'sequence': seq, 'actor': {'id': i['actorId'], 'define': i['define'], 'name': i['actorName'],
                                                                'listenerKind': 'offer' if seq == 0 else 'npc', 'listenerRow': i['listenerRow'],
                                                                'condition': [0, 0]},
                                     'trigger': i['trigger'], 'stepType': step_type if i['completesStep'] else 'talk', 'headScene': i['headScene'],
                                     'scenes': i['scenes'], 'confidence': i['confidence'], 'basis': i.get('e27Basis', ['structure:offer']), 'alignCost': 0,
                                     'completesStep': i['completesStep'], 'nextSequenceOnComplete': seqs[si + 1] if si + 1 < len(seqs) else None,
                                     'playPlan': i['playPlan'], 'hasCutscene': i['hasCutscene'],
                                     'needsFadeOrZoneMove': any(s_['fadeOutWithoutFadeIn'] for s_ in i['scenes']),
                                     'handsOverItems': i['handsOverItems'], 'tradeItems': i['tradeItems'], 'startsQuestBattle': None,
                                     'label': 'client-sheet (slot) + client-lua-static (scene) + INFERRED (hook-chain alignment, speaker-validated)'})

    def slots(k, c):
        out_, i = [], 0
        while '%s[%d]' % (k, i) in row:
            if row['%s[%d]' % (k, i)]:
                out_.append((row['%s[%d]' % (k, i)], row.get('%s[%d]' % (c, i), 0)))
            i += 1
        return out_
    items, opt = slots('Reward', 'ItemCountReward'), slots('OptionalItemReward', 'OptionalItemCountReward')
    names = S.read('Item', rows={i for i, _ in items + opt}, schema=False, want={'Column9'}) if (items or opt) else {}
    rewards = {'gil': row['GilReward'], 'expFactor': row['ExpFactor'], 'expAmount': None,
               'items': [{'itemId': i, 'name': names[i]['Column9'], 'count': c} for i, c in items],
               'optionalItems': [{'itemId': i, 'name': names[i]['Column9'], 'count': c} for i, c in opt], 'systemRewards': [], 'evidence': 'client-sheet'}
    caps = X.quest_capabilities(q, story)[0]
    tier = 'C' if 'hand-over' in caps else ('B' if 'cutscene' in caps else 'A')
    prev_missing = [p for p in prev if p not in listed]
    d = {'questId': qid, 'name': row['Name'], 'nativeId': row['Id'], 'level': row['ClassJobLevel[0]'], 'genre': '蒼天伊修加爾德', 'groups': ['msq:heavensward'],
         'requirements': {'categoryName': cjc[row['ClassJobCategory0']]['Column0'], 'categoryId': row['ClassJobCategory0'], 'startClassJobId': None,
                          'previous': prev, 'previousJoin': {1: 'all', 2: 'any'}.get(row['PreviousQuestJoin']), 'evidence': 'client-sheet'},
         'issuer': issuer, 'receiver': receiver, 'steps': steps, 'rewards': rewards, 'sceneDispatch': 'order-exact',
         'clientEvidenceComplete': False, 'routeOrder': station, 'questBattles': [], 'instances': [], 'capabilities': caps, 'tier': tier,
         'sceneMapFile': 'scenes/%d.json' % qid, 'sceneSchema': 2, 'gates': [],
         'order': -1, 'needsTestGrant': prev_missing, 'prerequisitesInList': False,
         'e27': {'lane': 'x-hw-2', 'station': station, 'status': 'REGISTRATION CANDIDATE (engineering data); never played',
                 'mergePreconditions': [
                     'playable.json selection.maxLevel is 50 and the front refuses a quest while mirror.level < quest level (event_flow._available): quest level %d'
                     % row['ClassJobLevel[0]'],
                     'OF_SCENES_NEW=1 (scene docs attached) and OF_QUEST_ALLOW_HANDOVER=1 for the hand-over',
                     'previous quests not in playable.json: %s (use questgrant)' % prev_missing]}}
    smap = {'schema': 'original-client-quest-scenes/1', 'questId': qid, 'nativeId': row['Id'], 'name': row['Name'], 'level': row['ClassJobLevel[0]'],
            'method': 'work/e27/lanes/x-hw-2 build_x_hw_2.py (hook-chain alignment, speaker-validated)',
            'evidence': {'slots': 'client-sheet', 'scenes': 'client-lua-static', 'alignment': 'INFERRED',
                         'validationKeys': 'decoded TC script speaker keys (data/story/scenes); no reference tier used'},
            'sequences': seqs, 'interactions': interactions_doc, 'noScene': [], 'unusedScenes': [],
            'readiness': {'stepsWithoutMapping': [], 'stepsWithOrderDpOnly': [], 'mappedForPlay': True, 'mappedButUnconfirmed': True},
            'alignCost': 0, 'previousBuildDisagreements': [], 'override': None, 'sapphireReferenceChain': {}, 'questBattleIds': [], 'eventItemVars': ivars}
    base = os.path.join(out, 'data/original-client/quests', LANE)
    jdump(d, os.path.join(base, '%d.json' % qid))
    jdump(smap, os.path.join(base, 'scenes', '%d.json' % qid))
    return {'questId': qid, 'name': row['Name'], 'definition': '%d.json' % qid, 'sceneMap': 'scenes/%d.json' % qid, 'station': station,
            'previous': prev, 'needsTestGrant': prev_missing, 'prerequisitesInList': False, 'capabilities': caps, 'switches': []}


def write_md(path, reg):
    lines = ['| st | id | TC name | Lv | issuer -> receiver | steps | caps | closed | territories (* = not served) | duties / QB / cutscenes | status |',
             '|---|---|---|---|---|---|---|---|---|---|---|']
    for i in reg['inventory']:
        steps = '; '.join('%s:%s' % (k, '+'.join(v)) for k, v in i['stepKinds'].items())
        terr = ','.join(('%d*' % t) if t in i['unservedTerritories'] else str(t) for t in i['territories'])
        du = ', '.join('%s (CFC %d, IC %d, t%d%s)' % (d['name'], d['cfc'], d['instanceContentId'], d['territoryId'], '' if d['dataFile'] else ', no duty file') for d in i['duties'])
        qb = ', '.join('QB%d t%s%s' % (b['questBattleId'], b['territoryIds'], '' if b['dataFile'] else ' no qb file') for b in i['questBattles'])
        lines.append('| %d | %d | %s | %d | %s -> %s | %s | %s | %s | %s | %s%s%s; cut %d | %s |' % (
            i['station'], i['questId'], i['name'], i['level'], i['issuer']['name'], i['receiver']['name'], steps, ','.join(i['capabilities']) or '-',
            ','.join(i['closedCapabilities']) or '-', terr, du, ' / ' if du and qb else '', qb, i['cutscenes'],
            i['status'] if i['status'] == 'REGISTERED' else 'OPEN: ' + '; '.join('%s %s' % (b['kind'], b['detail']) for b in i['blockers'])))
    Path(path).write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
