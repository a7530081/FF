"""E27 lane gap-order-4: build the order-gate definitions of data/original-client/quests/e27-gap-order-4/ (read-only inputs, writes only the out dir).

Run:  python -I -B -X utf8 data/original-client/quests/e27-gap-order-4/build_gap_order_4.py [out_dir]     (default out_dir: this folder)

Inputs (read-only; nothing is rescanned or re-extracted):
  data/original-client/quests/definitions-e25d.json    quest objects (client-sheet names, placements, steps, rewards, gates)
  data/original-client/quests/scenes/<id>.json         scene maps (descriptors, listener rows, confidence)
  data/story/scenes/<id>.json                          decoded client quest Lua (static decode, never executed)
Output per quest: <id>.json (definitions-e25d object + an `e27gap4` block) and scenes/<id>.json (scene map + `e27gap4`), and register.json.

What changes against the shared files: only the (sequence, actor) -> scene bindings listed in BINDINGS. Each replaces an order-dp (order
only) binding, or fills a listener row the shared alignment left without a scene. Evidence tiers are kept apart in every `basis` entry:
  MEASURED   = read from the decoded script (file, scene, speaker key, hook condition) or from a sheet
  INFERRED   = reasoning over MEASURED facts (one-to-one order in a block of listener rows, speaker-key family order, elimination, equivalence)
  REFERENCE  = SapphireServer 3.3 quest script (reference tier, NOT TC 7.3, NOT the client); only ever an extra, never the pin
ENGINEERING DATA ONLY: nothing here was played in the original client; no binding is a client result.
"""
import collections
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('E27G4_ROOT') or os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))   # repo root (read only)
QDIR = os.path.join(ROOT, 'data', 'original-client', 'quests')
LUA = os.path.join(ROOT, 'data', 'story', 'scenes')
LANE = 'e27-gap-order-4'
ANY = {'returnIndex': None, 'op': 'any', 'value': None, 'meaning': 'after the previous scene returns'}

EQ = ('INFERRED equivalence: every candidate scene of this listener group is an empty handler (decoded script: only return), '
      'so whichever number the client requests plays the same and the step advances by the rules counter, not by the scene')

