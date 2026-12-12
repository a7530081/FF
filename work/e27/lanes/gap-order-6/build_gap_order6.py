#!/usr/bin/env python
"""Generator for lane gap-order-6 (not part of the patch; kept here as the record of how register.json and the definitions were made).

Reads (read-only): data/story/scenes, data/original-client/quests/{scenes,definitions-e25d.json}, work/codex/arr-base/quest-status.json,
work/e25c/tools + work/lane-scenes (only to import the Sapphire 3.3 reference table; nothing there is run or written),
other lanes' patches (to find covered quests).  Writes only into the stage directory given as argv[1] (outside the repo).

Usage: python -I -B -X utf8 build_gap_order6.py <stage_dir>
"""
import hashlib
import json
import re
import sys
import glob
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path('D:/Download/remake')
STAGE = Path(sys.argv[1])
Q = ROOT / 'data/original-client/quests'
OUT = STAGE / 'data/original-client/quests/e27-gap-order-6'
OUT.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(ROOT / 'work/e25c/tools'))
sys.path.insert(0, str(ROOT / 'work/lane-scenes'))
import scene_event_order as SE  # noqa: E402  (import only)

SM, SR = SE.SM, SE.SR
RECS = SM.load_records()
SAPH = SR.load_methods()


def jload(p):
    return json.loads(Path(p).read_text('utf-8'))


STATUS = jload(ROOT / 'work/codex/arr-base/quest-status.json')
ROWS = sorted((e for e in STATUS if e.get('status') == 'OPEN' and 'order-dp' in (e.get('reason') or '')), key=lambda e: e['id'])
SLICE = [e['id'] for e in ROWS][5::6]
DEFS = {x['questId']: x for x in jload(Q / 'definitions-e25d.json')['quests']}

# ---- covered quests: another lane ships a definition file for the quest id
COVER = {}
ALSO = {}
for p in sorted(glob.glob(str(ROOT / 'work/e27/lanes/*/*.patch'))):
    lane = p.replace('\\', '/').split('/lanes/')[1].split('/')[0]
    if lane == 'gap-order-6':
        continue
    for ln in open(p, encoding='utf-8', errors='replace'):
        m = re.match(r'\+\+\+ b/data/original-client/quests/e27[^/]*/(\d+)\.json', ln)
        if m and int(m.group(1)) in SLICE:
            qid = int(m.group(1))
            if lane.startswith('gap-') and qid != 65748:
                ALSO.setdefault(qid, set()).add(lane)  # sibling gap lane: not in the task's skip list, rows still emitted
            else:
                COVER.setdefault(qid, set()).add(lane)


# ---- helpers over the decoded script
def script(q):
    return jload(ROOT / ('data/story/scenes/%d.json' % q))


def norm(step):
    return json.dumps({k: v for k, v in step.items() if k != 'i'}, sort_keys=True, ensure_ascii=False)


def body_hash(sc):
    return hashlib.sha1('|'.join(norm(x) for x in sc['steps']).encode()).hexdigest()


def is_bare(sc):
    return all(x.get('kind') == 'return' and not x.get('args') and not x.get('condition') for x in sc['steps'])


def speakers(sc):
    return sorted({x.get('speakerKey') for x in sc['steps'] if x.get('speakerKey')})


def ev_text(n, has):
    return {'kind': 'scene-text', 'scene': n, 'has': has}


def ev_spk(n, keys):
    return {'kind': 'scene-speakers', 'scene': n, 'keys': keys}


def ev_key(n, has):
    return {'kind': 'text-key', 'scene': n, 'has': has}


def ev_bare(ns):
    return {'kind': 'bare', 'scenes': ns}


def ev_same(ns):
    return {'kind': 'same-body', 'scenes': ns}


def ev_journal(seq, has):
    return {'kind': 'journal', 'seq': seq, 'has': has}


def ev_def(name, value):
    return {'kind': 'define', 'name': name, 'value': value}


def ev_name(sheet, rid, name):
    return {'kind': 'name', 'sheet': sheet, 'id': rid, 'name': name}


def ev_method(n, m):
    return {'kind': 'scene-method', 'scene': n, 'method': m}


def ev_note(t):
    return {'kind': 'note', 'text': t}


