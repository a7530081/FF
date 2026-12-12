"""E27 lane gap-data-4 builder (lane-local, not part of the patch).

Reads data/original-client/quests/definitions-e25d.json (read-only) and writes, under --out,
data/original-client/quests/e27-gap-data-4/<questId>.json (corrected per-quest definitions) and register.json.
Every change is listed in EDITS with its evidence; the checker in the patch re-verifies each one against
local sheets / decoded client scripts. Nothing here is client behaviour.
"""
import argparse
import copy
import json
import re
from pathlib import Path

LANE = 'e27-gap-data-4'
REL = 'data/original-client/quests/' + LANE
GROUP_RE = r'have no scene mapping|has no BNpcName|spawn membership|has no placement|not placed|not in the placement files'
WIDE_RE = GROUP_RE + r'|kill requirement OPEN'
QBLABEL = 'e27-gap-data-4: YesNoQuestBattle scene of this actor (client-lua-static) + QUESTBATTLE0 define (client-lua-static)'


def after(prev):
    return {"returnIndex": None, "op": "any", "value": None, "meaning": "after the previous scene returns"}


def plan(scenes):
    out, prev = [], None
    for s in scenes:
        out.append({"scene": s, "playAfter": prev, "when": None if prev is None else after(prev)})
        prev = s
    return out