# op 'rebind': (seq, actorId) -> new scenes.  op 'create': a listener row the shared alignment left without a scene.  op 'relabel': scenes unchanged.
BINDINGS = {
    65603: {'ops': [
        {'op': 'relabel', 'seq': 2, 'all': True, 'confidence': 'order-exact',
         'basis': ['MEASURED data/story/scenes/65603.json: scenes 2-25 are empty handlers (return only); the shared map binds the 16 EObj listener rows of seq 2 (8 EObj bases x 2 rows) to 2,3,4,13-25',
                   EQ, 'REFERENCE Sapphire 3.3 onEObjHit: Eobject0..7 -> scenes 2..9 (also empty here)']}],
        'live': ['seq 2: hit one 弓術用的靶子 (Heavy Shot) and read which scene number the client requests and whether the hit is an EventAction interact or a skill hit (class-ARC lane question 1)']},
    65665: {'ops': [
        {'op': 'rebind', 'seq': 1, 'actorId': 1000465, 'scenes': [2], 'confidence': 'order-exact',
         'basis': ['MEASURED data/story/scenes/65665.json: speaker key ALESTAN occurs only in scenes 2 (text _000_20..23) and 24 (_000_130..133); ALESTAN has exactly two listener rows (seq 1 row 0, seq 5 row 10)',
                   'INFERRED: two rows, two scenes, text-key numbers ascending in row order: seq 1 = scene 2, seq 5 = scene 24 (also first meeting vs report after the battle by text)']},
        {'op': 'create', 'seq': 2, 'actorId': 1000512, 'row': 1, 'define': 'ACTOR2', 'scenes': [4], 'confidence': 'order-exact',
         'basis': ['MEASURED hooks.IsAcceptEvent: SEQ_2 lists ACTOR2..ACTOR7 in this order; the shared listener rows are 0 and 2-11 (row 1 is the gap) and 1000512 is the only talk actor without a scene',
                   'MEASURED scenes 4,7,10,13,16 carry speaker keys KIKOKUA,KIKOKUB,KIKOKUC,CONJURERA,CONJURERB (text keys _30.._39, ascending)',
                   'INFERRED: 5 actors ACTOR2..ACTOR6 <-> 5 key scenes in ascending order (the A/B/C letter follows the define order; KIKOKU = 鬼哭 matches the names of ACTOR2-4, CONJURER matches 幻術士 of ACTOR5-6)',
                   'REFERENCE Sapphire 3.3 onTalk Actor2 seq2 -> scene 4']},
        {'op': 'rebind', 'seq': 2, 'actorId': 1000513, 'scenes': [7], 'confidence': 'order-exact',
         'basis': ['same group as 1000512: ACTOR3 is the second of five in IsAcceptEvent order; scene 7 is the second key scene (KIKOKUB)', 'REFERENCE Sapphire 3.3 Actor3 -> 7']},
        {'op': 'rebind', 'seq': 2, 'actorId': 1000514, 'scenes': [10], 'confidence': 'order-exact',
         'basis': ['ACTOR4 third of five; scene 10 third key scene (KIKOKUC)', 'REFERENCE Sapphire 3.3 Actor4 -> 10']},
        {'op': 'rebind', 'seq': 2, 'actorId': 1000515, 'scenes': [13], 'confidence': 'order-exact',
         'basis': ['ACTOR5 fourth of five; scene 13 fourth key scene (CONJURERA)', 'REFERENCE Sapphire 3.3 Actor5 -> 13']},
        {'op': 'rebind', 'seq': 2, 'actorId': 1000516, 'scenes': [16], 'confidence': 'order-exact',
         'basis': ['ACTOR6 fifth of five; scene 16 fifth key scene (CONJURERB)',
                   'REFERENCE Sapphire 3.3 onTalk writes scene 13 for Actor6 as well (a copy of the Actor5 block); that contradicts the key family, so Sapphire is not used here']},
        {'op': 'rebind', 'seq': 2, 'actorId': 1000740, 'scenes': [18], 'confidence': 'order-exact',
         'basis': ['MEASURED IsAcceptEvent: SEQ_2 also lists ACTOR7 (always accepted), SEQ_3 lists it again (refused once UI8AL >= 1)',
                   'MEASURED scene 18 is the last key scene (CONJURERC, text _100_39: 「我……沒事……請你……先救其他人……」); scene 19 is the YesNoQuestBattle',
                   'INFERRED: the text tells the player to rescue the others first, which fits seq 2 (before the 5 talks); the structure-pinned seq 3 binding [18, 19] is left unchanged',
                   'REFERENCE Sapphire 3.3 Actor7 seq 2 -> 18, seq 3 -> 19']},
        {'op': 'rebind', 'seq': 5, 'actorId': 1000465, 'scenes': [24], 'confidence': 'order-exact',
         'basis': ['see seq 1 ALESTAN: scene 24 is the second ALESTAN scene (report after the battle), text _000_130..133']},
        {'op': 'trim', 'seq': 3, 'actorId': 1000740, 'drop': [18], 'confidence': 'order-exact',
         'basis': ['MEASURED scene 19 is the only YesNoQuestBattle scene of the script; scene 18 is now bound to the same actor at seq 2 (key CONJURERC) and is dropped from the seq 3 chain [18, 19] (chain-trim: the shared alignment chained the battle prompt after the previous row)',
                   'MEASURED IsAcceptEvent: SEQ_3 ACTOR7 is refused once UI8AL >= 1, i.e. the seq 3 listener opens once: the prompt',
                   'REFERENCE Sapphire 3.3 Actor7 seq 3 -> 19']}],
        'live': ['seq 2 talk to the injured 負傷的魔道士 before the other five: does the client request scene 18? At seq 3: only the quest battle prompt 19, or 18 then 19?',
                 'seq 4 quest battle (QB, 5020000): entry scene number is not in the listener rows (stays OPEN)']},
    65697: {'ops': [
        {'op': 'rebind', 'seq': 1, 'actorId': 1000476, 'scenes': [1], 'confidence': 'order-exact',
         'basis': ['MEASURED IsAcceptEvent SEQ_1: ACTOR1, ACTOR2, ACTOR3 in this order (萊奧代爾, 伯納德, 尤蒙德); scenes 1,2,3 carry keys LAODAIRE, BERNARD, EWMOND (text _11.._13, _21.._23, _31.._33)',
                   'INFERRED: three actors <-> three key scenes in ascending order; BERNARD is the same name as 伯納德 and the other two keys follow the define order',
                   'REFERENCE Sapphire 3.3 Actor1 -> 1, Actor2 -> 2, Actor3 -> 3']},
        {'op': 'rebind', 'seq': 1, 'actorId': 1000483, 'scenes': [2], 'confidence': 'order-exact', 'basis': ['see 1000476: second of three, key BERNARD']},
        {'op': 'rebind', 'seq': 1, 'actorId': 1000484, 'scenes': [3], 'confidence': 'order-exact', 'basis': ['see 1000476: third of three, key EWMOND']},
        {'op': 'trim', 'seq': 2, 'actorId': 1000471, 'drop': [5], 'confidence': 'join',
         'basis': ['MEASURED data/story/scenes/65697.json speakers.LUQUELOT: name 呂凱洛 (R2 QuestOffer scene -> quest issuer); ACTOR0 is 呂凱洛; scene 4 speaks LUQUELOT/KEITHA',
                   'chain-trim: scene 5 (the only YesNoQuestBattle) is bound to listener row 4 (ACTOR4 seq 3, a gap row) below, so it leaves the seq 2 chain [4, 5]']},
        {'op': 'create', 'seq': 3, 'actorId': 1003002, 'row': 4, 'define': 'ACTOR4', 'scenes': [5], 'confidence': 'order-exact',
         'basis': ['MEASURED IsAcceptEvent: SEQ_3 lists ACTOR4 (庫普魯・叩波); the shared listener rows are 0-3 and 5-10, so row 4 is the gap and 1003002 the only talk actor without a scene',
                   'MEASURED scene 5 is the only YesNoQuestBattle scene of the script; scenes 6-10 that follow are empty handlers (rows 5, 6 and the rest)',
                   'INFERRED: the gap row takes the one remaining non-empty scene (rows 0-3 -> scenes 1-4, row 4 -> 5)',
                   'REFERENCE Sapphire 3.3 onTalk Actor4 seq 3 -> 5; the independent lane gap-data-2 (STATUS, 65697) reached the same binding from the same script']},
        {'op': 'relabel', 'seq': 3, 'all': True, 'confidence': 'order-exact', 'basis': [EQ]},
        {'op': 'rebind', 'seq': 4, 'actorId': 1003002, 'scenes': [11], 'confidence': 'order-exact',
         'basis': ['MEASURED key KUPULUKOPO occurs only in scene 11 (text _071.._074); the candidate names of the unresolved keys are 萊奧代爾, 伯納德, 尤蒙德, 庫普魯・叩波',
                   'INFERRED by elimination: after LAODAIRE/BERNARD/EWMOND are taken in define order, 庫普魯・叩波 (ACTOR4) is the only actor left for KUPULUKOPO',
                   'REFERENCE Sapphire 3.3 Actor4 seq 4 -> 11']},
        {'op': 'relabel', 'seq': 4, 'actorId': 2000053, 'confidence': 'order-exact', 'basis': [EQ]}],
        'clearGates': ['quest battle 14: entry only at order-dp (owner check)'],
        'live': ['seq 3: talk to 庫普魯・叩波: does the client request scene 5 and show the quest battle 14 prompt? (the shared map had chained 5 after the seq 2 scene 4)']},
    65824: {'ops': [
        {'op': 'rebind', 'seq': 2, 'actorId': 1002296, 'scenes': [4], 'confidence': 'order-exact',
         'basis': ['MEASURED key NPCA occurs in scene 1 (with POP_MESSAGE) and scene 4 (12 lines: 「我走在路上，突然糊里糊塗地被人問……然後就被襲擊了」); candidates of NPCA are 懦弱的劍術士, 布魯斯',
                   'INFERRED: ACTOR1 has two listener rows (seq 1 row 0, seq 2 row 3) and NPCA two scenes in ascending order: seq 1 = 1 (before the fight), seq 2 = 4 (after it, he explains)']},
        {'op': 'rebind', 'seq': 4, 'actorId': 1003945, 'scenes': [8], 'confidence': 'order-exact',
         'basis': ['MEASURED key BRUCE (scene 8: 「現在先在此等待敵人出現」, the wait step) and BRUCE_000_AFTER (scene 9: 「幹得好！……快回去領表揚」); the two BRUCE scenes belong to the two listener rows of ACTOR2 (seq 4 row 6, seq 5 row 7)',
                   'INFERRED: ascending scene number = ascending sequence; the texts agree (wait, then thanks)']},
        {'op': 'rebind', 'seq': 5, 'actorId': 1003945, 'scenes': [9], 'confidence': 'order-exact', 'basis': ['see seq 4 BRUCE: scene 9 is BRUCE_000_AFTER']}],
        'live': ['kill counter policy (3.3 reference counts 2, the TC todo says 1) is a separate data gate and is not touched here']},
    65872: {'ops': [
        {'op': 'rebind', 'seq': 1, 'actorId': 1003816, 'scenes': [2], 'confidence': 'order-exact',
         'basis': ['MEASURED data/story/scenes/65872.json: scene 2 is the only scene with YesNoQuestBattle(QUESTBATTLE0) (quest battle 39); the other non-empty scenes are 0 (offer), 1 (accepted) and 9 (reward)',
                   'INFERRED: the one talk actor with a real scene (ACTOR1 波德溫, listener row 0) takes the one remaining non-empty scene']},
        {'op': 'create', 'seq': 1, 'actorId': 1004307, 'row': 1, 'define': 'ACTOR2', 'scenes': [3], 'confidence': 'order-exact', 'completes': False,
         'basis': [EQ, 'MEASURED shared listener rows are 0, 6, 7: rows 1-5 are the gap for the five noScene actors ACTOR2-6 (1004307-1004311); scenes 3-7 are five empty handlers']},
        {'op': 'create', 'seq': 1, 'actorId': 1004308, 'row': 2, 'define': 'ACTOR3', 'scenes': [4], 'confidence': 'order-exact', 'completes': False, 'basis': [EQ]},
        {'op': 'create', 'seq': 1, 'actorId': 1004309, 'row': 3, 'define': 'ACTOR4', 'scenes': [5], 'confidence': 'order-exact', 'completes': False, 'basis': [EQ]},
        {'op': 'create', 'seq': 1, 'actorId': 1004310, 'row': 4, 'define': 'ACTOR5', 'scenes': [6], 'confidence': 'order-exact', 'completes': False, 'basis': [EQ]},
        {'op': 'create', 'seq': 1, 'actorId': 1004311, 'row': 5, 'define': 'ACTOR6', 'scenes': [7], 'confidence': 'order-exact', 'completes': False, 'basis': [EQ]},
        {'op': 'relabel', 'seq': 1, 'actorId': 2001852, 'confidence': 'order-exact', 'basis': [EQ]}],
        'clearGates': ['quest battle 39: entry only at order-dp (owner check)'],
        'live': ['seq 1: talk to 波德溫: does the client request scene 2 and ask the quest battle question (QB 39)?']},
    65888: {'ops': [
        {'op': 'rebind', 'seq': 2, 'actorId': 1002307, 'scenes': [2], 'confidence': 'order-exact',
         'basis': ['MEASURED IsAcceptEvent SEQ_2: ACTOR2, ACTOR3, ACTOR4; scenes 2/4/6 are the first scenes of the key pairs AKUMAA (text _20,_21), AKUMAB (_32,_34), AKUMAC (_36,_38), each followed by one short scene (3,5,7: _200,_205,_210)',
                   'MEASURED scenes 10,11,12 repeat the text keys _200,_205,_210 of scenes 3,5,7 (same text, same speaker key)',
                   'INFERRED: listener rows 1-3 (seq 2) take the blocks (2,3), (4,5), (6,7) in order, rows 5-7 (seq 3) take 10, 11, 12 after the trade scenes 8, 9 of row 4; the shared map put seq 2 on 5,6,7 and left 2,3,4 unused']},
        {'op': 'rebind', 'seq': 2, 'actorId': 1002308, 'scenes': [4], 'confidence': 'order-exact', 'basis': ['see ACTOR2: second block, key AKUMAB']},
        {'op': 'rebind', 'seq': 2, 'actorId': 1002309, 'scenes': [6], 'confidence': 'order-exact', 'basis': ['see ACTOR2: third block, key AKUMAC']},
        {'op': 'rebind', 'seq': 3, 'actorId': 1002307, 'scenes': [10], 'confidence': 'order-exact', 'basis': ['see seq 2: scene 10 repeats scene 3 (key AKUMAA _200)']},
        {'op': 'rebind', 'seq': 3, 'actorId': 1002308, 'scenes': [11], 'confidence': 'order-exact', 'basis': ['scene 11 repeats scene 5 (AKUMAB _205)']},
        {'op': 'rebind', 'seq': 3, 'actorId': 1002309, 'scenes': [12], 'confidence': 'order-exact', 'basis': ['scene 12 repeats scene 7 (AKUMAC _210)']},
        {'op': 'create', 'seq': 5, 'actorId': 1002310, 'row': 9, 'define': 'ACTOR5', 'scenes': [15], 'confidence': 'join',
         'basis': ['MEASURED scene 15: speaker key COCOBUKI (speakers.COCOBUKI name 可可布奇, R3 QuestReward scene -> quest target) with the YesNoQuestBattle; ACTOR5 (1002310) is named 可可布奇 in the ENpcResident sheet and is the only talk actor of seq 5 with that name',
                   'MEASURED shared listener rows are 0-8 and 10-15; row 9 is the gap for the only noScene talk actor 1002310; rows 10-13 are scenes 16-19 (COCOBYGO, COCOBANI, COCOBEZI, COCOBOHA)',
                   'INFERRED: row 9 takes scene 15, the scene directly before 16; the structure-pinned seq 4 chain [13, 14, 15] is left as it is']},
        {'op': 'trim', 'seq': 4, 'actorId': 1001709, 'drop': [15], 'confidence': 'structure',
         'basis': ['chain-trim: scene 15 (COCOBUKI, the only YesNoQuestBattle) is bound to ACTOR5 at seq 5 above, so it leaves the seq 4 chain [13, 14, 15]; scenes 13 (trade) and 14 stay as the shared map has them (confidence unchanged)']},
        {'op': 'rebind', 'seq': 5, 'actorId': 1002312, 'scenes': [17], 'confidence': 'order-exact',
         'basis': ['MEASURED keys COCOBANI, COCOBEZI, COCOBOHA occur once each in scenes 17, 18, 19 (text _111.._113); the actors are 可可巴尼, 可可貝吉, 可可博哈 in define order ACTOR7, ACTOR8, ACTOR9',
                   'INFERRED: one-to-one in ascending order; the key spells the name (BANI, BEZI, BOHA)']},
        {'op': 'rebind', 'seq': 5, 'actorId': 1002313, 'scenes': [18], 'confidence': 'order-exact', 'basis': ['see 1002312: COCOBEZI']},
        {'op': 'rebind', 'seq': 5, 'actorId': 1002314, 'scenes': [19], 'confidence': 'order-exact', 'basis': ['see 1002312: COCOBOHA']},
        {'op': 'relabel', 'seq': 5, 'actorId': 2001757, 'confidence': 'order-exact', 'basis': [EQ]}],
        'live': ['seq 2: talk to each 妖異學者 once: is the first scene the long one (2/4/6)? Then talk again at seq 3: 3/5/7 or 10/11/12?',
                 'seq 5: does 可可布奇 (1002310) open scene 15 (the trial prompt)?']},
    66216: {'ops': [
        {'op': 'relabel', 'seq': 2, 'all': True, 'confidence': 'order-exact',
         'basis': ['MEASURED data/story/scenes/66216.json: scenes 5 and 6 are identical (YesNoQuestBattle(QUESTBATTLE0), Skip, FadeOut, return result 0); scenes 7-10 and 15-18 are empty handlers; the shared map binds 飛空艇乘務員 to 6 and the two EObj rows to 17, 18',
                   'INFERRED equivalence: whichever of 5/6 (or 17/18) the client requests, the same thing plays',
                   'REFERENCE Sapphire 3.3 Actor4 seq 2 -> scene 5 (commented out in the emulator, QuestBattle unimplemented)']}],
        'live': ['seq 2: talk to 飛空艇乘務員: scene 5 or 6 (both are the same prompt)']},
    66246: {'ops': [
        {'op': 'rebind', 'seq': 1, 'actorId': 1000766, 'scenes': [2], 'confidence': 'order-exact',
         'basis': ['MEASURED data/story/scenes/66246.json: only two actors (ACTOR0 羅爾佛・霍桑 issuer, ACTOR1 羅莎・霍桑); scene 2 is the only talk scene that is neither offer/accepted nor reward (speaker key ROSA)',
                   'INFERRED by elimination: ACTOR1 is the only non-issuer actor and scene 2 the only remaining talk scene; REFERENCE Sapphire 3.3 Actor1 seq 1 -> 2']}],
        'live': ['seq 1: talk to 羅莎・霍桑 and confirm scene 2']},
    66518: {'ops': [
        {'op': 'rebind', 'seq': 1, 'actorId': 1006521, 'scenes': [2], 'confidence': 'order-exact',
         'basis': ['MEASURED data/story/scenes/66518.json: only two actors (ACTOR0 威吉 issuer, ACTOR1 阿貝莉); scene 2 is the only talk scene that is neither offer/accepted nor reward (key ABELIE)',
                   'INFERRED by elimination; REFERENCE Sapphire 3.3 Actor1 seq 1 -> 2']}],
        'live': ['seq 1: talk to 阿貝莉 and confirm scene 2']},
    66603: {'ops': [
        {'op': 'rebind', 'seq': 2, 'actorId': 1007564, 'scenes': [5], 'confidence': 'order-exact',
         'basis': ['MEASURED key LOGEDANREL occurs only in scenes 5 (7 lines: 你問從伊修加爾德逃亡……) and 11 (6 lines: 什麼？你追的人沒有前往北部林區？); ACTOR2 洛熱當雷爾 has two listener rows (seq 2 row 2, seq 4 row 6)',
                   'INFERRED: two rows, two scenes, ascending: seq 2 = 5, seq 4 = 11; the story order agrees (ask, then Idristan, then report back)']},
        {'op': 'rebind', 'seq': 3, 'actorId': 1006375, 'scenes': [8], 'confidence': 'order-exact',
         'basis': ['MEASURED key IDRISTAN occurs only in scene 8; ACTOR3 伊德里斯唐 is the only actor with that listener (seq 3 row 4)', 'INFERRED by elimination']},
        {'op': 'rebind', 'seq': 4, 'actorId': 1007564, 'scenes': [11], 'confidence': 'order-exact', 'basis': ['see seq 2 LOGEDANREL: scene 11']},
        {'op': 'relabel', 'seq': 2, 'actorId': 2002421, 'confidence': 'order-exact', 'basis': [EQ]},
        {'op': 'relabel', 'seq': 3, 'actorId': 2002421, 'confidence': 'order-exact', 'basis': [EQ]}],
        'live': ['seq 4 EObj 2002421 is bound to scene 14 (POP_MESSAGE, not an empty handler): which listener opens it is not decided here']},
}