def sapphire(q, aid, seq):
    rec = RECS.get(str(q))
    if rec is None or q not in SAPH:
        return None
    ref = SE.ref_key(SAPH, q, rec)
    rs, hit = set(), False
    for (ra, rseq), s in ref.items():
        if ra == aid and (rseq is None or rseq == seq):
            rs |= s
            hit = True
    return sorted(rs) if hit else None


# ---- manual verdicts: (quest, seq, actorId, mapHead) -> dict(label, rule, use, proposed, evidence, measure, note)
M = {}


def man(q, seq, aid, head, label, rule, ev, use=None, proposed=None, measure=None, note=None):
    M[(q, seq, aid, head)] = dict(label=label, rule=rule, evidence=ev, use=use if use is not None else head,
                                  proposed=proposed, measure=measure, note=note)


# 65605 追蹤內鬼 (wait-at-location x3 + EObj, scenes only differ by text id / SYSTEM wording)
sem65605 = 'semantic order of the three SYSTEM scenes (first / again / once more) = sequences 1 / 2 / 3'
man(65605, 1, 2004652, 4, 'INFERRED', 'semantic-order', [ev_text(4, '有異端嫌疑的騎兵離開了'), ev_key(4, 'SYSTEM_000_020'), ev_journal(1, '等待'), ev_note(sem65605)])
man(65605, 2, 2004653, 12, 'INFERRED', 'semantic-order', [ev_text(12, '又離開了'), ev_key(12, 'SYSTEM_000_040'), ev_note(sem65605)])
man(65605, 3, 2004654, 17, 'INFERRED', 'semantic-order', [ev_text(17, '再次離開了'), ev_key(17, 'SYSTEM_000_060'), ev_note(sem65605)])
tid = 'text-id adjacency: the lancer scene carries the editor id right after the SYSTEM scene of the same sequence (020/030, 040/050, 060/070)'
man(65605, 1, 1009988, 5, 'INFERRED', 'text-id', [ev_key(5, 'HERETICLANCER00069_000_030'), ev_key(4, 'SYSTEM_000_020'), ev_note(tid)])
man(65605, 2, 1009989, 13, 'INFERRED', 'text-id', [ev_key(13, 'HERETICLANCER00069_000_050'), ev_key(12, 'SYSTEM_000_040'), ev_note(tid)])
man(65605, 3, 1009990, 18, 'INFERRED', 'text-id', [ev_key(18, 'HERETICLANCER00069_000_070'), ev_key(17, 'SYSTEM_000_060'), ev_note(tid)])
man(65605, 1, 1006453, 10, 'INFERRED', 'text-id', [ev_key(10, 'JEANTREMONT_100_030'), ev_note('the only JEANTREMONT scene with editor id 030; the other four carry _050 (same body, an EQUIV pool): the 030 text is the sequence-1 group (020/030)')])
man(65605, 4, 2004655, 22, 'INFERRED', 'elimination', [ev_key(22, 'HERETICLANCER00069_000_080'), ev_method(22, 'CreateCharacter'),
    ev_note('after the 020/030, 040/050, 060/070 groups only the 080+ group is left; scene 22 (121 steps, editor ids 080-085) is the only scene with those ids; scene 21 is a 1-step handler')])
# 65884 凋零之危
man(65884, 1, 1001710, 1, 'MEASURED', 'content-text', [ev_text(1, '打倒8隻水蜥'), ev_journal(2, '討伐8隻水蜥'), ev_key(1, 'COCOBANI_000_10'), ev_name('ENpcResident', 1001710, '可可巴尼')])
man(65884, 3, 1001710, 2, 'MEASURED', 'content-text', [ev_text(2, '幹得好，活著回來了呢'), ev_text(2, '乙太藥運輸箱'), ev_journal(3, '成功討伐了水蜥'), ev_journal(4, '乙太藥運輸箱'), ev_name('ENpcResident', 1001710, '可可巴尼')])
man(65884, 4, 2001511, 3, 'OPEN', 'reference-conflict', [ev_text(4, '察覺到了敵人的氣息'), ev_journal(4, '調查裝甲運兵車'), ev_name('EObjName', 2001511, '裝甲運兵車'),
    ev_note('seq 4 has two EObj rows (2001511, 2001759) and two handlers: scene 3 (bare) and scene 4 (a one-line pop message, kill step). No script-internal rule says which EObj gets the message; the map (position) gives it to 2001759, Sapphire 3.3 (REFERENCE) to 2001511.')],
    use=3, proposed=[3, 4], measure='quest 65884 seq 4: click 裝甲運兵車 (2001511) first; note whether the enemy-sensed pop message appears, then the second EObj 2001759')
