"""E27 lane gap-data-4 builder (lane-local, not part of the patch).

Reads data/original-client/quests/definitions-e25d.json and local TC sheets (read-only) and writes, under --out,
data/original-client/quests/e27-gap-data-4/<questId>.json (corrected per-quest definitions) and register.json.
Every change is listed here with its evidence; the checker in the patch re-verifies each one against local sheets /
decoded client scripts. Nothing here is client behaviour.
"""
import argparse
import copy
import json
import re
import sys
from pathlib import Path

LANE = 'e27-gap-data-4'
REL = 'data/original-client/quests/' + LANE
# same predicate as sibling lanes gap-data-1/2/5 (75 entries), so the six slices partition one list
GROUP_RE = r'no scene mapping|no BNpcName|not placed|spawn group|placement|without'
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
QBLABEL = 'e27-gap-data-4: YesNoQuestBattle scene of this actor (client-lua-static) + QUESTBATTLE0 define (client-lua-static)'
GP = 'e27 gap-data-4: '


def after(prev):
    return {"returnIndex": None, "op": "any", "value": None, "meaning": "after the previous scene returns"}


def plan(scenes):
    out, prev = [], None
    for s in scenes:
        out.append({"scene": s, "playAfter": prev, "when": None if prev is None else after(prev)})
        prev = s
    return out


def units(*spec):
    return [[lab, list(sc)] for lab, sc in spec]


def rng(prefix, defines, start):
    return [('%s/%s' % (prefix, d), [start + i]) for i, d in enumerate(defines)]