FLAG_CUTSCENE = 0x400 | 0x800 | 0x1


def lua_defines(lua):
    return {k: v.get('value') for k, v in lua['defines'].items() if isinstance(v, dict) and 'value' in v}


# port of work/lane-scenes scene_mapper.scene_info + build_scenes.role_of / scene_doc (same rules; self-checked against the shared map in build_quest)
def scene_info(sc, defines):
    steps = sc.get('steps', [])
    meth = [s.get('method') for s in steps]
    kinds = collections.Counter(s.get('kind') for s in steps)
    substantive = [s for s in steps if s.get('kind') not in ('return', 'wait', 'howto', 'scene_end', 'bgm', 'skip_control')]
    info = {'offer': kinds['quest_offer'] > 0, 'accepted': kinds['quest_accepted'] > 0, 'reward': kinds['quest_reward'] > 0,
            'completed': kinds['quest_completed'] > 0, 'trade': 'NpcTrade' in meth, 'battle': kinds['yes_no_battle'] > 0,
            'cutscene': kinds['cutscene'] > 0, 'fade': kinds['fade'] > 0, 'talk': kinds['talk'] + kinds['system_talk'],
            'empty': len(substantive) == 0, 'speakers': sorted({s['speakerKey'] for s in steps if s.get('speakerKey')}), 'cutIds': []}
    for s in steps:
        if s.get('kind') == 'cutscene':
            for a in s.get('args') or []:
                if isinstance(a, dict) and 'define' in a:
                    info['cutIds'].append({'define': a['define'], 'id': defines.get(a['define'])})
    return info