man(65884, 4, 2001759, 4, 'OPEN', 'reference-conflict', [ev_text(4, '察覺到了敵人的氣息'), ev_note('see 2001511: the message scene is 4 or 3 for the two EObjs; low consequence (a single chat line) but unmeasured')],
    use=4, proposed=[3, 4], measure='quest 65884 seq 4: after 2001511, click EObj 2001759 and note whether the pop message appears')
# 66446 洗清嫌疑
man(66446, 1, 1006407, 2, 'INFERRED', 'key-gloss', [ev_key(2, 'FRANCEL_000_020'), ev_name('ENpcResident', 1006407, '弗朗塞爾'), ev_note('speaker key FRANCEL = 弗朗塞爾 (name translation); scene 2 is the only FRANCEL scene before scene 12')])
npc = 'NPCA/NPCB/NPCC follow the ENpc id order 1006408/1006409/1006410 and the tone of the names 慌張/動搖/緊張 (INFERRED, weak individually, consistent together)'
man(66446, 1, 1006408, 3, 'INFERRED', 'semantic-tone', [ev_text(3, '快逃啊'), ev_name('ENpcResident', 1006408, '慌張的騎兵'), ev_note(npc)])
man(66446, 1, 1006409, 4, 'INFERRED', 'semantic-tone', [ev_text(4, '那怪物是什麼東西'), ev_name('ENpcResident', 1006409, '動搖的騎兵'), ev_note(npc)])
man(66446, 1, 1006410, 5, 'INFERRED', 'semantic-tone', [ev_text(5, '哈啊'), ev_name('ENpcResident', 1006410, '緊張的騎兵'), ev_note(npc)])
fr = 'the played scene of a (false-guard, true) pair is the content scene: the guard row (3 <= UI8AL) returns false so its handler never runs; the empty handler before each content scene holds the row number'
man(66446, 2, 1006408, 7, 'INFERRED', 'false-guard-pair', [ev_key(7, 'NPCA_000_060') if False else ev_spk(7, ['NPCA']), ev_bare([6]), ev_note(fr)])
man(66446, 2, 1006409, 9, 'INFERRED', 'false-guard-pair', [ev_spk(9, ['NPCB']), ev_bare([8]), ev_note(fr)])
man(66446, 2, 1006410, 11, 'INFERRED', 'false-guard-pair', [ev_spk(11, ['NPCC']), ev_bare([10]), ev_note(fr)])
man(66446, 2, 1006407, 12, 'MEASURED', 'content-text', [ev_text(12, '先、先救騎兵們'), ev_journal(2, '先救助他的部下們'), ev_spk(12, ['FRANCEL'])])
man(66446, 3, 1006407, 14, 'MEASURED', 'content-text', [ev_spk(14, ['FRANCEL']), ev_method(14, 'PathWalkOut'), ev_journal(3, '救出弗朗塞爾'), ev_note('the 20-step FRANCEL scene is the step-3 talk (he thanks / explains); scene 12 is his repeat line of step 2')])
# 66522 變裝潛入作戰
man(66522, 1, 2002201, 3, 'INFERRED', 'content-text', [ev_text(3, '察覺到了敵人的氣息'), ev_method(3, 'ScenarioMessage'), ev_journal(1, '調查〔…〕'), ev_name('EObjName', 2002201, '排水口'),
    ev_note('step 1 is a kill step started at the drain; the pop message announces the enemies. Sapphire 3.3 reference: scene 3 (REFERENCE tier).')])
