"""E27 lane gap-data-2: build the NEW files of data/original-client/quests/e27-gap-data-2/ into a stage folder, then the patch.

Reads only repo data (read-only): definitions-e25d.json, scenes/<id>.json, data/story/scenes/<id>.json, npcs/<T>.json.
Writes only under --stage (default: this lane folder/stage) and the patch file in this lane folder.
The per-quest findings (which scene, which BNpcName, which placement) are listed in FINDINGS with their evidence; the checker
(check_gap_data_2.py, shipped in the patch) re-reads every cited sheet row / script fact from local data.

Usage: python -I -B -X utf8 build_gap_data_2.py [--repo-root D:/Download/remake]
"""
import argparse
import copy
import json
import os
import subprocess
from pathlib import Path

LANE = 'gap-data-2'
REL = 'data/original-client/quests/e27-gap-data-2'
HERE = Path(__file__).resolve().parent
SAPPHIRE = 'work/world-evidence-pack/v2/research_completion/rewards_scripts/sources/Sapphire/src/scripts/quest'
AKU = 'work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz'

SLICE = [65588, 65645, 65697, 65801, 65887, 65959, 66005, 66098, 66260, 66585, 66617, 66751, 70058]
COVERED = {
    65588: ('msq2x-24-25', 'data/original-client/quests/e27-msq2x-24-25/65588.json'),
    65801: ('job-PLD', 'data/original-client/quests/e27-job-PLD/65801.json'),
    66098: ('class-PGL', 'data/original-client/quests/e27-class-PGL/66098.json'),
    66585: ('job-WAR', 'data/original-client/quests/e27-job-WAR/66585.json'),
    66617: ('job-WHM', 'data/original-client/quests/e27-job-WHM/66617.json'),
}


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def jtext(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1) + '\n'


def interaction(actor_id, name, trigger, head, confidence, plan=None, qb=None, completes=True, cutscene=False, basis=None):
    return dict(actorId=actor_id, actorName=name, trigger=trigger, headScene=head, confidence=confidence,
                playPlan=plan or [dict(scene=head, playAfter=None, when=None)], hasCutscene=cutscene, handsOverItems=False,
                tradeItems=[], startsQuestBattle=qb, completesStep=completes, e27Basis=basis or [])


def qb_ref(qbid):
    return dict(define='QUESTBATTLE0', questBattleId=qbid, label='client-lua-static (YesNoQuestBattle QUESTBATTLE0 define) + client-sheet (QuestBattle row)')


def scene_flags(scene, **kw):
    d = dict(scene=scene, offer=False, accepted=False, reward=False, completed=False)
    d.update(kw)
    return d


def step(q, seq):
    return next(s for s in q['steps'] if s['seq'] == seq)


def drop_gate(q, prefix):
    before = list(q['gates'])
    q['gates'] = [g for g in q['gates'] if not g.startswith(prefix)]
    assert len(q['gates']) < len(before), (q['questId'], prefix, before)