def role_of(x):
    if x['empty']:
        return 'empty-handler'
    if x['offer']:
        return 'offer'
    if x['accepted'] and not x['reward']:
        return 'accepted'
    if x['reward']:
        return 'reward'
    if x['completed']:
        return 'completed'
    if x['battle']:
        return 'quest-battle-prompt'
    if x['trade']:
        return 'item-hand-over'
    if x['cutscene']:
        return 'cutscene'
    if x['fade'] and not x['talk']:
        return 'fade-transition'
    if x['talk'] and x['speakers'] and all(t.startswith(('SYSTEM', 'POP_MESSAGE')) for t in x['speakers']):
        return 'system-message'
    if x['talk']:
        return 'talk'
    return 'other'


def scene_doc(sc, defines):
    x = scene_info(sc, defines)
    mc = collections.Counter(s.get('method') for s in sc.get('steps', []))
    d = {'scene': sc['scene'], 'role': role_of(x),
         'returns': [{'cond': s.get('condition'), 'args': json.dumps(s.get('args'), ensure_ascii=False)} for s in sc['steps'] if s.get('kind') == 'return'],
         'isCutscene': bool(x['cutscene']), 'cutscenes': x['cutIds'],
         'fadeOutWithoutFadeIn': bool(mc['FadeOut'] > mc['FadeIn'] + mc.get('WhiteFadeIn', 0)), 'hasFade': bool(x['fade']),
         'handsOverItems': bool(x['trade']), 'startsQuestBattle': None,
         'speakers': x['speakers'], 'talkLines': x['talk'], 'offer': x['offer'], 'accepted': x['accepted'],
         'reward': x['reward'], 'completed': x['completed'], 'empty': x['empty']}
    if x['battle']:
        raise SystemExit('scene %d starts a quest battle: copy its descriptor from the shared map instead' % sc['scene'])
    if x['cutscene'] or x['fade']:
        d['suggestedSceneFlags'] = {'value': FLAG_CUTSCENE if x['cutscene'] else 0, 'label': 'REFERENCE (Kawari SceneFlags); not measured on TC'}
    return d