man(66522, 2, 2002202, 5, 'MEASURED', 'content-text', [ev_text(5, '經管道聽到了士兵們說話的回聲'), ev_journal(2, '聽到要塞內部的聲音'), ev_name('EObjName', 2002202, '排水口')])
# 69401 堅鋼龜的巨蛋
man(69401, 1, 2002646, 3, 'EQUIV', 'equiv-body', [ev_same([3, 5]), ev_method(3, 'LogMessage'),
    ev_note('both bodies are one LogMessage(LOG_MSG_EVENT_POP_MESSAGE) guarded by not IsBattleNpcOwner (a chat-log line shown only when someone else owns the enemy): no visible difference for a solo player')], use=3, proposed=[3, 5])
man(69401, 1, 2002043, 5, 'EQUIV', 'equiv-body', [ev_same([3, 5]), ev_method(5, 'LogMessage')], use=5, proposed=[3, 5])
man(69401, 3, 1006279, 10, 'MEASURED', 'hook-join', [{'kind': 'hook', 'hook': 'getNpcTradeItemInfo', 'has': ['SEQ_3', 'ACTOR0']}, ev_def('ACTOR0', 1006279), ev_method(10, 'NpcTrade'), ev_name('ENpcResident', 1006279, '朗德內爾')])
# 66003 芳香的陸上勇者
man(66003, 1, 1002629, 1, 'INFERRED', 'key-gloss', [ev_spk(1, ['RHOTWYDA']), ev_def('ACTOR1', 1002629), ev_name('ENpcResident', 1002629, '羅特威達'),
    ev_note('RHOTWYDA = 羅特威達 (transliteration); scene 1 is the only speaking scene between the offer (0) and the NpcTrade scene 5')])
# 65748 月與影
man(65748, 2, 1010606, 8, 'CORRECTED', 'content-text', [ev_spk(8, ['NINJA00212', 'PERIMUHAURIMU']), ev_bare([5, 6, 7, 9, 10, 11, 12, 13, 14, 16, 17, 18, 19, 20, 21]),
    ev_note('scene 8 opens with PERIMUHAURIMU and is the step-3 talk of 1010607 (see that row); 1010606 is a non-completing NPC of step 2: it takes a bare handler')], use=7, proposed=[5, 6, 7, 9, 10, 11, 12, 13, 14, 16, 17, 18, 19, 20, 21])
man(65748, 3, 1010607, 15, 'CORRECTED', 'content-text', [ev_spk(8, ['NINJA00212', 'PERIMUHAURIMU']), ev_text(8, '他們不是農夫'), ev_journal(4, '持有武器的農民們'), ev_name('ENpcResident', 1010607, '佩利姆・哈烏利姆'),
    ev_note('first speaker of scene 8 = the clicked NPC (same pattern as every joined quest); the journal of step 4 narrates what scene 8 shows (armed farmers dead); scene 15 is a cutscene with no speaker, which the journal of step 5 narrates')], use=8, proposed=[8])
man(65748, 255, 1010601, 28, 'INFERRED', 'key-gloss', [ev_spk(28, ['BYAKUBU']), ev_name('ENpcResident', 1010601, '百部'), ev_note('BYAKUBU = 百部; same key as the order-exact seq 6 row (scene 24)')])
man(65748, 255, 1010140, 29, 'EQUIV', 'equiv-body', [ev_same([25, 29]), ev_spk(29, ['TSUBAME']), ev_name('ENpcResident', 1010140, '燕')], use=29, proposed=[25, 29])
# ---- OPEN quests: explicit corrections / measurements -----------------------------------------------------------
# 66318 seq 3: the quest-battle prompt scene 13 is hosted by 威爾雷德 (Sapphire 3.3 gives 13; the map gives 12 which is a BERTLIANA repeat line)
man(66318, 3, 1006230, 12, 'CORRECTED', 'reference+structure', [ev_method(13, 'YesNoQuestBattle'), ev_journal(3, '和威爾雷德談談'), ev_spk(12, ['BERTLIANA']),
    ev_note('scene 12 speaks as BERTLIANA, which cannot be 威爾雷德 (scene 2 is WILRED); scene 13 is the battle prompt of step 3 (talk to 威爾雷德, QuestBattle 58). Sapphire 3.3 reference: 13 (REFERENCE tier).')], use=13, proposed=[13])
man(66488, 3, 1006490, 7, 'CORRECTED', 'key-gloss+reference', [ev_spk(6, ['NATHELAIN']), ev_name('ENpcResident', 1006490, '納特朗'), ev_note('scene 7 has no speaker (cutscene); scene 6 repeats the NATHELAIN line; Sapphire 3.3 reference: 6 (REFERENCE tier)')], use=6, proposed=[6])


