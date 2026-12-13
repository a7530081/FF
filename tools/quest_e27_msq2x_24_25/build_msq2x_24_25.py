"""E27 lane msq2x-24-25: build data/original-client/quests/e27-msq2x-24-25/ (main story after the 2.0 credits, patches 2.4 to 2.55).

Read-only on the repo; writes only below --out. Engineering data, never client behaviour.

Order: msq-arr.json convergenceSuffix (same method as work/e26/plan/msq-c.md, station N = N-th quest of the common suffix).
Range: the stations whose Quest Id (nativeId) is <Gai|Xxa|Xxc>Use4nn / Use5nn / Use6nn (MEASURED: nativeId; INFERRED: digit 4 = patch 2.4,
5 = 2.5, 6 = 2.55; stations 1-179 of the suffix carry Use1-3 or the 2.0 prefixes).

Registered: quests that need only FrontServedCapabilities and whose scene dispatch can be fixed from the decoded script by the
IsAcceptEvent event order with an exact count match (see check_msq2x_24_25.event_order). Today: 65588 only.
Usage: python -I -B -X utf8 build_msq2x_24_25.py --repo-root <repo> --out <dir that receives e27-msq2x-24-25/>
"""
import argparse
import copy
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_msq2x_24_25 as C   # noqa: E402