# machine-checked facts the bindings rely on (verified by check_gap_order_4.py against the decoded scripts, not against this file)
#   keys:  {scene: speaker key that must be among the scene's speakers}   only: {key: exact list of scenes that carry the key}
#   battle: scenes that must contain a YesNoQuestBattle   identical: groups of scenes whose step lists must be identical   empty: scenes that must be empty handlers
CHECKS = {
    65603: {'empty': list(range(2, 26))},
    65665: {'battleOnly': True, 'keys': {2: 'ALESTAN', 4: 'KIKOKUA', 7: 'KIKOKUB', 10: 'KIKOKUC', 13: 'CONJURERA', 16: 'CONJURERB', 18: 'CONJURERC', 24: 'ALESTAN'},
            'only': {'ALESTAN': [2, 24], 'KIKOKUA': [4], 'KIKOKUB': [7], 'KIKOKUC': [10], 'CONJURERA': [13], 'CONJURERB': [16], 'CONJURERC': [18]}, 'battle': [19]},
    65697: {'battleOnly': True, 'keys': {1: 'LAODAIRE', 2: 'BERNARD', 3: 'EWMOND', 4: 'LUQUELOT', 11: 'KUPULUKOPO'}, 'only': {'KUPULUKOPO': [11], 'LAODAIRE': [1], 'BERNARD': [2], 'EWMOND': [3]},
            'battle': [5], 'empty': [6, 10, 14]},
    65824: {'keys': {1: 'NPCA', 4: 'NPCA', 8: 'BRUCE', 9: 'BRUCE_000_AFTER'}, 'only': {'NPCA': [1, 4], 'BRUCE_000_AFTER': [9]}},
    65872: {'battleOnly': True, 'battle': [2], 'empty': [3, 4, 5, 6, 7, 8], 'only': {}},
    65888: {'battleOnly': True, 'keys': {2: 'AKUMAA', 4: 'AKUMAB', 6: 'AKUMAC', 10: 'AKUMAA', 11: 'AKUMAB', 12: 'AKUMAC', 15: 'COCOBUKI', 17: 'COCOBANI', 18: 'COCOBEZI', 19: 'COCOBOHA'},
            'only': {'COCOBANI': [14, 17], 'COCOBEZI': [14, 18], 'COCOBOHA': [14, 19]}, 'battle': [15], 'empty': [20, 21]},
    66216: {'identical': [[5, 6]], 'empty': [7, 8, 9, 10, 15, 16, 17, 18]},
    66246: {'keys': {2: 'ROSA'}, 'only': {'ROSA': [2]}},
    66518: {'keys': {2: 'ABELIE'}, 'only': {'ABELIE': [2]}},
    66603: {'keys': {5: 'LOGEDANREL', 8: 'IDRISTAN', 11: 'LOGEDANREL'}, 'only': {'LOGEDANREL': [5, 11], 'IDRISTAN': [8]}, 'empty': [7, 9]},
}

SELECTION = {
    'source': 'work/codex/arr-base/quest-status.json (521 entries)',
    'filter': 'status == "OPEN" and "order-dp" in reason (173 entries, sorted by quest id; 19 status "等實機" scene-order entries are not in the group)',
    'slice': 'index % 6 == 3 (slice 4 of 6): 29 quests',
    'ids': [65603, 65612, 65665, 65697, 65769, 65824, 65872, 65888, 65957, 65981, 65997, 66057, 66102, 66216, 66246, 66357, 66412, 66476, 66518,
            66585, 66597, 66603, 66615, 66632, 66657, 66663, 66995, 67568, 70058],
}
# quests of the slice that other lanes already define (a per-quest <id>.json in their patch): skipped here
COVERED = {65612: ['job-BRD'], 65997: ['job-SCH', 'job-SMN'], 66102: ['class-PGL', 'job-MNK'], 66585: ['job-WAR'], 66597: ['job-MNK'],
           66615: ['class-CNJ', 'job-WHM'], 66632: ['job-SMN'], 66657: ['job-MNK'], 66663: ['job-SCH'], 67568: ['job-PLD']}
OVERLAPS = {65665: ['gap-data-3'], 65697: ['gap-data-2'], 65769: ['gap-cap-4'], 65888: ['gap-data-3', 'gap-data-4'], 66057: ['gap-data-5'],
            66995: ['gap-data-5']}