# Event-order tiling (INFERRED): IsAcceptEvent true branches in script order, each with its scenes; the checker verifies that
# the scenes cover every decoded scene exactly once in ascending order and that the labelled branches equal the script's order.
TILING = {
    65680: units(('offer', [0, 1, 2]), ('SEQ_1/ACTOR0', [3]), ('SEQ_1/ACTOR1', [4]), ('SEQ_1/ACTOR2', [5]), ('SEQ_1/ACTOR3', [6]),
                 ('SEQ_2/ACTOR4', [7]), ('SEQ_2/ACTOR1', [8]), ('SEQ_2/ACTOR2', [9]), ('SEQ_2/ACTOR3', [10]), ('SEQ_2/ACTOR0', [11]),
                 ('SEQ_3/EOBJECT0', [12, 13]), ('SEQ_3/ACTOR4', [14]), ('SEQ_3/ACTOR5', [15]), ('SEQ_3/EOBJECT1', [16, 17]),
                 ('implicit:SEQ_4/ACTOR6', [18]), ('SEQ_5/ACTOR6', [19]), ('SEQ_5/EOBJECT2', [20, 21]),
                 ('SEQ_FINISH/ACTOR6', [22]), ('SEQ_FINISH/ACTOR7', [23])),
    65751: units(('SEQ_0/ACTOR0', [0, 1]), ('SEQ_0/ACTOR1', [2]),
                 ('SEQ_1/EOBJECT0', [3, 4]), ('SEQ_1/ACTOR2', [5]), ('SEQ_1/ACTOR1', [6]), ('SEQ_1/EOBJECT1', [7, 8]),
                 ('SEQ_2/ACTOR2', [9]), ('SEQ_2/ACTOR1', [10]), ('SEQ_2/EOBJECT1', [11, 12]),
                 ('SEQ_3/EOBJECT2', [13, 14]), ('SEQ_3/ACTOR2', [15]), ('SEQ_3/ACTOR1', [16]), ('SEQ_3/EOBJECT1', [17, 18]),
                 ('SEQ_4/ACTOR2', [19]), ('SEQ_4/ACTOR1', [20]), ('SEQ_4/EOBJECT1', [21, 22]),
                 ('SEQ_5/ACTOR3', [23]), ('SEQ_5/ACTOR1', [24]), ('SEQ_5/EOBJECT3', [25, 26]), ('SEQ_5/EOBJECT1', [27, 28]),
                 ('SEQ_6/ACTOR3', [29]), ('SEQ_6/ACTOR1', [30]), ('SEQ_FINISH/ACTOR0', [31]), ('SEQ_FINISH/ACTOR1', [32])),
    66047: [list(u) for u in [('offer', [0, 1]), ('SEQ_1/ACTOR1', [2]), ('SEQ_1/ACTOR2', [3]), ('SEQ_1/ACTOR3', [4]), ('SEQ_1/ACTOR4', [5]),
                              ('SEQ_2/EOBJECT0', [6, 7]), ('SEQ_2/EOBJECT1', [8, 9]), ('SEQ_2/ACTOR5', [10, 11])]
            + rng('SEQ_2', ['ACTOR%d' % k for k in range(6, 24)], 12)
            + [('SEQ_2/ACTOR2', [30]), ('SEQ_2/ACTOR3', [31]), ('SEQ_2/ACTOR4', [32]),
               ('SEQ_FINISH/ACTOR24', [33, 34]), ('SEQ_FINISH/ACTOR2', [35]), ('SEQ_FINISH/ACTOR3', [36]), ('SEQ_FINISH/ACTOR4', [37])]],
    66412: [list(u) for u in [('offer', [0, 1]), ('SEQ_1/ACTOR1', [2])] + rng('SEQ_1', ['ACTOR%d' % k for k in range(2, 10)], 3)
            + [('SEQ_2/ACTOR10', [11, 12]), ('SEQ_2/ACTOR11', [13, 14]), ('SEQ_2/ACTOR12', [15, 16]), ('SEQ_2/ACTOR13', [17, 18])]
            + rng('SEQ_2', ['ACTOR2', 'ACTOR7', 'ACTOR8', 'ACTOR9', 'ACTOR14', 'ACTOR15', 'ACTOR16', 'ACTOR17'], 19)
            + [('SEQ_3/ACTOR17', [27, 28])] + rng('SEQ_3', ['ACTOR2', 'ACTOR7', 'ACTOR8', 'ACTOR9', 'ACTOR14', 'ACTOR15', 'ACTOR16'], 29)
            + [('SEQ_4/ACTOR18', [36, 37]), ('SEQ_4/ACTOR19', [38, 39])]
            + rng('SEQ_4', ['ACTOR20', 'ACTOR21', 'ACTOR22', 'ACTOR23', 'ACTOR14', 'ACTOR15', 'ACTOR16', 'ACTOR17'], 40)
            + [('SEQ_4/ACTOR24', [48, 49]), ('SEQ_4/ACTOR25', [50, 51]), ('SEQ_5/ACTOR17', [52, 53])]
            + rng('SEQ_5', ['ACTOR20', 'ACTOR21', 'ACTOR22', 'ACTOR23', 'ACTOR14', 'ACTOR15', 'ACTOR16'], 54)
            + rng('SEQ_FINISH', ['ACTOR0', 'ACTOR26', 'ACTOR20', 'ACTOR21', 'ACTOR22', 'ACTOR23', 'ACTOR27', 'ACTOR28', 'ACTOR29',
                                 'ACTOR14', 'ACTOR15', 'ACTOR16', 'ACTOR17'], 61)],
    66992: [list(u) for u in [('offer', [0, 1]), ('SEQ_1/ACTOR1', [2]), ('SEQ_1/ACTOR0', [3])]
            + rng('SEQ_2', ['ACTOR%d' % k for k in range(2, 8)] + ['EOBJECT0'], 4)
            + rng('SEQ_FINISH', ['ACTOR%d' % k for k in range(8, 25)], 11)],
}


def T(seq, actor, scenes, branch, expect, basis, qb=None, completes=False, trigger='talk', keep_trade=False):
    return dict(seq=seq, actor=actor, trigger=trigger, scenes=scenes, qb=qb, completes=completes, branch=branch,
                expect=expect, basis=basis, keep_trade=keep_trade)


NOSCENE = GP + 'steps %s: scene INFERRED by event-order tiling + speaker/text anchor; measure in the client first (STATUS live item)'