FOLDER = 'e27-msq2x-24-25'
LANE = 'e27-msq2x-24-25'


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def jdump(obj, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def build_65588(repo, sheets):
    """65588 抄寫師的陰影: the generator left seq 2 (伊爾伯德) without a scene and gave the unnamed ACTOR3 1009960 the cutscene scene 6 at seq 1."""
    qid = 65588
    defs = {q['questId']: q for q in jload(repo / 'data/original-client/quests/definitions-e25d.json')['quests']}
    q = copy.deepcopy(defs[qid])
    smap_src = jload(repo / ('data/original-client/quests/scenes/%d.json' % qid))
    if LANE in smap_src:
        raise SystemExit('scenes/%d.json already carries the %s override (merged); the builder needs the generator scene map' % (qid, LANE))
    story = jload(repo / ('data/story/scenes/%d.json' % qid))
    order = C.event_order(story, {0: [0, 1]})
    assert order['exact'], order
    want = order['map']   # {(seq, actorId): scene}
    assert want[(1, 1009960)] == 5 and want[(2, 1009959)] == 6 and want[(2, 1009960)] == 7 and want[(2, 1010078)] == 8, want
    basis = ['e27:lua-event-order exact (IsAcceptEvent true-branch order = scene order, %d entries = scenes %s)'
             % (len(order['chain']), order['scenes']),
             'e25c:lua-event-order:all (scenes/65588.json noScene e25cCandidate headScene 6 for seq 2 ACTOR2)']
    # ---- definition
    removed = []
    for st in q['steps']:
        if st['seq'] == 1:
            keep = [it for it in st['interactions'] if it['actorId'] != 1009960]
            removed += [dict(seq=1, actorId=it['actorId'], headScene=it['headScene'], confidence=it['confidence'])
                        for it in st['interactions'] if it['actorId'] == 1009960]
            st['interactions'] = keep
        if st['seq'] == 2:
            prev_scenes = st['scenes']
            st['scenes'] = []
            st['interactions'].insert(0, dict(actorId=1009959, actorName='伊爾伯德', trigger='talk', headScene=6, confidence='order-exact',
                                              playPlan=[dict(scene=6, playAfter=None, when=None)], hasCutscene=True, handsOverItems=False,
                                              tradeItems=[], startsQuestBattle=None, completesStep=True, e27Basis=basis))
    q['gates'] = []
    q['needsTestGrant'] = [p for p in q['requirements']['previous']
                           if p not in {x['questId'] for x in jload(repo / 'data/original-client/quests/playable.json')['quests']}]
    q['prerequisitesInList'] = not q['needsTestGrant']
    q[LANE] = dict(
        source='data/original-client/quests/definitions-e25d.json questId 65588 (tier B, gate "steps [2] have no scene mapping")',
        gatesAtSource=defs[qid]['gates'],
        changes=['seq 1: interaction of the unnamed ACTOR3 1009960 (scene 6, order-dp) removed; per event order its scene is the empty handler 5',
                 'seq 2: completing interaction 伊爾伯德 1009959 -> scene 6 (cutscene 606) added; seq 2 scenes [] (was [8] = 阿爾菲諾 repeat scene)',
                 'gates emptied; needsTestGrant / prerequisitesInList added (playable.json shape)'],
        removedInteractions=removed, previousSeq2Scenes=prev_scenes,
        open=['1009960 (ACTOR3, ENpcResident without Singular) scenes 5 and 7 are empty handlers; not served (no verbatim name to check)',
              'cutscene 606 EventPlay flags: MEASURE M1 (scene_flow.CUTSCENE_FLAGS_CANDIDATE is not the default)',
              'optional reward choice window (4 optional items) has no front path measured'])
    # ---- scene map
    sm = copy.deepcopy(smap_src)
    a3 = next(m for m in sm['interactions'] if m['sequence'] == 1 and m['actor']['id'] == 1009960)
    sm['interactions'].remove(a3)
    lis = C.listener_rows(sheets, qid)
    il = copy.deepcopy(a3)
    il['sequence'] = 2
    il['actor'] = dict(id=1009959, define='ACTOR2', name='伊爾伯德', listenerKind='npc', listenerRow=lis[(2, 1009959)], condition=[0, 0])
    il['confidence'] = 'order-exact'
    il['basis'] = basis
    il['completesStep'] = True
    il['nextSequenceOnComplete'] = 255
    il.pop('e25cCandidate', None)
    il['label'] = 'client-sheet (slot) + client-lua-static (scene) + INFERRED (event-order alignment, e27 msq2x-24-25)'
    idx = next(i for i, m in enumerate(sm['interactions']) if m['sequence'] == 2)
    sm['interactions'].insert(idx, il)
    sm['noScene'] = [n for n in sm['noScene'] if not (n['sequence'] == 2 and n['actor']['id'] == 1009959)]
    sm['readiness'] = dict(stepsWithoutMapping=[], stepsWithOrderDpOnly=[], mappedForPlay=False, mappedButUnconfirmed=True)
    sm[LANE] = dict(previousInteractionSeq1Actor3=a3, previousReadiness=smap_src['readiness'],
                    note='replace data/original-client/quests/scenes/65588.json with this file at merge (SceneDocs reads only scenes/<id>.json)')
    return q, sm


def git_has(repo, rel):
    r = subprocess.run(['git', '-C', str(repo), 'cat-file', '-e', 'HEAD:' + rel], capture_output=True)
    return r.returncode == 0


def inventory(repo):
    arr = jload(repo / 'data/original-client/quests/msq-arr.json')
    by = {q['questId']: q for q in arr['quests']}
    defs = {q['questId']: q for q in jload(repo / 'data/original-client/quests/definitions-e25d.json')['quests']}
    listed = {q['questId'] for q in jload(repo / 'data/original-client/quests/playable.json')['quests']}
    served = C.served_capabilities(repo)
    rows = []
    for st, qid in enumerate(arr['convergenceSuffix'], 1):
        q = by[qid]
        m = re.match(r'^(Gai|Xxa|Xxc)Use(\d)\d\d_', q['nativeId'])
        if not m or m.group(2) not in '456':
            continue
        d = defs.get(qid)
        caps = (d or {}).get('capabilities', [])
        inst = []
        for i in q.get('instances') or []:
            rel = 'data/original-client/duties/cfc-%d.json' % i['cfcId']
            inst.append(dict(cfcId=i['cfcId'], name=i['name'], territoryId=i['territoryId'],
                             dataFileAtHead=git_has(repo, rel), dataFileInWorkingTree=(repo / rel).is_file()))
        qbs = [b['questBattleId'] for b in q.get('questBattles') or []]
        rows.append(dict(station=st, questId=qid, nativeId=q['nativeId'], patchInferred={'4': '2.4', '5': '2.5', '6': '2.55'}[m.group(2)],
                         name=q['name'], level=q['level'], inPlayable=qid in listed, capabilities=caps,
                         closedCapabilities=sorted(set(caps) - served), gates=(d or {}).get('gates', []), hasDefinition=d is not None,
                         previous=[p['id'] for p in q['requirements']['previousQuests']], instances=inst, questBattles=qbs,
                         cutscenes=len(q.get('cutscenes') or [])))
    return rows


OPEN_SCENE_DISPATCH = {
    65614: dict(kind='scene-dispatch', blocker='seq 3 寂靜的魔道士: event order gives scene 6 (YesNo + CancelEventScene on No) followed by scene 7 '
                '(cutscenes 615/616/617) inside one talk; no installed quest has a YesNo talk scene chained to a cutscene, the Yes answer of a bare '
                '`return` is unmeasured, and with when "any" a No would still play scene 7 and advance (scene_flow.SceneRun._next). Also SEQ_4 is '
                'absent from IsAcceptEvent, so the order is not an exact count match (generator gate: steps [3] order-dp).'),
    65963: dict(kind='scene-dispatch', blocker='event order has 8 entries but scenes 2..12 are 11: scene 2 (cutscenes 713/714) has no owner in '
                'IsAcceptEvent, seq 1 娜娜莫的侍女 owns a YesNo scene 3 plus scene 4 with 18 cutscenes (715..750), seq 2 皮平 scenes 7/8 '
                '(talk + cutscenes 751/752); which scene each talk plays, and whether a zone move follows, is not in the data '
                '(generator gate: steps [1, 2] order-dp).'),
}


# Quests in this range that another lane registers. They are listed here so the inventory stays complete, but they are not OPEN
# in this lane (WAVE2-SUMMARY group 3 and WAVE5-SUMMARY section 0.4: msq2x-255 owns 65963 with its speaker-key + event-order remap).
SUPERSEDED = {
    65963: dict(lane='msq2x-255', file='data/original-client/quests/e27-msq2x-255/65963.json',
                sceneMap='data/original-client/quests/e27-msq2x-255/scenes/65963.json'),
}


def open_entry(r):
    reasons, kind = [], None
    if not r['hasDefinition']:
        kind = 'no-definition'
        reasons.append('no definitions-e25d record')
    if r['closedCapabilities']:
        kind = kind or 'capability'
        reasons.append('closed capability: ' + ', '.join(r['closedCapabilities']))
    for i in r['instances']:
        reasons.append('duty %s (CFC %d, t%d; data file %s)' % (i['name'], i['cfcId'], i['territoryId'],
                       'at HEAD' if i['dataFileAtHead'] else ('untracked in working tree only' if i['dataFileInWorkingTree'] else 'absent')))
    for b in r['questBattles']:
        kind = kind or 'quest-battle'
        reasons.append('quest battle QB%d' % b)
    if r['questId'] in OPEN_SCENE_DISPATCH:
        kind = kind or 'scene-dispatch'
        reasons.append(OPEN_SCENE_DISPATCH[r['questId']]['blocker'])
    for g in r['gates']:
        reasons.append('gate: ' + g)
    return dict(questId=r['questId'], name=r['name'], station=r['station'], kind=kind or 'other', blocker='; '.join(reasons))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    repo, out = Path(a.repo_root), Path(a.out) / FOLDER
    sheets = C.Sheets(repo)
    q, sm = build_65588(repo, sheets)
    jdump(q, out / '65588.json')
    jdump(sm, out / 'scenes' / '65588.json')
    inv = inventory(repo)
    order = [r['questId'] for r in inv]
    reg_ids = [65588]
    reg = dict(
        schema='e27-lane-register/1', lane='msq2x-24-25',
        note='Inert until merged. Nothing here was played in the client. Integrator: append quests[].definition to playable.json quests '
             '(set order), replace scenes/<id>.json with quests[].sceneMap, rerun check_msq2x_24_25.py --merged.',
        range=dict(method='msq-arr.json convergenceSuffix (work/e26/plan/msq-c.md section 0); nativeId Use4nn/Use5nn/Use6nn',
                   stations=[inv[0]['station'], inv[-1]['station']], quests=len(inv)),
        quests=[dict(questId=qid, name=q['name'], station=next(r['station'] for r in inv if r['questId'] == qid),
                     definition='%d.json' % qid, sceneMap='scenes/%d.json' % qid, replacesSceneMap='data/original-client/quests/scenes/%d.json' % qid,
                     previous=q['requirements']['previous'], next=order[order.index(qid) + 1], needsTestGrant=q['needsTestGrant'],
                     prerequisitesInList=q['prerequisitesInList'], switches=[]) for qid in reg_ids],
        open=[open_entry(r) for r in inv if not r['inPlayable'] and r['questId'] not in reg_ids and r['questId'] not in SUPERSEDED],
        supersededBy=[dict(questId=r['questId'], name=r['name'], station=r['station'], **SUPERSEDED[r['questId']])
                      for r in inv if r['questId'] in SUPERSEDED],
        installed=[dict(questId=r['questId'], name=r['name'], station=r['station']) for r in inv if r['inPlayable']],
        inventory=inv)
    jdump(reg, out / 'register.json')
    print('wrote', out, 'registered', reg_ids, 'open', len(reg['open']), 'installed', len(reg['installed']),
          'superseded', len(reg['supersededBy']))


if __name__ == '__main__':
    main()