# not bound: what is known and the shortest live measurement
OPEN = {
    65769: 'seq 2 rows: 燕 1010630 (row 4) head 7 [7, 9] and 百部 1010601 (row 8) head 16 are order-dp; scenes 7 and 16 are both BYAKUBU 3-line scenes and 9 is the only YesNoQuestBattle (QB 99), so the two rows could swap. '
           'SHORTEST: at seq 2 talk to 燕, then to 百部, and read the two requested scene numbers and which one is followed by the quest battle prompt.',
    65957: 'seq 3 rows: 指定地點 2005073 (row 3, head 5, empty) and 2005121 (row 4, head 6, TATARU 191 lines) are order-dp and could swap. '
           'SHORTEST: at seq 3 enter the 指定地點 and read the scene number, then interact 2005121 and read it.',
    65981: '3.3 reference (raw source read): Eobject0 -> scene 2, its Return -> scene 3 (the quest battle), Actor0 seq 0 -> 0 and every other sequence -> 9, onEnterTerritory seq 2 -> scene 5 (the cutscene), and Eobject1 (seq 3) opens no scene (event action, then SeqFinish). '
           'So the shared binding seq 3 EObj 2001194 -> 5 (order-dp) is probably wrong: 5 would belong to the seq 2 territory-enter row (the quest battle 5020000 gap). REFERENCE + INFERRED only, not bound. '
           'SHORTEST: after the quest battle returns, note the scene requested on arrival (5?); then interact the second 插在殘樁上的劍 at seq 3 and read the scene requested (none?).',
    66057: 'the 3.3 reference conflicts with the shared join pins (5 of 10 pins disagree: Actor5 seq 4 -> 31 vs shared 26, seq 5 -> 36 vs shared 31); the cause is not examined further, so the reference is not used. 43 scenes, seq 4 has no scene mapping, seq 5 EObj 2002376 (head 30) is order-dp; emote and hand-over also needed. '
           'SHORTEST: at seq 4 and seq 5 note which NPC / EObj opens which scene number.',
    66357: 'all four EObj rows (2002044 x3, 2002045) are empty handlers except scene 5 (POP_MESSAGE, enemy-sensed); which row opens scene 5 is the only open point. '
           'SHORTEST: at seq 1 enter the first 指定地點 and read the scene number, then at seq 2 the second.',
    66412: 'seq 1: 黃昏灣的商人 (ACTOR1, row 0) -> scene 2 (only NPCA scene) is order-dp and eight more seq 1 NPC rows (ACTOR2-9) and the corpse rows at seq 2 and seq 4 (拂曉血盟成員的遺體) have no aligned scene; 74 scenes. '
           'SHORTEST: seq 1 talk to the merchant and read the scene number; seq 2 interact the first corpse and read it.',
    66476: 'seq 2-4 普呂妮亞 (3 rows plus emote rows) over scenes 4-8 and 11: the texts (_020, _021, _030, _040.._043, _050, _051) fit the story order but not a static rule; seq 1 若約 (scenes 2, 3) and the 雪堆 / 木箱 EObj rows are also order-dp; emote capability needed. '
           'SHORTEST: seq 2 talk to 普呂妮亞 (4 or 5?), seq 3 talk (6) then emote (7 or 8?), seq 4 talk (11).',
    66995: 'scene families repeat in blocks of 10 (LANCEFER/OURDILIC/MERCHANT/CAVALRYMAN at 15-18, 25-29, 35-38, 45-47; keys identical, text identical), which suggests seq 3 = 15-24, seq 4 = 25-34, seq 5 = 35-44, seq 6 = 45-: the shared map is shifted from that. INFERRED only, no 3.3 script. '
           'SHORTEST: at seq 3 talk to 朗斯費爾 (15?), at seq 4 again (25?) and read the numbers.',
    70058: 'the YesNo 要前往天幕魔導城內部嗎？ recurs at 14, 18, 23, 29 and cutscenes at 10, 19, 25, 30, with several actors listed as quest-battle rows without scene (noScene); no 3.3 script. '
           'SHORTEST: at seq 2/3 talk to 希德 and 畢格斯 and read the scene numbers (which YesNo opens the quest battle 5061).',
}


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def pin_kind(op):
    text = ' '.join(op['basis'])
    if op['confidence'] == 'join':
        return 'join'
    if 'equivalence' in text:
        return 'equivalence'
    if 'elimination' in text:
        return 'elimination'
    return 'key-family-order'


def plan_of(scenes):
    return [{'scene': n, 'playAfter': None if i == 0 else scenes[i - 1], 'when': None if i == 0 else dict(ANY)} for i, n in enumerate(scenes)]


def weak_seqs(smap):
    return sorted({it['sequence'] for it in smap['interactions'] if it['completesStep'] and it['confidence'] == 'order-dp'})


def step_scene_rows(smap, seq):
    seen, out = [], []
    for it in smap['interactions']:
        if it['sequence'] != seq:
            continue
        for sd in it['scenes']:
            if sd['scene'] not in seen:
                seen.append(sd['scene'])
                out.append({'scene': sd['scene'], 'offer': sd['offer'], 'accepted': sd['accepted'], 'reward': sd['reward'],
                            'completed': sd['completed'] or (seq == 255 and sd['reward'])})
    return out