EDITS = {
    65680: dict(
        replace_gates={'steps [4] have no scene mapping': NOSCENE % '[4]'},
        add_gates=[GP + 'seq 3 completion: which wait-EObj 2004861 / 2004860 scene ends seq 3 is not determined; measure in the client first',
                   GP + 'quest battle 91: entry INFERRED at seq 5 actor 1010218 scene 19; measure in the client first'],
        set=[
            T(3, 2004861, [12, 13], 'SEQ_3/EOBJECT0', [dict(scene=12, empty=True), dict(scene=13)],
              'EObj unit 12/13 (the generator split it: 12 to the EObj, 13 to 斯瓦爾辛特).', trigger='interact-eobj'),
            T(3, 1010199, [14], 'SEQ_3/ACTOR4', [dict(scene=14, speaker='SWARSYNT', text=['TEXT_CLSROG150_00144_SWARSYNT_000_080'])],
              '斯瓦爾辛特 line SWARSYNT_000_080; the generator gave 13 (the EOBJECT0 wait cutscene) to him and 14 to the unnamed 1010301.'),
            T(3, 1010301, [15], 'SEQ_3/ACTOR5', [dict(scene=15, empty=True)], 'unnamed ACTOR5: empty handler 15 by tiling.'),
            T(3, 2004860, [16, 17], 'SEQ_3/EOBJECT1', [dict(scene=16, empty=True)], 'EObj unit 16/17 (the generator gave only 17).', trigger='interact-eobj'),
            T(4, 1010218, [18], 'implicit', [dict(scene=18, speaker='JACKE', text=['TEXT_CLSROG150_00144_JACKE_000_110', 'TEXT_CLSROG150_00144_JACKE_000_113'])],
              'journal SEQ_04 "前往西拉諾西亞的小麥酒港與賈可會合"; scene 18 JACKE_000_110 "你來了啊……" .. 113 "你趁現在去準備一下吧" lead into 19 "準備好了？"; SEQ_4 has no IsAcceptEvent branch (single target).',
              completes=True),
            T(5, 1010218, [19], 'SEQ_5/ACTOR6', [dict(scene=19, speaker='JACKE', qb=91, text=['TEXT_CLSROG150_00144_JACKE_000_120'])],
              'the generator chained [18, 19] to seq 5; 18 is the seq-4 arrival, so seq 5 plays 19 (JACKE_000_120 + YesNoQuestBattle QUESTBATTLE0=91).',
              qb=91, completes=True),
        ]),
    65751: dict(
        replace_gates={'steps [5] have no scene mapping': NOSCENE % '[5]',
                       'quest battle 97: entry only at order-dp (owner check)': GP + 'quest battle 97: entry INFERRED at seq 5 actor 1010618 scene 23 (was 燕 seq 4 by proximity); measure in the client first'},
        set=[
            T(4, 1010140, [20], 'SEQ_4/ACTOR1', [dict(scene=20, speaker='TSUBAME', text=['TEXT_JOBNIN351_00215_TSUBAME_000_015'])],
              '燕 repeat line (TSUBAME_000_015); the generator added the prompt 23 by proximity.'),
            T(5, 1010618, [23], 'SEQ_5/ACTOR3', [dict(scene=23, qb=97)],
              'tiling of all 33 scenes (speakers agree: OBORO 5/9/15/19/29/31, TSUBAME 2/6/10/16/20/24/30/32); SEQ_5 ACTOR3 (朧 at 愚者瀑布) = scene 23 YesNoQuestBattle; journal SEQ_06 "正要開始修行時，遭到了鴉的襲擊" follows.',
              qb=97, completes=True),
        ]),
    66047: dict(
        replace_gates={'steps [2] have no scene mapping': NOSCENE % '[2]'},
        set=[
            T(1, 1004883, [3], 'SEQ_1/ACTOR2', [dict(scene=3, speaker='FLAMEOFFICER')], '不滅隊軍官 FLAMEOFFICER_000_900 (missing in e25d seq 1).'),
            T(1, 1004884, [4], 'SEQ_1/ACTOR3', [dict(scene=4, speaker='SERPENTOFFICER')], '雙蛇黨軍官 SERPENTOFFICER_000_901 (e25d had 3, the FLAMEOFFICER line).'),
            T(1, 1004885, [5], 'SEQ_1/ACTOR4', [dict(scene=5, speaker='STORMOFFICER')], '黑渦團軍官 STORMOFFICER_000_902 (e25d had 4).'),
            T(2, 2001690, [6, 7], 'SEQ_2/EOBJECT0', [dict(scene=6, empty=True), dict(scene=7, speaker='MINFILIA', cutscene=True)],
              'EObj pair 6/7: speech cutscene 7 (NCUT3/4) then the conditional MINFILIA call when every ToDo is checked.', completes=True, trigger='interact-eobj'),
            T(2, 2001691, [8, 9], 'SEQ_2/EOBJECT1', [dict(scene=8, empty=True), dict(scene=9, speaker='MINFILIA', cutscene=True)],
              'EObj pair 8/9: speech cutscene 9 (NCUT1/2).', completes=True, trigger='interact-eobj'),
            T(2, 1001029, [10, 11], 'SEQ_2/ACTOR5', [dict(scene=10, speaker='ZANTHAEL', text=['TEXT_MANFST300_00511_ZANTHAEL_000_130']), dict(scene=11, speaker='MINFILIA', cutscene=True)],
              '贊特海爾 ZANTHAEL_000_130 "你是來聽梅爾維布提督的演講的嗎？" + YesNo "要在作戰指揮室聽演講嗎？" (TODO_03 利姆薩・羅敏薩的作戰指揮室), then speech cutscene 11 (NCUT5/6); on "no" scene 10 ends with CancelEventScene.',
              completes=True),
            T(2, 1004870, [12], 'SEQ_2/ACTOR6', [dict(scene=12, empty=True)], 'unnamed ACTOR6: empty 12 (was cutscene 7).'),
            T(2, 1004871, [13], 'SEQ_2/ACTOR7', [dict(scene=13, empty=True)], 'unnamed ACTOR7: empty 13 (was cutscene 9).'),
            T(2, 1004872, [14], 'SEQ_2/ACTOR8', [dict(scene=14, empty=True)], 'unnamed ACTOR8: empty 14 (was the ZANTHAEL scene 10).'),
            T(2, 1004874, [15], 'SEQ_2/ACTOR9', [dict(scene=15, empty=True)], 'unnamed ACTOR9: empty 15 (was cutscene 11).'),
            T(2, 1006178, [29], 'SEQ_2/ACTOR23', [dict(scene=29, empty=True)], 'unnamed ACTOR23: empty 29 (was the FLAMEOFFICER scene 30).'),
            T(2, 1004883, [30], 'SEQ_2/ACTOR2', [dict(scene=30, speaker='FLAMEOFFICER')], '不滅隊軍官 FLAMEOFFICER (was 31).'),
            T(2, 1004884, [31], 'SEQ_2/ACTOR3', [dict(scene=31, speaker='SERPENTOFFICER')], '雙蛇黨軍官 SERPENTOFFICER (was 32).'),
            T(2, 1004885, [32], 'SEQ_2/ACTOR4', [dict(scene=32, speaker='STORMOFFICER')], '黑渦團軍官 STORMOFFICER (was cutscene 34).'),
        ]),
    66412: dict(
        replace_gates={'steps [2, 4] have no scene mapping': NOSCENE % '[2, 4]'},
        set=[
            T(2, 1006345, [11], 'SEQ_2/ACTOR10', [dict(scene=11, empty=True)], 'corpse ACTOR10: tiling unit 11/12 (guarded target, 2 scenes).', completes=True),
            T(2, 1006346, [13], 'SEQ_2/ACTOR11', [dict(scene=13, empty=True)], 'corpse ACTOR11: unit 13/14.', completes=True),
            T(2, 1006347, [15], 'SEQ_2/ACTOR12', [dict(scene=15, empty=True)], 'corpse ACTOR12: unit 15/16.', completes=True),
            T(2, 1006348, [17], 'SEQ_2/ACTOR13', [dict(scene=17, empty=True)], 'corpse ACTOR13: unit 17/18.', completes=True),
            T(4, 1006349, [36], 'SEQ_4/ACTOR18', [dict(scene=36, empty=True)], 'corpse ACTOR18: unit 36/37 (the generator gave 47, an NPCB line of 不耐煩的車夫).', completes=True),
            T(4, 1006344, [38], 'SEQ_4/ACTOR19', [dict(scene=38, empty=True)], '諾拉克希亞的遺體 ACTOR19: unit 38/39.', completes=True),
            T(4, 1006350, [48], 'SEQ_4/ACTOR24', [dict(scene=48, empty=True)], 'corpse ACTOR24: unit 48/49.', completes=True),
            T(4, 1006351, [50], 'SEQ_4/ACTOR25', [dict(scene=50, empty=True)], 'corpse ACTOR25: unit 50/51.', completes=True),
            T(4, 1006362, [47], 'SEQ_4/ACTOR17', [dict(scene=47, speaker='NPCB')], '不耐煩的車夫 NPCB line while seq 4 runs (same speaker as 26/27/28/52/53/73).'),
        ]),
    66992: dict(
        replace_gates={'steps [2] have no scene mapping': NOSCENE % '[2]'},
        add_gates=[GP + 'quest battle 89: entry INFERRED at seq 2 actor 1009282 scene 4 (was 敏菲利亞 seq 1 by proximity); measure in the client first'],
        set=[
            T(1, 1008969, [3], 'SEQ_1/ACTOR0', [dict(scene=3, speaker='MINFILIA', text=['TEXT_GAIUSE315_01456_MINFILIA_100_030'])],
              'MINFILIA_100_030 "多瑪的孩子們好像有話想跟你說。你就去陽山那看看吧。"; the prompt 4 belongs to seq 2.'),
            T(2, 1009282, [4], 'SEQ_2/ACTOR2', [dict(scene=4, speaker='HOARYBOULDER', qb=89, text=['TEXT_GAIUSE315_01456_HOARYBOULDER_000_070'])],
              'ToDo "和喪靈鐘東邊的赫利・博爾達對話"; scene 4 HOARYBOULDER_000_070 "你來了啊。……已經準備好了嗎？" + YesNoQuestBattle QUESTBATTLE0=89; IsAcceptDirectorResult accepts QUEST_BATTLE_1 only at SEQ_2; tiling of all 28 scenes.',
              qb=89, completes=True),
        ]),
}