# expect: what the checker must find in data/story/scenes/<q>.json for the head scene(s)
#   speaker: speaker key that must appear in a Talk text define of the listed scene
#   qb: scene must contain YesNoQuestBattle and QUESTBATTLE0 must equal this id
#   empty: scene must be an empty handler; accepted: scene must contain QuestAccepted
EDITS = {
    65680: dict(
        drop_gates=['steps [4] have no scene mapping'],
        set=[
            dict(seq=4, actor=1010218, trigger='talk', scenes=[18], qb=None, completes=True, branch='implicit',
                 expect=[dict(scene=18, speaker='JACKE', text=['TEXT_CLSROG150_00144_JACKE_000_110', 'TEXT_CLSROG150_00144_JACKE_000_113'])],
                 basis='seq 4 journal SEQ_04 "前往西拉諾西亞的小麥酒港與賈可會合"; scene 18 JACKE_000_110 "你來了啊……" (arrival) and 113 "你趁現在去準備一下吧" lead into scene 19 JACKE_000_120 "準備好了？"; no SEQ_4 branch in IsAcceptEvent (single-target sequence). Event order: seq3 EOBJECT0 12/13, ACTOR4 14 (SWARSYNT_000_080), ACTOR5 15, EOBJECT1 16/17, seq4 ACTOR6 18, seq5 ACTOR6 19 + EOBJECT2 20/21, finish 22/23: all 24 scenes used once.'),
            dict(seq=5, actor=1010218, trigger='talk', scenes=[19], qb=91, completes=True, branch='SEQ_5/ACTOR6',
                 expect=[dict(scene=19, speaker='JACKE', qb=91, text=['TEXT_CLSROG150_00144_JACKE_000_120'])],
                 basis='the generator chained [18, 19] to seq 5; scene 18 is the seq-4 arrival talk, so seq 5 plays only 19 (JACKE_000_120 + YesNoQuestBattle QUESTBATTLE0=91).'),
        ]),
    65751: dict(
        drop_gates=['steps [5] have no scene mapping', 'quest battle 97: entry only at order-dp (owner check)'],
        set=[
            dict(seq=4, actor=1010140, trigger='talk', scenes=[20], qb=None, completes=False, branch='SEQ_4/ACTOR1',
                 expect=[dict(scene=20, speaker='TSUBAME', text=['TEXT_JOBNIN351_00215_TSUBAME_000_015'])],
                 basis='燕 repeat line (TSUBAME_000_015, also scenes 2/6/10/16/24); the generator added the prompt scene 23 by proximity.'),
            dict(seq=5, actor=1010618, trigger='talk', scenes=[23], qb=97, completes=True, branch='SEQ_5/ACTOR3',
                 expect=[dict(scene=23, qb=97)],
                 basis='IsAcceptEvent order SEQ_1..FINISH with NPC = 1 scene and EObj = 2 scenes consumes scenes 3..32 exactly (33 scenes, speakers agree: 5/9/15/19 OBORO, 6/10/16/20/24/30/32 TSUBAME, 29 OBORO_000_150); SEQ_5 ACTOR3 (朧 at 愚者瀑布) is the scene-23 YesNoQuestBattle; journal SEQ_06 "正要開始修行時，遭到了鴉的襲擊" follows the battle.'),
        ]),
    65888: dict(
        drop_gates=['steps [5] have no scene mapping'],
        set=[
            dict(seq=4, actor=1001709, trigger='talk', scenes=[13, 14], qb=None, completes=True, branch='implicit', keep_trade=True,
                 expect=[dict(scene=13, speaker='COCOBYGO', text=['TEXT_CLSTHM250_00352_COCOBYGO_000_70']), dict(scene=14, speaker='COCOBUKI')],
                 basis='seq 4 hand-over (scene 13 NpcTrade) and the family talk (scene 14); the generator also chained the prompt 15.'),
            dict(seq=5, actor=1002310, trigger='talk', scenes=[15], qb=42, completes=True, branch='SEQ_5/ACTOR5',
                 expect=[dict(scene=15, speaker='COCOBUKI', qb=42, text=['TEXT_CLSTHM250_00352_COCOBUKI_000_93'])],
                 basis='ToDo "和札爾神祠的可可布奇對話"; scene 15 COCOBUKI_000_93 "那麼開始挑戰「咒術的深淵：隱藏篇章」吧" + YesNoQuestBattle; SEQ_5 order ACTOR5 15, ACTOR6..9 16..19 (COCOBYGO/COCOBANI/COCOBEZI/COCOBOHA), EOBJECT0 20/21: exact.'),
        ]),
    66005: dict(
        drop_gates=['steps [4] have no scene mapping', 'quest battle 29: entry only at order-dp (owner check)'],
        replace_gates={'steps [1, 2, 3, 5] are mapped by order alone (order-dp): measure in the client first':
                       'steps [1, 2, 5] are mapped by order alone (order-dp): measure in the client first'},
        set=[
            dict(seq=2, actor=1002650, trigger='talk', scenes=[9], qb=None, completes=False, branch='SEQ_2/ACTOR8',
                 expect=[dict(scene=9, empty=True)],
                 basis='SEQ_2 order ACTOR2..ACTOR8 -> 3..9 with speakers 3 AYLMER, 4 SEVRIN, 5 EYRIMHUS, 6 SOZAIRARZAI, 7 IREZUMI, 8/9 empty (unnamed ACTOR7/ACTOR8); the generator gave scene 11 (an EYRIMHUS line, seq 3).'),
            dict(seq=3, actor=1002646, trigger='talk', scenes=[11], qb=None, completes=True, branch='SEQ_3/ACTOR4',
                 expect=[dict(scene=11, speaker='EYRIMHUS', text=['TEXT_SUBSEA057_00469_EYRIMHUS_000_25'])],
                 basis='艾利姆斯 rescue line + WalkOut (scene 11); journal SEQ_04 "據賽弗林的同伴艾利姆斯所言，現在還有同伴留在裡面" follows.'),
            dict(seq=3, actor=1002644, trigger='talk', scenes=[13], qb=None, completes=False, branch='SEQ_3/ACTOR3',
                 expect=[dict(scene=13, speaker='SEVRIN', text=['TEXT_SUBSEA057_00469_SEVRIN_000_45'])], basis='speaker SEVRIN.'),
            dict(seq=3, actor=1002648, trigger='talk', scenes=[14], qb=None, completes=False, branch='SEQ_3/ACTOR6',
                 expect=[dict(scene=14, speaker='IREZUMI', text=['TEXT_SUBSEA057_00469_IREZUMI_000_50'])],
                 basis='speaker IREZUMI; the generator gave this actor [17, 19] (17 is a SOZAIRARZAI line, 19 the battle prompt).'),
            dict(seq=3, actor=1002647, trigger='talk', scenes=[17], qb=None, completes=False, branch='SEQ_3/ACTOR5',
                 expect=[dict(scene=17, speaker='SOZAIRARZAI', text=['TEXT_SUBSEA057_00469_SOZAIRARZAI_000_30'])], basis='speaker SOZAIRARZAI.'),
            dict(seq=4, actor=1002647, trigger='talk', scenes=[19], qb=29, completes=True, branch='SEQ_4/ACTOR5',
                 expect=[dict(scene=19, speaker='SOZAIRARZAI', qb=29, text=['TEXT_SUBSEA057_00469_SOZAIRARZAI_000_30'])],
                 basis='seq 4 target 索扎伊・拉扎伊 (ToDo "解救深處的賽弗林的同伴"); scene 19 SOZAIRARZAI_000_30 "快去救救他！" + YesNoQuestBattle QUESTBATTLE0=29; seq 5 is the quest-battle step (journal SEQ_05 "打倒了…魔像").'),
            dict(seq=4, actor=1002648, trigger='talk', scenes=[20], qb=None, completes=False, branch='SEQ_4/ACTOR6',
                 expect=[dict(scene=20, speaker='IREZUMI')], basis='speaker IREZUMI.'),
            dict(seq=4, actor=1002644, trigger='talk', scenes=[23], qb=None, completes=False, branch='SEQ_4/ACTOR3',
                 expect=[dict(scene=23, speaker='SEVRIN')], basis='speaker SEVRIN.'),
        ],
        remove=[dict(seq=3, actor=1002649, why='generator scene 20 is an IREZUMI line; its own scene is not determined (OPEN)'),
                dict(seq=3, actor=1002650, why='generator scene 23 is a SEVRIN line; its own scene is not determined (OPEN)')]),
    66260: dict(
        drop_gates=['steps [3] have no scene mapping'],
        set=[
            dict(seq=0, actor=1000580, trigger='talk-issuer', scenes=[0, 90], qb=None, completes=True, branch='offer', step_scenes=[(0, 'offer'), (90, 'accepted')],
                 expect=[dict(scene=90, speaker='KOMUXIO', accepted=True, text=['TEXT_GAIUSA201_00724_KOMUXIO_000_000'])],
                 basis='scene 90 holds KOMUXIO_000_000 "我有件事想借助你的力量" and QuestAccepted: it is the accept scene of the offer chain (the generator gave it to EObj 2000983).'),
            dict(seq=2, actor=1000580, trigger='talk', scenes=[3], qb=None, completes=True, branch='implicit', step_scenes=[(3, None)],
                 expect=[dict(scene=3, speaker='KOMUXIO', text=['TEXT_GAIUSA201_00724_KOMUXIO_000_022'])],
                 basis='KOMUXIO_000_022 "你快去追上克拉克希奧吧！" sends the player on; the prompt 4 belongs to the next sequence.'),
            dict(seq=3, actor=1002998, trigger='talk', scenes=[4], qb=57, completes=True, branch='SEQ_3/ACTOR2',
                 expect=[dict(scene=4, qb=57)],
                 basis='event order: seq1 2, seq2 3, SEQ_3 ACTOR2 4 (YesNoQuestBattle), EOBJECT0..2 5/6, 7/8, 9/10, finish 11, offer chain 0/90: every scene used once; QB 57 territory 303 = fst_f1 f1f2 (quest-battles/57.json); journal SEQ_04 "克拉克希奧平安無恙" follows.'),
            dict(seq=3, actor=2002270, trigger='interact-eobj', scenes=[5], qb=None, completes=False, branch='SEQ_3/EOBJECT0', expect=[dict(scene=5, empty=True)], basis='EObj pair 5/6.'),
            dict(seq=3, actor=2000723, trigger='interact-eobj', scenes=[7], qb=None, completes=False, branch='SEQ_3/EOBJECT1', expect=[dict(scene=7, empty=True)], basis='EObj pair 7/8.'),
            dict(seq=3, actor=2000983, trigger='interact-eobj', scenes=[9], qb=None, completes=False, branch='SEQ_3/EOBJECT2', expect=[dict(scene=9, empty=True)], basis='EObj pair 9/10 (was 90, the accept scene).'),
        ]),
    66726: dict(
        drop_gates=['steps [5] have no scene mapping'],
        set=[
            dict(seq=5, actor=1008277, trigger='talk', scenes=[20], qb=None, completes=True, branch='SEQ_5/ACTOR7',
                 expect=[dict(scene=20, speaker='KUPLOKOPP', text=['TEXT_GAIUSE116_01190_KUPLOKOPP_000_030', 'TEXT_GAIUSE116_01190_KUPLOKOPP_000_031'])],
                 basis='journal SEQ_05 "為了打開結界，和咕波洛・叩普談談"; scene 20 KUPLOKOPP_000_030/031 "你把手放在<28>上咕波！" = the seq-6 ToDo "將手放在<28>上".'),
            dict(seq=6, actor=1008277, trigger='talk', scenes=[26], qb=None, completes=False, branch='SEQ_6/ACTOR7',
                 expect=[dict(scene=26, speaker='KUPLOKOPP', text=['TEXT_GAIUSE116_01190_KUPLOKOPP_000_031'])],
                 basis='repeat of KUPLOKOPP_000_031 while seq 6 waits; the generator gave scene 14 (a POP_MESSAGE ScenarioMessage of an EVENTRANGE).'),
        ],
        remove=[dict(seq=7, actor=2003057, head=20, why='generator order-dp scene 20 is the seq-5 KUPLOKOPP_000_030/031 talk; its own scene is not determined (OPEN; pattern suggests empty 30)'),
                dict(seq=8, actor=2003057, head=26, why='generator order-dp scene 26 is the seq-6 KUPLOKOPP_000_031 repeat; its own scene is not determined (OPEN; pattern suggests empty 33)')]),
    69398: dict(
        drop_gates=['steps [4] have no scene mapping', 'quest battle 13: entry only at order-dp (owner check)',
                    'steps [3] are mapped by order alone (order-dp): measure in the client first'],
        set=[
            dict(seq=3, actor=1006201, trigger='talk', scenes=[6], qb=None, completes=True, branch='SEQ_3/ACTOR2',
                 expect=[dict(scene=6, speaker='LAURENTIUS')], basis='LAURENTIUS line + WalkOut; the prompt 8 belongs to seq 4.'),
            dict(seq=4, actor=1006203, trigger='talk', scenes=[8], qb=13, completes=True, branch='SEQ_4/ACTOR3',
                 expect=[dict(scene=8, qb=13)],
                 basis='IsAcceptDirectorResult accepts DIRECTOR_RESULT_ID_QUEST_BATTLE_1 only at SEQ_4; event order seq1 2, SEQ_2 ACTOR2/ENEMY0/EOBJECT0 3/4/5, SEQ_3 ACTOR2/EOBJECT0 6/7, SEQ_4 ACTOR3/EOBJECT1/EOBJECT0 8/9/10, finish 11: exact.'),
        ]),
}