def build_quest(qid, spec, defs):
    q = copy.deepcopy(defs[qid])
    smap = copy.deepcopy(jload(os.path.join(QDIR, 'scenes', '%d.json' % qid)))
    lua = jload(os.path.join(LUA, '%d.json' % qid))
    defines = lua_defines(lua)
    raw = {sc['scene']: sc for sc in lua['scenes']}
    known = {}
    for it in smap['interactions']:
        for sd in it['scenes']:
            known[sd['scene']] = sd
            mine = scene_doc(raw[sd['scene']], defines) if sd['role'] != 'quest-battle-prompt' else None
            if mine is not None:     # self-check of the port against the shared map
                theirs = {k: v for k, v in sd.items() if k not in ('promptEvidence',)}
                assert mine == theirs, (qid, sd['scene'], mine, theirs)
    for u in smap['unusedScenes']:
        if u['scene'] not in known:
            known[u['scene']] = scene_doc(raw[u['scene']], defines)
    before_weak = weak_seqs(smap)
    qb_of = {}                      # quest battle binding of each quest-battle-prompt scene in the shared map (read before any change)
    for it in smap['interactions']:
        if it.get('startsQuestBattle'):
            for sd in it['scenes']:
                if sd['role'] == 'quest-battle-prompt':
                    qb_of[sd['scene']] = it['startsQuestBattle']
    gates_before = list(defs[qid]['gates'])
    changes = []

    def find(seq, actor_id):
        c = [i for i in smap['interactions'] if i['sequence'] == seq and i['actor']['id'] == actor_id]
        assert len(c) == 1, (qid, seq, actor_id, len(c))
        return c[0]

    def qdef(seq, actor_id, head):
        st = next(s for s in q['steps'] if s['seq'] == seq)
        c = [i for i in st['interactions'] if i['actorId'] == actor_id and i['headScene'] == head]
        assert len(c) == 1, (qid, seq, actor_id, head)
        return st, c[0]

    for op in spec['ops']:
        if op['op'] == 'relabel':
            targets = [i for i in smap['interactions'] if i['sequence'] == op['seq'] and (op.get('all') or i['actor']['id'] == op['actorId'])
                       and i['confidence'] == 'order-dp']
            assert targets, (qid, op)
            for mi in targets:
                st, qi = qdef(mi['sequence'], mi['actor']['id'], mi['headScene'])
                changes.append({'seq': mi['sequence'], 'actorId': mi['actor']['id'], 'actorName': qi['actorName'], 'action': 'relabelled',
                                'scenes': [s['scene'] for s in mi['scenes']], 'before': {'confidence': mi['confidence']},
                                'after': {'confidence': op['confidence']}, 'basis': op['basis'], 'pinKind': 'equivalence'})
                mi['confidence'] = op['confidence']
                mi['basis'] = ['e27gap4: ' + b for b in op['basis']]
                qi['confidence'] = op['confidence']
            continue
        if op['op'] == 'trim':
            mi = find(op['seq'], op['actorId'])
            st, qi = qdef(op['seq'], op['actorId'], mi['headScene'])
            before = {'headScene': mi['headScene'], 'scenes': [x['scene'] for x in mi['scenes']], 'confidence': mi['confidence']}
            keep = [x for x in mi['scenes'] if x['scene'] not in op['drop']]
            assert len(keep) == len(mi['scenes']) - len(op['drop']) and keep, (qid, op)
            plan = [pp for pp in mi['playPlan'] if pp['scene'] not in op['drop']]
            if plan[0]['playAfter'] is not None:           # the head was dropped: the next scene becomes the head
                plan[0] = dict(plan[0], playAfter=None, when=None)
            mi['scenes'] = keep
            mi['headScene'] = keep[0]['scene']
            mi['playPlan'] = copy.deepcopy(plan)
            mi['hasCutscene'] = any(x['isCutscene'] for x in keep)
            mi['startsQuestBattle'] = mi['startsQuestBattle'] if any(x['role'] == 'quest-battle-prompt' for x in keep) else None
            mi['confidence'] = op['confidence']
            mi['basis'] = list(mi.get('basis', [])) + ['e27gap4: ' + b for b in op['basis']]
            qi.update(headScene=mi['headScene'], playPlan=copy.deepcopy(plan), hasCutscene=mi['hasCutscene'],
                      startsQuestBattle=mi['startsQuestBattle'], confidence=op['confidence'])
            changes.append({'seq': op['seq'], 'actorId': op['actorId'], 'actorName': qi['actorName'], 'action': 'trimmed', 'before': before,
                            'after': {'headScene': mi['headScene'], 'scenes': [x['scene'] for x in keep], 'confidence': op['confidence']},
                            'basis': op['basis'], 'pinKind': 'chain-trim'})
            continue
        scenes = op['scenes']
        sds = []
        for n in scenes:
            assert n in known, (qid, 'scene descriptor missing in the shared map', n)
            sds.append(copy.deepcopy(known[n]))
        plan = plan_of(scenes)
        flags = dict(hasCutscene=any(s['isCutscene'] for s in sds), handsOverItems=any(s['handsOverItems'] for s in sds))
        assert not flags['handsOverItems'], (qid, op)
        sqb = next((x['startsQuestBattle'] for x in sds if x.get('startsQuestBattle')), None)
        if sqb is None:
            sqb = next((qb_of[n] for n in scenes if n in qb_of), None)
        assert sqb is not None or not any(x['role'] == 'quest-battle-prompt' for x in sds), (qid, op)
        if op['op'] == 'rebind':
            mi = find(op['seq'], op['actorId'])
            st, qi = qdef(op['seq'], op['actorId'], mi['headScene'])
            before = {'headScene': mi['headScene'], 'scenes': [s['scene'] for s in mi['scenes']], 'confidence': mi['confidence']}
            if before['scenes'] == scenes and sqb is None:
                sqb = mi.get('startsQuestBattle')
            mi.update(headScene=scenes[0], scenes=sds, confidence=op['confidence'], basis=['e27gap4: ' + b for b in op['basis']],
                      playPlan=copy.deepcopy(plan), needsFadeOrZoneMove=any(s['fadeOutWithoutFadeIn'] for s in sds), startsQuestBattle=sqb, **flags)
            qi.update(headScene=scenes[0], confidence=op['confidence'], playPlan=copy.deepcopy(plan), startsQuestBattle=sqb, **flags)
            act = 'rebound'
        else:
            st = next(s for s in q['steps'] if s['seq'] == op['seq'])
            d = lua['defines'][op['define']]
            assert d['value'] == op['actorId'], (qid, op)
            a = {'name': d.get('name')}
            completes = op.get('completes', True)
            mi = {'sequence': op['seq'], 'actor': {'id': op['actorId'], 'define': op['define'], 'name': a['name'], 'listenerKind': 'npc',
                                                   'listenerRow': op['row'], 'condition': None},
                  'trigger': 'talk', 'stepType': st['type'], 'headScene': scenes[0], 'scenes': sds,
                  'confidence': op['confidence'], 'basis': ['e27gap4: ' + b for b in op['basis']], 'alignCost': None, 'completesStep': completes,
                  'nextSequenceOnComplete': None, 'playPlan': copy.deepcopy(plan), 'needsFadeOrZoneMove': any(s['fadeOutWithoutFadeIn'] for s in sds),
                  'startsQuestBattle': sqb, 'tradeItems': [],
                  'label': 'client-sheet (slot) + client-lua-static (scene); e27gap4 fills a listener row the shared alignment left without a scene', **flags}
            smap['interactions'].append(mi)
            smap['noScene'] = [n for n in smap['noScene'] if not (n['sequence'] == op['seq'] and n['actor']['id'] == op['actorId'])]
            qi = {'actorId': op['actorId'], 'actorName': a['name'], 'trigger': 'talk', 'headScene': scenes[0], 'confidence': op['confidence'],
                  'playPlan': copy.deepcopy(plan), 'hasCutscene': flags['hasCutscene'], 'handsOverItems': flags['handsOverItems'], 'tradeItems': [],
                  'startsQuestBattle': sqb, 'completesStep': completes}
            st['interactions'].append(qi)
            before = None
            act = 'created'
        changes.append({'seq': op['seq'], 'actorId': op['actorId'], 'actorName': qi['actorName'], 'action': act, 'before': before,
                        'after': {'headScene': scenes[0], 'scenes': scenes, 'confidence': op['confidence']}, 'basis': op['basis'],
                        'pinKind': pin_kind(op)})
    smap['interactions'].sort(key=lambda i: (i['sequence'] if i['sequence'] != 255 else 999,
                                             i['actor'].get('listenerRow') if i['actor'].get('listenerRow') is not None else -1))
    for seq in sorted({c['seq'] for c in changes}):
        st = next(s for s in q['steps'] if s['seq'] == seq)
        st['scenes'] = step_scene_rows(smap, seq)
    used = {sd['scene'] for it in smap['interactions'] for sd in it['scenes']}
    smap['unusedScenes'] = [{'scene': n, 'role': role_of(scene_info(raw[n], defines))} for n in sorted(raw) if n not in used]
    weak = weak_seqs(smap)
    no_map = [s for s in smap['readiness']['stepsWithoutMapping'] if not any(i['sequence'] == s and i['completesStep'] for i in smap['interactions'])]
    smap['readiness'] = {'stepsWithoutMapping': no_map, 'stepsWithOrderDpOnly': weak, 'mappedForPlay': (not weak and not no_map), 'mappedButUnconfirmed': False}
    smap['method'] = smap['method'] + '; e27gap4 rebinding: data/original-client/quests/%s/build_gap_order_4.py' % LANE
    smap['e27gap4'] = {'changes': changes}
    new_gates = [g for g in gates_before if 'order alone' not in g and 'have no scene mapping' not in g and g not in spec.get('clearGates', [])]
    if no_map:
        new_gates.append('steps %s have no scene mapping' % no_map)
    if weak:
        new_gates.append('steps %s are mapped by order alone (order-dp): measure in the client first' % weak)
    q['gates'] = new_gates
    q['sceneMapFile'] = '%s/scenes/%d.json' % (LANE, qid)
    q['e27gap4'] = {'lane': 'gap-order-4',
                    'status': 'ORDER GATE ONLY; not merged into playable.json; capabilities %s stay unserved; engineering data, nothing was played in the client' % q['capabilities'],
                    'source': 'definitions-e25d.json quest object; only the bindings in changes differ', 'gatesBefore': gates_before,
                    'orderDpStepsBefore': before_weak, 'orderDpStepsAfter': weak, 'stepsWithoutMappingAfter': no_map,
                    'clearedGates': spec.get('clearGates', []), 'pinKinds': sorted({c['pinKind'] for c in changes}), 'checks': CHECKS[qid], 'changes': changes, 'liveQuestions': spec['live']}
    return q, smap, weak, no_map