KILLS = {
    65991: dict(
        replace_gates={'kill target BNpcBase 39 has no BNpcName':
                       GP + 'kill target BNpcBase 39 name INFERRED 962 海岸蛞蝓 (same base and territory as 65938; only candidate whose Garland zone = PlaceName 30); check the nameplate in the client'},
        seq=3, base=39, name_id=962, levels=[4260926, 4260927],
        basis='BNpcName candidates for BNpcBase 39 (work/codex/kill-binding/candidates.json at 186bee62, Garland T3): 39 樹生蛞蝓 (zone 34), 188 腐生蛞蝓 (zone 54), 962 海岸蛞蝓 (zone 30), 4046 德拉瓦尼亞蛞蝓 (zone 2000). '
              'TerritoryType 134 PlaceName = 30 中拉諾西亞 (MEASURED); definitions-e25d 65938 seq 1 binds BNpcBase 39 in territory 134 to 962 (pack-reference). '
              'The second kill entry repeated Level 4260926; Lua ENEMY3 = 4260927 (Level Object 39, territory 134, MEASURED).'),
}

OPEN = {
    65610: dict(datum='BNpcName of event enemies BNpcBase 724 / 725 / 726 (seq 1, Level rows 5034793/5034803, 5034795/5034804, 5034794; territory 155)',
                status='OPEN',
                evidence='no local sheet links Level/BNpcBase to BNpcName; candidates (work/codex/kill-binding/candidates.json at 186bee62, Garland T3 = INFERRED) in PlaceName 63 庫爾札斯中央高地 = TerritoryType 155 PlaceName: 1989 神秘的襲擊者 (724/725/726), 3182 憎恨異端者 (724/725/726), 5214 像是旅行商人的男子 (724), 5215 像是護衛的男子 (725); zone-67 (摩杜納) ambient pairs 650/651/652 are layout reuse.',
                candidates={724: [1989, 3182, 5214], 725: [1989, 3182, 5215], 726: [1989, 3182]},
                live='accept 65610, reach seq 1 at 巨石丘 (territory 155 near [-376, 230, 302]); target each spawned enemy and read the nameplate; record BNpcBase from the spawn packet.'),
}