def reference_note(q, aid, seq):
    r = sapphire(q, aid, seq)
    return None if r is None else {'tier': 'REFERENCE (SapphireServer 3.3 script, not TC 7.3 truth)', 'scenes': r}


# gloss tables for the OPEN quests: speaker key -> actor ids (name translation / transliteration, INFERRED)
GLOSS = {
    65682: {'PERIMUHAURIMU': [1010238], 'VKEBBE': [1010198], 'YELLOWJACKETMAN00146': [1010240], 'YELLOWJACKETWOMAN00146': [1010241],
            'BLACKMERCHANT00146': [1010242], 'MILALA': [1010249], 'PIRATE00146': [1010243], 'JACKE': [1009943, 1010237]},
    66080: {'RYSSFLOH': [1003283], 'GLAZRAEL': [1003284], 'YELLOWJACKETA': [1003285, 1003286], 'YELLOWJACKETB': [1003285, 1003286], 'REYNER': [1003282]},
    66883: {'BARTHOLOMEW': [1001821], 'YUGIRI': [1008601, 1008605, 1008608, 1008613], 'KASASAGI': [1008602, 1008603, 1008606, 1008609, 1008614],
            'KIKYOU': [1008602, 1008603, 1008607, 1008610, 1008615], 'ALPHINAUD': [1008600, 1008604, 1008612], 'RAUBAHN': [1008616],
            'MOMODI': [1001353], 'THANCRED': [1008597], 'FRIDURIH': [1001966], 'KATHERINE': [1001968], 'TELEDJIADELEDJI': [1008617]},
    66488: {'NATHELAIN': [1006490], 'DRILLEMONT': [1006444], 'ALPHINAUD': [1006467, 1006491], 'LIONNELLAIS': [1000106]},
    66318: {'WILRED': [1006225, 1006230], 'GUNDOBALD': [1006215], 'BERTLIANA': [1007635]},
}
SKEY_IGNORE = {'SYSTEM', 'POP_MESSAGE'}


def auto_verdict(q, it):
    seq, aid, head = it['sequence'], it['actor']['id'], it['headScene']
    sc_by = {s['scene']: s for s in script(q)['scenes']}
    sc = sc_by[head]
    bare = sorted(n for n, s in sc_by.items() if is_bare(s))
    ref = reference_note(q, aid, seq)
    mname = it['actor'].get('name')
    base = dict(seq=seq, actorId=aid, actorName=mname, mapHead=head)
    if ref:
        base['reference'] = ref
    sp = [k for k in speakers(sc) if k not in SKEY_IGNORE and not re.match(r'^Q\d*$', k)]
    g = GLOSS.get(q, {})
    first = next((x.get('speakerKey') for x in sc['steps'] if x.get('speakerKey') in sp), None)
    foreign = [first] if first in g and aid not in g[first] else []
    cand = []
    if foreign:
        cand = sorted(n for n, s in sc_by.items() if (lambda ks: ks and all(k in g and aid in g[k] for k in ks))([k for k in speakers(s) if k not in SKEY_IGNORE]))
        bodies = {body_hash(sc_by[n]) for n in cand}
        base.update(label='CONTRADICTED' if cand else 'OPEN', rule='key-gloss', use=head, proposed=cand,
                    evidence=[ev_spk(head, speakers(sc)), ev_note('speaker key(s) %s are glossed to other actors (name translation / transliteration): this actor cannot own scene %d' % (foreign, head))],
                    measure='quest %d, seq %d: click %s (%d) and note which scene text appears; candidates by key %s%s' % (q, seq, mname, aid, cand, ' (all share one body, so any is equivalent)' if len(bodies) == 1 and cand else ''))
        return base
    if is_bare(sc):
        base.update(label='EQUIV', rule='equiv-empty', use=head, proposed=bare, evidence=[ev_bare(bare)])
        return base
    pool = sorted(n for n, s in sc_by.items() if body_hash(s) == body_hash(sc))
    if len(pool) > 1 and (not sp or all(k in g and aid in g[k] for k in sp) or q not in GLOSS):
        base.update(label='EQUIV', rule='equiv-body', use=head, proposed=pool, evidence=[ev_same(pool)])
        return base
    cand = sorted({head, *(ref['scenes'] if ref else [])})
    if ref and head in ref['scenes']:
        base.update(label='REF-AGREES', rule='reference-only', use=head, proposed=cand, evidence=[ev_spk(head, speakers(sc)) if speakers(sc) else ev_method(head, sc['steps'][0]['method'])],
                    measure='quest %d, seq %d: click %s (%d); the reference says scene %s, the static script gives no pin' % (q, seq, mname, aid, ref['scenes']))
    else:
        base.update(label='OPEN', rule='position-only', use=head, proposed=cand, evidence=[ev_note('only the scene-map alignment (order-dp) places this actor on scene %d' % head)],
                    measure='quest %d, seq %d: click %s (%d) and record the scene text / cutscene shown%s' % (q, seq, mname, aid, ('; reference says %s' % ref['scenes']) if ref else ''))
    return base