def build(out_dir):
    defs = {x['questId']: x for x in jload(os.path.join(QDIR, 'definitions-e25d.json'))['quests']}
    os.makedirs(os.path.join(out_dir, 'scenes'), exist_ok=True)
    reg = []
    for qid, spec in BINDINGS.items():
        q, smap, weak, no_map = build_quest(qid, spec, defs)
        for p, obj in ((os.path.join(out_dir, '%d.json' % qid), q), (os.path.join(out_dir, 'scenes', '%d.json' % qid), smap)):
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                json.dump(obj, f, ensure_ascii=False, indent=1)
                f.write('\n')
        reg.append({'questId': qid, 'name': q['name'], 'level': q['level'], 'previous': q['requirements']['previous'], 'capabilities': q['capabilities'],
                    'orderGateResolved': not weak and not no_map, 'pinKinds': q['e27gap4']['pinKinds'], 'remainingGates': q['gates'], 'file': '%s/%d.json' % (LANE, qid),
                    'sceneMapFile': q['sceneMapFile']})
    doc = {'schema': 1, 'lane': 'gap-order-4', 'enabled': False, 'registered': False, 'live': False,
           'generatedBy': '%s/build_gap_order_4.py' % LANE, 'checkedBy': '%s/check_gap_order_4.py' % LANE,
           'selection': SELECTION,
           'quests': [],
           'quests_note': 'empty on purpose: every definition below still needs a capability the front does not serve (SUPPORTED_CAPABILITIES = guild-join, scene-zone-move, hand-over, cutscene) or has another data gate; '
                          'nothing may be appended to playable.json from this lane',
           'definitions': reg,
           'covered': [{'questId': k, 'lanes': v} for k, v in sorted(COVERED.items())],
           'overlaps': [{'questId': k, 'lanes': v, 'note': 'a sibling gap-* lane also ships a per-quest file for this id (grep of "+++ b/.*/<id>.json" over work/e27/lanes/*/*.patch); reconcile before merging'}
                        for k, v in sorted(OVERLAPS.items())],
           'open': [{'questId': k, 'why_and_shortest_measurement': v} for k, v in sorted(OPEN.items())],
           'merge': ['integrator: copy <id>.json / scenes/<id>.json only when a quest has no remaining gate and no unserved capability; then set sceneMapFile and append to playable.json',
                     'work/lane-scenes/build_scenes.py regenerates quests/scenes/<id>.json: carry e27gap4.changes into its OVERRIDES or the next regeneration restores the order-dp heads',
                     'scene-flags.json: work/original-client-run/test_scene_flag_table.py needs a row for every cutscene scene of a playable quest (none of the rebound scenes is a cutscene)']}
    with open(os.path.join(out_dir, 'register.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    return reg


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else HERE
    for r in build(out):
        print('built', r['questId'], r['name'], 'orderGateResolved=%s' % r['orderGateResolved'], r['remainingGates'])