OPEN = {
    65610: dict(datum='BNpcName of event enemies BNpcBase 724 / 725 / 726 (seq 1, Level rows 5034793/5034803, 5034795/5034804, 5034794; territory 155)',
                status='OPEN',
                evidence='no local sheet links Level/BNpcBase to BNpcName; candidates (work/codex/kill-binding/candidates.json at 186bee62, Garland T3 = INFERRED) in PlaceName 63 庫爾札斯中央高地 = TerritoryType 155 PlaceName: 1989 神秘的襲擊者 (724/725/726), 3182 憎恨異端者 (724/725/726), 5214 像是旅行商人的男子 (724), 5215 像是護衛的男子 (725); zone-67 (摩杜納) ambient pairs 650/651/652 are layout reuse.',
                candidates={724: [1989, 3182, 5214], 725: [1989, 3182, 5215], 726: [1989, 3182]},
                live='accept 65610, reach seq 1 at 巨石丘 (territory 155 near [-376, 230, 302]); target each spawned enemy and read the nameplate; record BNpcBase from the spawn packet.'),
}

COVERED = {65854: 'class-MRD (01-data-e27-class-MRD.patch e27-class-MRD/65854.json)',
           65975: 'class-LNC (02-class-lnc-data.patch e27-class-LNC/65975.json), job-DRG',
           66098: 'class-PGL (class-pgl-data.patch), job-MNK (stage e27-job-MNK/66098.json)',
           66585: 'job-WAR (job-WAR.patch)',
           66605: 'job-DRG (stage e27-job-DRG/66605.json)',
           66617: 'job-WHM (job-WHM.patch)'}