def build(repo):
    defs = {q['questId']: q for q in jload(repo / 'data/original-client/quests/definitions-e25d.json')['quests']}
    out = {}

    # ---------------- 65645 冒險者入門 (Limsa ACN): "deliver-item target 8 not placed" -> target 8 is Aetheryte row 8
    q = copy.deepcopy(defs[65645])
    s1 = step(q, 1)
    s1['type'] = 'attune-aetheryte'          # same step type as 65644 / 65621 / 66104 in playable.json
    s1['targetAetheryte'] = [dict(aetheryteId=8, define='AETHERYTE0', levelRow=3693860, territoryId=129,
                                  position=[-84.001, 20.777, 0.034], radius=1.0, levelType=12, todoIndex=0, counter='UI8BL',
                                  evidence='client-sheet (Quest listener 0 = 8, Level 3693860 Object 8 Type 12) + client-lua-static (AETHERYTE0 = 8)')]
    for t in s1['todos']:
        t['counter'] = {0: 'UI8BL', 1: 'UI8BH', 2: 'UI8AL'}[t['index']]
        t['counterMax'] = 0
    q['capabilities'] = ['attune']
    q['tier'] = 'A'
    drop_gate(q, 'deliver-item target 8 not placed')
    q['needsTestGrant'] = [65643]
    q['prerequisitesInList'] = False
    intro = dict(questId=65645, nativeId=q['nativeId'], name=q['name'], city='limsa', startClassJobId=q['requirements']['startClassJobId'],
                 issuer=dict(enpcBaseId=1002697, name='巴德龍', territoryId=181), receiver=dict(enpcBaseId=1000972, name='巴德龍', territoryId=128),
                 aetheryte=dict(aetheryteId=8, instanceId=3693860, territoryId=129, counter='UI8BL', define='AETHERYTE0'),
                 guild=dict(enpcBaseId=1000895, name='繆里', territoryId=129, counter='UI8AL'),
                 merchant=dict(enpcBaseId=1001217, name='斯沃茲佈雷特', territoryId=129, counter='UI8BH'),
                 item=dict(eventItemId=2000105, counter='UI8CH'),
                 scenes=dict(offer=0, accept=1, aetheryte=[2, 3], guild=[6], trade=4, tradeOk=[5], tradeCancel=[], report=7),
                 sceneLabel='INFERRED from scene content (the Lua has no SEQ_n defines); same plan as 65644 (work/e26/tools/build_intro_tour.py SCENES limsa)',
                 lastFadeIsFadeOut=None)
    story = jload(repo / 'data/story/scenes/65645.json')
    every = [0, 1, 2, 3, 6, 4, 5, 7]

    def fade_last(sc):
        ms = [x.get('method') for x in next(s for s in story['scenes'] if s['scene'] == sc)['steps'] if x.get('method') in ('FadeIn', 'FadeOut')]
        return bool(ms) and ms[-1] == 'FadeOut'
    intro['lastFadeIsFadeOut'] = sorted(s for s in set(every) if fade_last(s))
    out[65645] = dict(
        result='RESOLVED', definition=q, introTourRow=intro,
        missingDatum=dict(gate='deliver-item target 8 not placed', label='MEASURED',
                          resolution='target 8 is not an ENpc: it is Aetheryte row 8 (AETHERYTE0), the Limsa lower-decks aetheryte at Level 3693860 '
                                     '(territory 129). The generator looked it up in the ENpc placement table only. The seq-1 step is the same '
                                     'three-ToDo attunement tour as 65644 (aetheryte / merchant hand-over / guild), counters from IsAcceptEvent.',
                          evidence=['Quest 65645 QuestListenerParams[0].Listener = 8, ActorSpawnSeq 1 (sheet Quest)',
                                    'Level 3693860: Object 8, Type 12, Territory 129, (-84.001, 20.777, 0.034) (sheet Level)',
                                    'data/story/scenes/65645.json defines AETHERYTE0 = 8, ITEM0 = 2000105; IsAcceptEvent SEQ_1: AETHERYTE0 UI8BL, ACTOR1 1001217 UI8BH, ACTOR2 1000895 UI8AL; GetEventItems SEQ_1 UI8CH',
                                    'reference only: Sapphire ManSea003.cpp Countable listener 8 / Aetheryte0 = 8 (registerAetheryte)']),
        closedBecause=['not in playable.json and no intro-tour.json row yet: the integrator appends introTourRow to intro-tour.json (OF_QUEST_INTRO) and the definition to playable.json',
                       'scene numbers INFERRED from content exactly as 65644; live checks as 65644 (work/e26/live/intro.md)'],
        live='65645 seq 1 with OF_QUEST_INTRO=1 (ACN start): touch the lower-decks aetheryte, hand 陳舊的八分儀 to 斯沃茲佈雷特, talk to 繆里; watch the three ToDo ticks (UI8BL/UI8BH/UI8AL) and seq 255.')

    # ---------------- 65697 蕾亞的遺物: "steps [3] have no scene mapping"
    q = copy.deepcopy(defs[65697])
    s2, s3 = step(q, 2), step(q, 3)
    s2['scenes'] = [x for x in s2['scenes'] if x['scene'] != 5]
    for it in s2['interactions']:          # the generator chained the QB prompt 5 after 呂凱洛's scene 4
        if it['actorId'] == 1000471:
            it['playPlan'] = [pp for pp in it['playPlan'] if pp['scene'] != 5]
            it['startsQuestBattle'] = None
    s3['scenes'] = [scene_flags(5)]
    s3['interactions'].insert(0, interaction(1003002, '庫普魯・叩波', 'talk', 5, 'reference', qb=qb_ref(14),
                                             basis=['client-lua-static: scene 5 is the only scene with YesNoQuestBattle(QUESTBATTLE0 = 14)',
                                                    'client-sheet: QuestListenerParams[4] = 1003002 at seq 3',
                                                    'reference: Sapphire SubFst055.cpp onTalk Actor4 seq 3 -> Scene00005 (QB prompt) -> seq 4']))
    drop_gate(q, 'steps [3] have no scene mapping')
    drop_gate(q, 'quest battle 14: entry only at order-dp')
    q['questBattles'][0]['placementCandidate'] = dict(afterSeq=3, label='INFERRED', basis='scene 5 YesNoQuestBattle on 庫普魯・叩波 at seq 3 (this lane)')
    out[65697] = dict(
        result='RESOLVED', definition=q,
        missingDatum=dict(gate='steps [3] have no scene mapping', label='INFERRED',
                          resolution='seq 3 庫普魯・叩波 (1003002) plays scene 5, the quest-battle 14 prompt; scene 5 was wrongly attached to seq 2 呂凱洛.',
                          evidence=['data/story/scenes/65697.json scene 5 methods YesNoQuestBattle + return; no other scene calls YesNoQuestBattle; defines QUESTBATTLE0 = 14',
                                    'IsAcceptEvent true branch SEQ_3 p3 == ACTOR4 (1003002)',
                                    'Quest 65697 QuestListenerParams[4] = 1003002 seq 3, [7] = 1003002 seq 4 (sheet Quest)',
                                    'reference only (Sapphire 3.3): SubFst055.cpp Actor4 seq 3 -> Scene00005, seq 4 -> Scene00011']),
        questBattleEntry=dict(questBattleId=14, seq=3, actorId=1003002, actor='庫普魯・叩波', scene=5, confidence='reference',
                              replaces=dict(seq=2, actor='呂凱洛', scene=5, confidence='order-dp')),
        sceneMapEdits=[dict(op='addInteraction', sequence=3, actorId=1003002, define='ACTOR4', listenerRow=4, headScene=5, confidence='reference', startsQuestBattle=14),
                       dict(op='removeNoScene', sequence=3, actorId=1003002),
                       dict(op='setPlayPlan', sequence=2, actorId=1000471, scenes=[4], reason='5 is the seq-3 QB prompt (Sapphire Actor0 seq 2 -> Scene00004 only)')],
        closedBecause=['closed capability quest-battle (FrontServedCapabilities)', 'steps [1, 2, 4] still order-dp', 'seq 3/4 EObj listeners 2000053 / 2001837 have no placement'],
        live='65697 seq 3: talk to 庫普魯・叩波 (148); expect the quest-battle 14 YesNo prompt (scene 5).')

    # ---------------- 66005 背叛的代價: "steps [4] have no scene mapping"
    q = copy.deepcopy(defs[66005])
    s4 = step(q, 4)
    for it in step(q, 3)['interactions']:   # the generator chained the QB prompt 19 after 紋有藍色刺青的男人's seq-3 scene
        if it.get('startsQuestBattle'):
            it['playPlan'] = [pp for pp in it['playPlan'] if pp['scene'] != 19]
            it['startsQuestBattle'] = None
    s4['interactions'].insert(0, interaction(1002647, '索扎伊・拉扎伊', 'talk', 19, 'join', qb=qb_ref(29),
                                             basis=['client-lua-static: scene 19 = Talk SOZAIRARZAI_000_30 + YesNoQuestBattle(QUESTBATTLE0 = 29), the only QB prompt',
                                                    'text key speaker SOZAIRARZAI = 索扎伊・拉扎伊 (ACTOR5) by transliteration (INFERRED)',
                                                    'client-sheet: QuestListenerParams[14] = 1002647 at seq 4; ToDo 3 解救深處的賽弗林的同伴']))
    s4['scenes'] = [scene_flags(19)] + s4['scenes']
    drop_gate(q, 'steps [4] have no scene mapping')
    q['questBattles'] = [dict(questBattleId=29, placementCandidate=dict(afterSeq=4, label='INFERRED', basis='scene 19 YesNoQuestBattle on 索扎伊・拉扎伊 at seq 4 (this lane)'),
                              evidence=dict(type='client-sheet', placement='unknown'))]
    out[66005] = dict(
        result='RESOLVED', definition=q,
        missingDatum=dict(gate='steps [4] have no scene mapping', label='INFERRED',
                          resolution='seq 4 索扎伊・拉扎伊 (1002647) plays scene 19: her plea to save 賽弗林, then the quest-battle 29 prompt; seq 5 is the battle.',
                          evidence=['data/story/scenes/66005.json scene 19: Talk TEXT_SUBSEA057_00469_SOZAIRARZAI_000_30, YesNoQuestBattle(QUESTBATTLE0); defines QUESTBATTLE0 = 29',
                                    'scene 17 is the seq-3 SOZAIRARZAI repeat line; IsAcceptEvent order: SEQ_3 ... ACTOR5, then SEQ_4 ACTOR5 first',
                                    'Quest 66005 QuestListenerParams[14] = 1002647 seq 4; ToDo 3 "解救深處的賽弗林的同伴"; seq 5 journal "冒險者打倒了戴著面具的魔道士操縱的魔像"',
                                    'no Sapphire script for SubSea057 in the local evidence pack']),
        questBattleEntry=dict(questBattleId=29, seq=4, actorId=1002647, actor='索扎伊・拉扎伊', scene=19, confidence='join',
                              replaces=dict(seq=3, actor='紋有藍色刺青的男人', scene=19, confidence='order-dp')),
        sceneMapEdits=[dict(op='addInteraction', sequence=4, actorId=1002647, define='ACTOR5', listenerRow=14, headScene=19, confidence='join', startsQuestBattle=29),
                       dict(op='removeNoScene', sequence=4, actorId=1002647),
                       dict(op='setPlayPlan', sequence=3, actorId=1002648, scenes=[17], reason='19 is the seq-4 QB prompt, not a follow-up of the seq-3 scene')],
        speakerAlignmentProposal=dict(
            label='INFERRED (not applied: steps 2/3 stay order-dp)',
            basis='IsAcceptEvent branch order mapped onto scenes 3..26 so that every scene with a speaker key meets its actor; it fits all 12 speaker scenes (3,4,5,6,7,11,13,14,17,19,20,23); the split of empty scenes 8-10 between seq 2 ACTOR7/8 and seq 3 ACTOR4 is not determined',
            seq2={'ACTOR2': 3, 'ACTOR3': 4, 'ACTOR4': 5, 'ACTOR5': 6, 'ACTOR6': 7, 'ACTOR7': 8, 'ACTOR8': 9},
            seq3={'ACTOR4': [10, 11, 12], 'ACTOR3': 13, 'ACTOR6': 14, 'ACTOR7': 15, 'ACTOR8': 16, 'ACTOR5': 17},
            seq4={'ACTOR5': [18, 19], 'ACTOR6': 20, 'ACTOR7': 21, 'ACTOR8': 22, 'ACTOR3': 23, 'EOBJECT0': [24, 25, 26]},
            note='the generator map is shifted against the speakers (seq 3 ACTOR4 -> 13 SEVRIN, ACTOR3 -> 14 IREZUMI, ACTOR6 -> 17 SOZAIRARZAI); 18 is an empty handler before 19'),
        closedBecause=['closed capability quest-battle', 'steps [1, 2, 3, 5] still order-dp', 'seq 4 EObj 2001734 (cutscene 26) placement unknown',
                       'other seq-4 repeat talkers (ACTOR3/6/7/8) remain in noScene'],
        live='66005 seq 4: talk to 索扎伊・拉扎伊 (134, Level 3949674); expect her line + the quest-battle 29 YesNo prompt (scene 19).')

    # ---------------- 66260 克拉克希奧的決心: "steps [3] have no scene mapping"
    q = copy.deepcopy(defs[66260])
    s0, s2, s3 = step(q, 0), step(q, 2), step(q, 3)
    s0['scenes'] = [scene_flags(0, offer=True), scene_flags(90, accepted=True)]
    s0['interactions'][0]['playPlan'] = [dict(scene=0, playAfter=None, when=None),
                                         dict(scene=90, playAfter=0, when=dict(returnIndex=0, op='==', value=1, meaning='offer accepted'))]
    s0['interactions'][0]['hasCutscene'] = False
    s2['scenes'] = [scene_flags(3)]
    s2['interactions'][0]['playPlan'] = [dict(scene=3, playAfter=None, when=None)]
    s2['interactions'][0]['startsQuestBattle'] = None
    s3['targetEnpc'] = [dict(enpcBaseId=1002998, name='克拉克希奧', territoryId=152, levelRow=3853930, position=[-283.916, 12.378, -39.365],
                             evidence='client-layout (npcs/152.json instance 3853930, layer QST_SUBFST091_001, quest-gated 66260) + client-sheet Level')]
    s3['scenes'] = [scene_flags(4)]
    s3['interactions'] = [i for i in s3['interactions'] if i['headScene'] != 90]
    s3['interactions'].insert(0, interaction(1002998, '克拉克希奧', 'talk', 4, 'reference', qb=qb_ref(57),
                                             basis=['client-lua-static: scene 4 = FadeOut + YesNoQuestBattle(QUESTBATTLE0 = 57), no speaker',
                                                    'client-sheet: QuestListenerParams[2] = 1002998 at seq 3 (the only ENpc listener of seq 3)',
                                                    'reference: Sapphire GaiUsa201.cpp Actor2 "Claxio (QuestBattle)" seq 3 -> Scene00004 (commented) / QB 57']))
    drop_gate(q, 'steps [3] have no scene mapping')
    q['questBattles'][0]['placementCandidate'] = dict(afterSeq=3, label='INFERRED', basis='scene 4 YesNoQuestBattle on 克拉克希奧 1002998 at seq 3 (this lane)')
    out[66260] = dict(
        result='RESOLVED', definition=q,
        missingDatum=dict(gate='steps [3] have no scene mapping', label='INFERRED',
                          resolution='seq 3 克拉克希奧 (1002998, quest-layer NPC at Level 3853930) plays scene 4, the quest-battle 57 prompt; '
                                     'scene 4 was wrongly chained after seq 2 科姆希奧. Scene 90 is the accept scene (SEQ_0_ACTOR0_LQ), '
                                     'not the seq-3 EObj 2000983 scene.',
                          evidence=['data/story/scenes/66260.json defines SEQ_0_ACTOR0_LQ = 90, QUESTBATTLE0 = 57; scene 90 has QuestAccepted; scene 4 has YesNoQuestBattle',
                                    'IsAcceptEvent SEQ_3 branches: ACTOR2 (1002998), EOBJECT0, EOBJECT1, EOBJECT2',
                                    'Quest 66260 QuestListenerParams[2] = 1002998 seq 3 (sheet Quest); Level 3853930 Object 1002998 Territory 152 (sheet Level)',
                                    'data/original-client/npcs/152.json: 1002998 instance 3853930, layer QST_SUBFST091_001, spawn quest-gated [66260]',
                                    'reference only (Sapphire 3.3): GaiUsa201.cpp Seq0Actor0Lq = 90; Actor2 seq 3 -> Scene00004 -> createAndJoinQuestBattle(57)']),
        questBattleEntry=dict(questBattleId=57, seq=3, actorId=1002998, actor='克拉克希奧', scene=4, confidence='reference',
                              replaces=dict(seq=2, actor='科姆希奧', scene=4, confidence='join')),
        sceneMapEdits=[dict(op='addInteraction', sequence=3, actorId=1002998, define='ACTOR2', listenerRow=2, headScene=4, confidence='reference', startsQuestBattle=57),
                       dict(op='removeNoScene', sequence=3, actorId=1002998),
                       dict(op='removeInteraction', sequence=3, actorId=2000983, headScene=90, reason='90 = SEQ_0_ACTOR0_LQ (accept scene)'),
                       dict(op='setPlayPlan', sequence=0, actorId=1000580, scenes=[0, 90]),
                       dict(op='setPlayPlan', sequence=2, actorId=1000580, scenes=[3])],
        closedBecause=['closed capability quest-battle', 'seq 3 EObj 2002270 / 2000723 / 2000983 have no placement; 2000983 has no scene (candidates 7-10, empty handlers)'],
        live='66260 seq 3: talk to 克拉克希奧 at (-283.9, 12.4, -39.4) in 152; expect the quest-battle 57 YesNo prompt (scene 4).')

    # ---------------- 65959 臨時護衛: "kill target BNpcBase 130 has no BNpcName"
    q = copy.deepcopy(defs[65959])
    s7 = step(q, 7)
    n = 0
    for k in s7['kills']:
        if k['bnpcBaseId'] == 130:
            k['bnpcNameId'], k['name'] = 3342, '蛻皮蝙蝠'
            k['nameEvidence'] = ('pack-reference INFERRED: AkuTrack battle_npc_observations base 130 / name 3342 observed at the Level 5607530 point '
                                 '(distance 0.0 m; all 4 observations of 3342 within 12.1 m of it); BNpcName 3342 Column0 = 蛻皮蝙蝠')
            k['nameBindingLabel'] = 'INFERRED'
            n += 1
    assert n == 2
    q['gates'] = [g for g in q['gates'] if g != 'kill target BNpcBase 130 has no BNpcName']
    out[65959] = dict(
        result='RESOLVED', definition=q,
        killBinding=dict(questId=65959, seq=7, bnpcBaseId=130, layoutLevelRow=5607530, bnpcNameId=3342, name='蛻皮蝙蝠', label='INFERRED',
                         placementEvidence='Level 5607530: Object 130, Type 9, Territory 153, (93.226, 22.141, 178.035), radius 6 (sheet Level)',
                         nameEvidence='AkuTrack observation (pack-reference, not TC 7.3 truth): base 130 + nid 3342 "Snakemolt bat" at (93.2, 22.1, 178.0) in zone 153; '
                                      '3342 has 4 observations, all within 12.1 m of the Level point; base 130 elsewhere in 153 is 112 狐蝠 / 171 小狐蝠 (field kalongs)',
                         modelEvidence='not checked (BNpcBase/ModelChara are not used for the name, per AGENTS)'),
        missingDatum=dict(gate='kill target BNpcBase 130 has no BNpcName', label='INFERRED',
                          resolution='BNpcBase 130 at Level 5607530 (蛇蛻林 watch point, seq 7) = BNpcName 3342 蛻皮蝙蝠.',
                          evidence=['Quest 65959 QuestListenerParams[12], [13] = 130 at seq 7 (sheet Quest); Level 5607530 Object 130 (sheet Level)',
                                    'BNpcName 3342 Column0 蛻皮蝙蝠 (sheet BNpcName)',
                                    AKU + ' (4 rows nid 3342 base 130 zone 153; nearest 0.0 m)',
                                    'seq 6/7 journal: 蛇蛻林 (the place name the BNpcName carries); work/codex/kill-binding/report.md row 33 listed 112 / 171 / 3342 as candidates without a position test']),
        closedBecause=['closed capability event-enemies (FrontServedCapabilities)'],
        live='65959 seq 7 at 蛇蛻林 (153, near 93, 22, 178): the spawned enemies must show the name 蛻皮蝙蝠 and the kill must tick ToDo 6.')

    # ---------------- 66751 食人莊園: "receiver ENpc 2003023 (莊園大門) is not in the placement files (territory 148)"
    q = copy.deepcopy(defs[66751])
    q['receiver'] = dict(q['receiver'], kind='EObj', instanceId=4515177, layer='QST_SubCts101',
                         evidence='client-sheet (Level 4515177 Object 2003023, EObjName) + client-layout (npcs/148.json eobjs instance 4515177)')
    q['gates'] = [g for g in q['gates'] if not g.startswith('receiver ENpc 2003023')]
    if 'eobj-interact' not in q['capabilities']:
        q['capabilities'] = sorted(q['capabilities'] + ['eobj-interact'])
    out[66751] = dict(
        result='RESOLVED', definition=q,
        missingDatum=dict(gate='receiver ENpc 2003023 (莊園大門) is not in the placement files (territory 148)', label='MEASURED',
                          resolution='the receiver is an EObj, not an ENpc: 莊園大門 2003023 is placed by layout instance 4515177 (layer QST_SubCts101) in '
                                     'territory 148; the generator only searched the ENpc placements. The report (seq 255) is an EObj interaction.',
                          evidence=['Quest 66751 QuestListenerParams[1] = 2003023 seq 255 (sheet Quest)',
                                    'Level 4515177: Object 2003023, Type 45, Territory 148, (-576.115, 68.156, 69.422) (sheet Level); EObjName 2003023 = 莊園大門',
                                    'data/original-client/npcs/148.json eobjs: 2003023 instance 4515177 layer QST_SubCts101 questUses 66751 seq 255']),
        closedBecause=['policy gate: not an MSQ or class/job quest (group unlock:dungeon-unlock)', 'capability eobj-interact (report on an EObj) is not served',
                       'the dungeon unlock itself (a duty row) is not handled here'],
        live='66751 seq 255: interact with 莊園大門 at (-576.1, 68.2, 69.4) in 148; expect report scene 4 and the reward window.')

    # ---------------- OPEN
    open_ = [
        dict(questId=65887, name='圍困之危', gate='steps [3] have no scene mapping', result='PARTIAL',
             found=['MEASURED: scene 4 (GLADIATOR_000_200) is the seq-2 強壯的劍術士 line (same text as scene 15, the seq-3 one); the generator attached it to the corpse 1002323',
                    'MEASURED: IsAcceptEvent SEQ_3: ACTOR4 1002322 (UI8AL), ACTOR5 1002323 (UI8BH), ACTOR6 1002324 (UI8BL), then ACTOR2 -> 14, ACTOR3 -> 15; the corpse scenes lie in 5..13 (nine empty handlers)',
                    'INFERRED: three scenes per corpse in script order (5-7 ACTOR4, 8-10 ACTOR5, 11-13 ACTOR6); EVENT_ACTION_SEARCH (1) defined; ITEM0-2 2000420 / 2000421 / 2000433 handed over at seq 4 (scene 16 NpcTrade)'],
             missing='which of the three empty scenes per corpse the server plays (no Sapphire script for ClsThm200 in the local pack); quest battle 41 entry',
             live='65887 seq 3 at 豐饒神井 (140): investigate corpse 1002322; record the event action shown and the scene number the client acknowledges, and whether UI8AL ticks.'),
        dict(questId=70058, name='超越幻想，究極武器', gate='steps [6] have no scene mapping', result='OPEN',
             found=['MEASURED: seq 6 listeners: 1039201 拉哈布雷亞 (QuestListenerParams[24]), 1006669, 1006670, 2002544, 2012580; ToDo "打倒無影拉哈布雷亞"',
                    'MEASURED: scene 30 plays CUT_SCENE_CONTENT_31 (123) and the staff roll (124-131, 296, PlayStaffRoll, PlayToBeContinued)',
                    'INFERRED candidate: seq 6 拉哈布雷亞 -> scene 30 (the generator gave 30 to 畢格斯 by order); IsAcceptEvent counts (38 branches incl. territory/player branches) do not map 1:1 onto scenes'],
             missing='seq 6 scene dispatch inside instance territory 1053; quest battle 5061 / instance 20082 entry; covered by duty lane duty-2 for the instance data',
             live='70058 seq 6 inside 1053: after 拉哈布雷亞 is defeated, record which scene the client plays (expect 30, the staff roll) and the seq after it.'),
    ]
    return out, open_


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo-root', default='D:/Download/remake')
    ap.add_argument('--stage', default=str(HERE / 'stage'))
    a = ap.parse_args()
    repo, stage = Path(a.repo_root), Path(a.stage)
    head = subprocess.run(['git', '-C', str(repo), 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
    res, open_ = build(repo)
    base = stage / REL
    base.mkdir(parents=True, exist_ok=True)
    files = {}
    for qid, r in sorted(res.items()):
        doc = dict(schema='e27-gap-data-2/1', lane=LANE, questId=qid, name=r['definition']['name'], nativeId=r['definition']['nativeId'], closed=True)
        doc.update({k: v for k, v in r.items() if k != 'definition'})
        doc['definition'] = r['definition']
        files['%d.json' % qid] = jtext(doc)
    reg = dict(schema='e27-gap-data-2-register/1', lane=LANE, baselineHead=head,
               selection=('work/codex/arr-base/quest-status.json, status != 等實機, reason matching /no scene mapping|no BNpcName|spawn group|not placed|placement/, '
                          'sorted by quest id (75 entries); slice 2 of 6 = index %% 6 == 1'),
               slice=SLICE,
               covered=[dict(questId=k, lane=v[0], file=v[1]) for k, v in sorted(COVERED.items())],
               resolved=[dict(questId=k, name=res[k]['definition']['name'], result=res[k]['result'], label=res[k]['missingDatum']['label'],
                              file='%s/%d.json' % (REL, k), closed=True, closedBecause=res[k]['closedBecause']) for k in sorted(res)],
               open=open_,
               merge=['resolved files are inert: nothing reads e27-gap-data-2/ until merged',
                      '65645: append introTourRow to intro-tour.json quests (rebuild work/e26/tools/build_intro_tour.py with limsa quests [65644, 65645] once 65645 is in playable.json) and the definition to playable.json',
                      '65697 / 66005 / 66260: apply sceneMapEdits to scenes/<id>.json and questBattleEntry to quest-battles/index.json (entry seq/actor)',
                      '65959: add killBinding to kill-bindings-e25d.json; then run tools/job_audit/check_enemy_names.py once an encounter is generated',
                      '66751: receiver placement is the EObj table; the generator gate should accept EObj receivers',
                      'rerun check_gap_data_2.py --merged after merging'])
    files['register.json'] = jtext(reg)
    files['check_gap_data_2.py'] = (HERE / 'check_gap_data_2.py').read_text(encoding='utf-8')
    for name, text in files.items():
        (base / name).write_text(text, encoding='utf-8', newline='\n')
    # patch: new files only
    parts = []
    for name in sorted(files):
        lines = files[name].split('\n')
        assert lines[-1] == ''
        lines = lines[:-1]
        p = '%s/%s' % (REL, name)
        parts.append('diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n' % (p, p, p, len(lines))
                     + ''.join('+%s\n' % l for l in lines))
    (HERE / 'gap-data-2.patch').write_text(''.join(parts), encoding='utf-8', newline='\n')
    print('staged %d files under %s; patch %s' % (len(files), base, HERE / 'gap-data-2.patch'))


if __name__ == '__main__':
    main()