COVERED = {65855: 'class-MRD (01-data-e27-class-MRD.patch), job-WAR (job-WAR.patch)',
           65889: 'job-BLM (0001-job-BLM-quest-definitions-and-checker.patch)',
           66103: 'class-PGL (class-pgl-data.patch), job-MNK (stage e27-job-MNK/66103.json)',
           66601: 'job-MNK (stage e27-job-MNK/66601.json)',
           66629: 'job-SMN (job-SMN-0001-quest-inventory.patch)'}

# analysed before the slice rule was aligned with the sibling lanes; owned by other lanes, recorded as clues only (no files)
CROSS_LANE = [
    dict(questId=65888, ownerLane='gap-data-3', finding='seq 5 可可布奇 1002310 -> scene 15 (COCOBUKI_000_93 + YesNoQuestBattle QB 42); seq 4 可可比格 -> [13, 14]', label='INFERRED'),
    dict(questId=66005, ownerLane='gap-data-2', finding='seq 4 索扎伊・拉扎伊 1002647 -> scene 19 (SOZAIRARZAI_000_30 + YesNoQuestBattle QB 29); seq 3 艾利姆斯 -> 11, 賽弗林 -> 13, 刺青 -> 14, 索扎伊 -> 17', label='INFERRED'),
    dict(questId=66260, ownerLane='gap-data-2', finding='seq 3 克拉克希奧 1002998 -> scene 4 (YesNoQuestBattle QB 57); scene 90 (QuestAccepted, KOMUXIO_000_000) is the accept scene, not EObj 2000983', label='INFERRED'),
    dict(questId=66726, ownerLane='gap-data-1', finding='seq 5 咕波洛・叩普 1008277 -> scene 20 (KUPLOKOPP_000_030/031 "你把手放在<28>上"); seq 6 repeat -> 26', label='INFERRED'),
    dict(questId=69398, ownerLane='gap-data-6', finding='seq 4 勞倫修斯 1006203 -> scene 8 (YesNoQuestBattle QB 13; IsAcceptDirectorResult only at SEQ_4); seq 3 1006201 -> 6 without QB', label='INFERRED'),
]