# ---- per-quest extra facts
EXTRA_OPEN = {
    65682: ['seq 7: no scene mapping (talk 賈可 1010237 / ACTOR7 1010239, scenes 54..)', 'seq 2 use-action-at-location: area/EObj scene not mapped (EVENTRANGE0 has no scene)', 'kill (event enemies) seq 4 and quest battle 93'],
    65792: ['kill / event enemies seq 6 (BNpcBase 1246/1390), hand-over seq 7', 'the front must play pairs (plain click vs emote) for each quarrelling NPC: which scene of a pair belongs to which input is unmeasured'],
    65962: ['seq 4: which of the two cutscenes (15 Laurentius, 16 CUT_SCENE_N_01) belongs to the EObj 微弱的光芒 and which to EObj 2005071'],
    65992: ['no scene mapping for seq 1 kills, seq 3, seq 5 (ACTOR6..9), quest battle 50'],
    66080: ['EObj 2001739: scene is a bare handler (8/9) or cutscene 10; the two 黃衫隊陸戰兵 share one name'],
    66318: ['seq 3 rows: EObj 2002272, 1006229/1006231 (NPCA 無 scenes), 1006232/1006233 no scene, 1007605'],
    66488: ['instance-entry rows have no scene (duty entry); EObj 2002481 candidates: bare 4/5 or cutscene 7'],
    66883: ['enter-area seq 2 scene 4 (cutscene) has no listener row in the map; seq 8 keys KASASAGI/KIKYOU sit on unused scenes 33/34'],
}
MEASURE_NOTES = {
    65682: 'DP map is shifted: 男性警備兵 on a YELLOWJACKETWOMAN scene, 黑市商人 on a VKEBBE scene (see CONTRADICTED rows). Shortest live: at seq 1 click each of 佩利姆, 維・凱碧, 男性警備兵, 女性警備兵, the cargo EObj 2004903 once (5 clicks) and write down the text; at seq 2 repeat with the cargo EObj both hidden (隱遁) and not hidden.',
    65792: 'Sapphire 3.3 and the speaker groups (ONOA..ONOD, 3 scenes each) agree: groups (1,2,3) (4,5,6) (7,8,9) (10,11,12) = named quarreller k + partner; the map breaks the one-key-per-NPC invariant. Shortest live: seq 1, click each of the 8 NPCs once without an emote, then use /cry on each named one.',
    65962: 'Shortest live: at seq 4 interact with 微弱的光芒; note whether the Laurentius scene or the short CG appears.',
    65992: 'Shortest live: at seq 4 click 克・莉霞 1005200/1005202/1005203 (three ids, one key KLYHIA): note the text and the Menu.',
    66080: 'Shortest live: at seq 2 click 利斯弗洛, 格拉斯雷爾, both 黃衫隊陸戰兵 and the EObj once.',
    66318: 'Shortest live: at seq 3 click each listed NPC/EObj once.',
    66488: 'Shortest live: at seq 3 click 納特朗 and the entrance EObj 2002481.',
    66883: 'Shortest live: seq 2 click the four NPCs once (their keys are BARTHOLOMEW / YUGIRI / KASASAGI / KIKYOU); seq 8 click 喜鵲 and 桔梗.',
}