def build(repo, out):
    repo = Path(repo)
    defs = {q['questId']: q for q in json.loads((repo / 'data/original-client/quests/definitions-e25d.json').read_text('utf-8'))['quests']}
    status = json.loads((repo / 'work/codex/arr-base/quest-status.json').read_text('utf-8'))
    enpc_names = {}
    for q in defs.values():
        for s in q['steps']:
            for i in s['interactions']:
                enpc_names.setdefault(i['actorId'], i['actorName'])
    grp = sorted([e for e in status if e['status'] == 'OPEN' and re.search(GROUP_RE, e['reason'])], key=lambda e: e['id'])
    wide = sorted([e for e in status if e['status'] == 'OPEN' and re.search(WIDE_RE, e['reason'])], key=lambda e: e['id'])
    sl = [e['id'] for i, e in enumerate(grp) if i % 6 == 3]
    wsl = [e['id'] for i, e in enumerate(wide) if i % 6 == 3]
    assert set(sl) == set(EDITS) | set(OPEN) | set(COVERED), (sl, sorted(set(EDITS) | set(OPEN) | set(COVERED)))
    dst = Path(out) / REL
    dst.mkdir(parents=True, exist_ok=True)
    reg = dict(schema='e27-gap-data-4/register/1', lane='gap-data-4',
               note='Engineering data only; nothing here was observed in the client. Labels: MEASURED (sheet / decoded client script), INFERRED, OPEN.',
               selection=dict(source='work/codex/arr-base/quest-status.json', statusOpen=True, reasonRegex=GROUP_RE, sortedBy='id', slice='index % 6 == 3',
                              groupSize=len(grp), slice_ids=sl,
                              widerReading=dict(reasonRegex=WIDE_RE, groupSize=len(wide), slice_ids=wsl,
                                                note='K2 "kill requirement OPEN" is a rules gap (work/codex/arr-base/12-kill-k2/spec.md), not missing data; not used.')),
               quests=[], open=[], covered=[])
    for qid, ed in EDITS.items():
        q = copy.deepcopy(defs[qid])
        changes = []
        for e in ed['set']:
            step = next(s for s in q['steps'] if s['seq'] == e['seq'])
            old = next((i for i in step['interactions'] if i['actorId'] == e['actor']), None)
            name = enpc_names.get(e['actor'])
            if old is None:
                tgt = next((t for t in step['targetEnpc'] if t['enpcBaseId'] == e['actor']), None)
                name = tgt['name'] if tgt else name
            qb = None
            if e['qb'] is not None:
                qb = {"define": "QUESTBATTLE0", "questBattleId": e['qb'], "label": QBLABEL}
            new = dict(actorId=e['actor'], actorName=(old or {}).get('actorName', name), trigger=e['trigger'], headScene=e['scenes'][0],
                       confidence='order-exact', playPlan=plan(e['scenes']),
                       hasCutscene=(old or {}).get('hasCutscene', False), handsOverItems=(old or {}).get('handsOverItems', False) if e.get('keep_trade') else False,
                       tradeItems=(old or {}).get('tradeItems', []) if e.get('keep_trade') else [],
                       startsQuestBattle=qb, completesStep=e['completes'],
                       e27Basis=dict(label='INFERRED', lane='gap-data-4', branch=e['branch'], basis=e['basis'], expect=e['expect']))
            if old is not None:
                changes.append(dict(seq=e['seq'], actorId=e['actor'], op='replace',
                                    before=dict(headScene=old['headScene'], scenes=[p['scene'] for p in old['playPlan']], confidence=old['confidence'],
                                                startsQuestBattle=(old.get('startsQuestBattle') or {}).get('questBattleId'), completesStep=old['completesStep']),
                                    after=dict(headScene=new['headScene'], scenes=e['scenes'], startsQuestBattle=e['qb'], completesStep=e['completes'])))
                step['interactions'][step['interactions'].index(old)] = new
            else:
                changes.append(dict(seq=e['seq'], actorId=e['actor'], op='add',
                                    after=dict(headScene=new['headScene'], scenes=e['scenes'], startsQuestBattle=e['qb'], completesStep=e['completes'])))
                if e['completes']:
                    step['interactions'].insert(0, new)
                else:
                    step['interactions'].append(new)
            if 'step_scenes' in e:
                before = step['scenes']
                byid = {s['scene']: s for s in before}
                step['scenes'] = [dict(byid.get(sc, {"scene": sc, "offer": False, "accepted": False, "reward": False, "completed": False}),
                                       **({'accepted': True} if role == 'accepted' else {})) for sc, role in e['step_scenes']]
                changes.append(dict(seq=e['seq'], op='step-scenes', before=[s['scene'] for s in before], after=[s['scene'] for s in step['scenes']]))
            elif step['scenes'] and e['completes'] and e['seq'] not in (0, 255):
                changes.append(dict(seq=e['seq'], op='step-scenes', before=[s['scene'] for s in step['scenes']], after=[]))
                step['scenes'] = []
        for r in ed.get('remove', []):
            step = next(s for s in q['steps'] if s['seq'] == r['seq'])
            old = next(i for i in step['interactions'] if i['actorId'] == r['actor'] and r.get('head', i['headScene']) == i['headScene'])
            step['interactions'].remove(old)
            changes.append(dict(seq=r['seq'], actorId=r['actor'], op='remove', before=dict(headScene=old['headScene']), why=r['why']))
        gates_before = list(q.get('gates', []))
        gates = [g for g in gates_before if g not in ed['drop_gates']]
        gates = [ed.get('replace_gates', {}).get(g, g) for g in gates]
        gates = list(dict.fromkeys(gates))
        for g in ed['drop_gates']:
            assert g in gates_before, (qid, g)
        q['gates'] = gates
        for b in q.get('questBattles', []):
            ent = next((e for e in ed['set'] if e['qb'] == b['questBattleId']), None)
            if ent:
                b['e27Entry'] = dict(seq=ent['seq'], actorId=ent['actor'], promptScene=ent['scenes'][-1], label='INFERRED', lane='gap-data-4')
        q[LANE] = dict(lane='gap-data-4', definitionSource='data/original-client/quests/definitions-e25d.json (questId %d)' % qid,
                       gatesBefore=gates_before, gatesDropped=ed['drop_gates'], changes=changes,
                       stillClosed=True, stillClosedBecause=dict(capabilities=q.get('capabilities'), gates=gates),
                       note='scenes/<id>.json is not replaced by this lane; the integrator must apply the same interaction changes to the scene map (SceneDocs reads only scenes/<id>.json).')
        (dst / ('%d.json' % qid)).write_text(json.dumps(q, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
        reg['quests'].append(dict(questId=qid, name=q['name'], file='%s/%d.json' % (LANE, qid), datum=[g for g in ed['drop_gates']],
                                  label='INFERRED', changes=len(changes), stillClosed=True, remainingGates=gates, capabilities=q.get('capabilities')))
    for qid, o in OPEN.items():
        reg['open'].append(dict(questId=qid, name=defs[qid]['name'], **o))
    for qid, w in COVERED.items():
        reg['covered'].append(dict(questId=qid, name=defs[qid]['name'], by=w))
    (dst / 'register.json').write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print('wrote', len(EDITS), 'definitions + register to', dst)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    build(a.repo_root, a.out)