def build(repo, out):
    repo = Path(repo)
    sys.path.insert(0, str(repo / 'tools' / 'story'))
    import _msq_schema as S  # noqa: E402
    defs = {q['questId']: q for q in json.loads((repo / 'data/original-client/quests/definitions-e25d.json').read_text('utf-8'))['quests']}
    status = json.loads((repo / 'work/codex/arr-base/quest-status.json').read_text('utf-8'))
    enpc = S.read(EXD, 'ENpcResident', repo / 'tools/engine_route/town_schemas/ENpcResident.yml',
                  rows={e['actor'] for ed in EDITS.values() for e in ed['set'] if e['actor'] < 2000000}, want={'Singular'})
    eobj = S.read(EXD, 'EObjName', None, rows={e['actor'] for ed in EDITS.values() for e in ed['set'] if e['actor'] >= 2000000}, want={'Column0'})
    grp = sorted([e for e in status if e['status'] != '等實機' and re.search(GROUP_RE, e['reason'], re.I)], key=lambda e: e['id'])
    sl = [e['id'] for i, e in enumerate(grp) if i % 6 == 3]
    owned = set(EDITS) | set(KILLS) | set(OPEN)
    assert set(sl) == owned | set(COVERED), (sl, sorted(owned | set(COVERED)))
    dst = Path(out) / REL
    dst.mkdir(parents=True, exist_ok=True)
    stale = [o.name for o in dst.glob('*.json') if o.name != 'register.json' and int(o.stem) not in owned]
    assert not stale, ('build into a fresh --out folder; stale files', stale)
    reg = dict(schema='e27-gap-data-4/register/2', lane='gap-data-4',
               note='Engineering data only; nothing here was observed in the client. Labels: MEASURED (sheet / decoded client script), INFERRED, OPEN.',
               selection=dict(source='work/codex/arr-base/quest-status.json', statusNot='等實機', reasonRegex=GROUP_RE, flags='IGNORECASE', sortedBy='id',
                              slice='index % 6 == 3', groupSize=len(grp), slice_ids=sl,
                              note='same predicate as gap-data-1/2/5 (75 entries) so the six slices partition one list'),
               quests=[], open=[], covered=[], crossLane=CROSS_LANE, tiling={str(k): v for k, v in TILING.items()})
    for qid in sorted(set(EDITS) | set(KILLS)):
        q = copy.deepcopy(defs[qid])
        ed = EDITS.get(qid) or KILLS[qid]
        changes = []
        for e in ed.get('set', []):
            step = next(s for s in q['steps'] if s['seq'] == e['seq'])
            old = next((i for i in step['interactions'] if i['actorId'] == e['actor']), None)
            name = (enpc.get(e['actor']) or {}).get('Singular') if e['actor'] < 2000000 else (eobj.get(e['actor']) or {}).get('Column0')
            qb = {"define": "QUESTBATTLE0", "questBattleId": e['qb'], "label": QBLABEL} if e['qb'] is not None else None
            new = dict(actorId=e['actor'], actorName=name or None, trigger=e['trigger'], headScene=e['scenes'][0],
                       confidence='order-exact', playPlan=plan(e['scenes']),
                       hasCutscene=any(x.get('cutscene') for x in e['expect']),
                       handsOverItems=(old or {}).get('handsOverItems', False) if e['keep_trade'] else False,
                       tradeItems=(old or {}).get('tradeItems', []) if e['keep_trade'] else [],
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
                (step['interactions'].insert(0, new) if e['completes'] else step['interactions'].append(new))
        for step in q['steps']:
            if not step['scenes'] or step['seq'] in (0, 255) or not any('e27Basis' in i for i in step['interactions']):
                continue
            new_sc = [p['scene'] for i in step['interactions'] if i['completesStep'] for p in i['playPlan']]
            if new_sc != [s['scene'] for s in step['scenes']]:
                changes.append(dict(seq=step['seq'], op='step-scenes', before=[s['scene'] for s in step['scenes']], after=new_sc))
                step['scenes'] = [dict(scene=s, offer=False, accepted=False, reward=False, completed=False) for s in new_sc]
        if qid in KILLS:
            step = next(s for s in q['steps'] if s['seq'] == ed['seq'])
            lv = S.read(EXD, 'Level', repo / 'tools/engine_route/town_schemas/Level.yml', rows=set(ed['levels']))
            nm = S.read(EXD, 'BNpcName', None, rows={ed['name_id']}, want={'Column0'})[ed['name_id']]['Column0']
            before = copy.deepcopy(step['kills'])
            for k, lrow in zip(step['kills'], ed['levels']):
                L = lv[lrow]
                k['bnpcNameId'], k['name'] = ed['name_id'], nm
                k['nameEvidence'] = 'INFERRED (e27 gap-data-4): ' + ed['basis']
                k['spawnTerritories'] = [L['Territory']]
                k['eventEnemy'] = dict(levelRow=lrow, placement=dict(levelId=lrow, territoryId=L['Territory'], mapId=L['Map'],
                                                                     position=[round(L['X'], 3), round(L['Y'], 3), round(L['Z'], 3)],
                                                                     yaw=round(L['Yaw'], 4), radius=L['Radius'], levelType=L['Type'], object=L['Object'],
                                                                     eventId=L['EventId']),
                                       evidence='client-sheet listener (ToDo 255) + Level row')
            changes.append(dict(seq=ed['seq'], op='kills', before=[(k['bnpcBaseId'], k['bnpcNameId'], k['eventEnemy']['levelRow']) for k in before],
                                after=[(k['bnpcBaseId'], k['bnpcNameId'], k['eventEnemy']['levelRow']) for k in step['kills']]))
        gates_before = list(q.get('gates', []))
        rep = ed.get('replace_gates', {})
        for g in rep:
            assert g in gates_before, (qid, g)
        gates = list(dict.fromkeys(rep.get(g, g) for g in gates_before)) + list(ed.get('add_gates', []))
        q['gates'] = gates
        for b in q.get('questBattles', []):
            ent = next((e for e in ed.get('set', []) if e['qb'] == b['questBattleId']), None)
            if ent:
                b['e27Entry'] = dict(seq=ent['seq'], actorId=ent['actor'], promptScene=ent['scenes'][-1], label='INFERRED', lane='gap-data-4')
        q[LANE] = dict(lane='gap-data-4', definitionSource='data/original-client/quests/definitions-e25d.json (questId %d)' % qid,
                       gatesBefore=gates_before, gatesReplaced=rep, gatesAdded=list(ed.get('add_gates', [])), changes=changes,
                       tiling=TILING.get(qid), stillClosed=True, stillClosedBecause=dict(capabilities=q.get('capabilities'), gates=gates),
                       note='scenes/<id>.json is not replaced by this lane; the integrator must apply the same interaction changes to the scene map (SceneDocs reads only scenes/<id>.json).')
        (dst / ('%d.json' % qid)).write_text(json.dumps(q, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
        reg['quests'].append(dict(questId=qid, name=q['name'], file='%s/%d.json' % (LANE, qid), datum=list(rep), label='INFERRED',
                                  changes=len(changes), stillClosed=True, gates=gates, capabilities=q.get('capabilities')))
    for qid, o in OPEN.items():
        reg['open'].append(dict(questId=qid, name=defs[qid]['name'], **o))
    for qid, w in COVERED.items():
        reg['covered'].append(dict(questId=qid, name=defs[qid]['name'], by=w))
    (dst / 'register.json').write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print('wrote', len(reg['quests']), 'definitions + register to', dst)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    build(a.repo_root, a.out)