BLOCK = {}


def blockers(q):
    d = DEFS[q]
    caps = d.get('capabilities') or []
    served = set(re.findall(r"'([^']+)'", re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', (ROOT / 'work/original-client-run/event_flow.py').read_text('utf-8'), re.M).group(1)))
    return caps, sorted(set(caps) - served)


def reduced_scene(q, n, base_scene=None):
    s = {x['scene']: x for x in script(q)['scenes']}[n]
    kinds = {x['kind'] for x in s['steps']}
    return {'scene': n, 'offer': 'quest_offer' in kinds, 'accepted': 'quest_accepted' in kinds, 'reward': 'quest_reward' in kinds, 'completed': 'quest_completed' in kinds}


def find_it(d, seq, aid):
    for s in d['steps']:
        if s['seq'] == seq:
            for it in s['interactions']:
                if it['actorId'] == aid:
                    return s, it
    return None, None


def build():
    reg = {'schema': 'e27-gap-order-6-register/1', 'lane': 'gap-order-6',
           'selectionRule': "work/codex/arr-base/quest-status.json entries with status OPEN whose reason contains 'order-dp' (173), sorted by id, index %% 6 == 5 (slice 6 of 6) -> %d quests" % len(SLICE),
           'slice': SLICE, 'labels': {'MEASURED': 'content tied to the step by decoded script text/hook/sheet (checker re-derives it)', 'INFERRED': 'rule over MEASURED facts (key gloss, semantic order, text id, elimination, false-guard pair); a note item is prose and not checked',
                                     'EQUIV': 'candidate handlers have identical decoded bodies (bare return or same body): any is behaviour-equivalent, the listed head may be used',
                                     'CORRECTED': 'the scene-map head contradicts the script; `use` is the replacement', 'CONTRADICTED': 'the scene-map head contradicts the script, replacement not unique: see proposed + measure',
                                     'REF-AGREES': 'only the Sapphire 3.3 reference (not TC truth) supports the head', 'OPEN': 'position-only; needs a live observation'},
           'inert': 'Nothing reads these files; the integrator merges. Definition files keep every confidence value as in definitions-e25d.json.',
           'quests': [], 'servable': []}
    defs_written = []
    for q in SLICE:
        d = DEFS[q]
        ent = {'questId': q, 'name': d['name'], 'level': d['level']}
        if q in ALSO:
            ent['alsoDefinedBy'] = sorted(ALSO[q])
        if q in COVER:
            ent.update(status='covered-elsewhere', coveredBy=sorted(COVER[q]))
            reg['quests'].append(ent)
            continue
        m = jload(Q / ('scenes/%d.json' % q))
        caps, unserved = blockers(q)
        verdicts = []
        for it in m['interactions']:
            if it['confidence'] != 'order-dp':
                continue
            key = (q, it['sequence'], it['actor']['id'], it['headScene'])
            av = auto_verdict(q, it)
            if key in M:
                mv = M[key]
                av.update(label=mv['label'], rule=mv['rule'], use=mv['use'], evidence=mv['evidence'])
                av['proposed'] = mv['proposed'] if mv['proposed'] is not None else ([mv['use']] if mv['use'] is not None else [it['headScene']])
                av.pop('measure', None)
                if mv.get('measure'):
                    av['measure'] = mv['measure']
                if mv.get('note'):
                    av['note'] = mv['note']
            verdicts.append(av)
        ent.update(capabilities=caps, unservedCapabilities=unserved, readiness=m['readiness'], noSceneSteps=sorted({n['sequence'] for n in m['noScene']}),
                   verdicts=verdicts, counts={})
        for v in verdicts:
            ent['counts'][v['label']] = ent['counts'].get(v['label'], 0) + 1
        extra = EXTRA_OPEN.get(q, [])
        cleared = all(v['label'] in ('MEASURED', 'INFERRED', 'EQUIV', 'CORRECTED') for v in verdicts) and not extra
        ent['status'] = 'order-cleared' if cleared else 'order-open'
        if extra:
            ent['extraOpenSteps'] = extra
        if q in MEASURE_NOTES:
            ent['shortestMeasurement'] = MEASURE_NOTES[q]
        ent['servableNow'] = bool(cleared and not unserved and q == 65748)
        if ent['servableNow']:
            reg['servable'].append(q)
        if cleared:
            ent['definitionFile'] = 'data/original-client/quests/e27-gap-order-6/%d.json' % q
            ent['definitionEdits'] = write_definition(q, d, verdicts, ent)
            defs_written.append(q)
        reg['quests'].append(ent)
    reg['servable'].sort()
    return reg


def write_definition(q, d, verdicts, ent):
    out = json.loads(json.dumps(d))
    edits = []
    vmap = {(v['seq'], v['actorId']): v for v in verdicts}
    for v in verdicts:
        s, it = find_it(out, v['seq'], v['actorId'])
        if it is None:
            raise SystemExit('no interaction %s' % ((q, v['seq'], v['actorId']),))
        it['e27Basis'] = {'label': v['label'], 'rule': v['rule'], 'use': v['use'], 'pool': v['proposed'] if len(v['proposed']) > 1 else None,
                          'evidence': [e for e in v['evidence'] if e['kind'] != 'note'], 'notes': [e['text'] for e in v['evidence'] if e['kind'] == 'note']}
        if it['e27Basis']['pool'] is None:
            del it['e27Basis']['pool']
        if v['use'] != it['headScene']:
            old = it['headScene']
            it['headScene'] = v['use']
            for pp in it['playPlan']:
                if pp['scene'] == old:
                    pp['scene'] = v['use']
            edits.append({'seq': v['seq'], 'actorId': v['actorId'], 'what': 'headScene %d -> %d' % (old, v['use'])})
    if q == 65748:
        # seq 3 completing interaction moves 15 -> 8; seq 4 gets the cutscene 15 (first completing target 1010611), step scene lists follow
        s3, i3 = find_it(out, 3, 1010607)
        i3['hasCutscene'] = False
        s3['scenes'] = [reduced_scene(q, 8)]
        s4 = [s for s in out['steps'] if s['seq'] == 4][0]
        s4['interactions'] = [{'actorId': 1010611, 'actorName': '不可思議的農婦', 'trigger': 'talk', 'headScene': 15, 'confidence': 'order-dp',
                               'playPlan': [{'scene': 15, 'playAfter': None, 'when': None}], 'hasCutscene': True, 'handsOverItems': False, 'tradeItems': [],
                               'startsQuestBattle': None, 'completesStep': True,
                               'e27Basis': {'label': 'INFERRED', 'rule': 'content-text', 'use': 15, 'evidence': [ev_method(15, 'PlayCutScene'), ev_journal(5, '不可思議的農婦原來是來自多瑪忍村的忍者'), ev_name('ENpcResident', 1010611, '不可思議的農婦')],
                                            'notes': ['scene 15 is the only non-bare handler between 8 and 22 (a cutscene, no speaker); the journal of step 5 narrates its reveal. The first order-dp row of seq 4 is created here (the map has it as noScene).']}}]
        s4['scenes'] = [reduced_scene(q, 15)]
        edits.append({'seq': 3, 'what': 'completing 1010607 head 15 -> 8 (see verdict); scenes [8]'})
        edits.append({'seq': 4, 'what': 'interaction 1010611 -> scene 15 created (the map has seq 4 without a scene); scenes [15]'})
    d_open = [g for g in out.get('gates', []) if 'order-dp' not in g]
    out['gates'] = d_open
    out['e27'] = {'lane': 'gap-order-6', 'status': 'ORDER REASON CLEARED (engineering data, INFERRED where labelled). Nothing was run in the original client; confidence values are left as in definitions-e25d.json.',
                  'gatesAtSource': d.get('gates'), 'blockers': {'unservedCapabilities': ent['unservedCapabilities']},
                  'verdictCounts': ent['counts'], 'note': 'scenes/%d.json (the scene map) is NOT changed by this lane: integrate the heads from this file or from register.json.' % q}
    # steps whose edits are recorded must be listed by seq in definitionEdits
    (OUT / ('%d.json' % q)).write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return edits


reg = build()
(OUT / 'register.json').write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print('slice', len(SLICE), 'covered', sorted(COVER))
for e in reg['quests']:
    print(e['questId'], e['name'], e['status'], e.get('counts'), e.get('unservedCapabilities'))
