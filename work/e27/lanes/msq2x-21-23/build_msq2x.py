"""E27 lane msq2x-21-23: build the lane files for main-story patches 2.1-2.3 (stations 142-179 of the msq-arr convergence suffix).

Usage: python -I -B -X utf8 build_msq2x.py <repo root> <output root>
Reads only (never writes the repo): msq-arr.json, definitions-e25d.json, playable.json, quests/scenes/<id>.json, data/story/scenes/<id>.json,
quest-battles/<id>.json, duties/, and `git show HEAD:src/Reimagined.Runs/ClientQuests.cs` / `git ls-files` (read-only git).
Writes <output root>/data/original-client/quests/e27-msq2x-21-23/ (2 definitions, 1 replacement scene map, register.json)
and <output root>/inventory.md (the per-quest table pasted into STATUS.md)."""
import copy
import json
import os
import re
import subprocess
import sys

ROOT, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
Q = os.path.join(ROOT, 'data', 'original-client', 'quests')
LANE = 'e27-msq2x-21-23'
DST = os.path.join(OUT, 'data', 'original-client', 'quests', LANE)
SERVED = {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene'}
FIRST, LAST = 142, 179
# INFERRED patch split: consolegameswiki "Seventh Astral Era Main Scenario Quests" counts 2.1 = 10, 2.2 = 14, 2.3 = 14 (80 for 2.1-2.55,
# equal to the 80 local stations 142-221); first/last issuers cross-checked against msq-arr issuer names (see STATUS.md section 1)
PATCH = {**{s: '2.1' for s in range(142, 152)}, **{s: '2.2' for s in range(152, 166)}, **{s: '2.3' for s in range(166, 180)}}


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def dump(obj, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def git(*args):
    return subprocess.run(['git', '-C', ROOT] + list(args), capture_output=True, encoding='utf-8', check=True).stdout


msq = load(os.path.join(Q, 'msq-arr.json'))
MQ = {q['questId']: q for q in msq['quests']}
DEFS = {q['questId']: q for q in load(os.path.join(Q, 'definitions-e25d.json'))['quests']}
PL = {q['questId']: q for q in load(os.path.join(Q, 'playable.json'))['quests']}
SUF = msq['convergenceSuffix']
STATIONS = {s: SUF[s - 1] for s in range(FIRST, LAST + 1)}
TRACKED = set(git('ls-files', 'data/original-client/duties', 'data/original-client/quest-battles').split())
HEAD_CQ = git('show', 'HEAD:src/Reimagined.Runs/ClientQuests.cs').splitlines()
HANDOVER_LINE = next(i + 1 for i, l in enumerate(HEAD_CQ) if 'if (st.Type == "deliver-item") { p.Seq = q.NextSeq' in l)
_scripts = {}


def script(qid):
    if qid not in _scripts:
        p = os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % qid)
        _scripts[qid] = load(p) if os.path.isfile(p) else None
    return _scripts[qid]


def scene(sc, n):
    return next((s for s in sc['scenes'] if s['scene'] == n), None)


def speakers(s):
    out = []
    for x in s['steps']:
        if x['kind'] == 'talk' and x.get('speakerKey') and x['speakerKey'] not in out:
            out.append(x['speakerKey'])
    return out


def wrong_speaker(qid, d):
    """Completing interactions whose head scene has talk lines but no speaker key named like the actor (script.speakers name join), while some
    key of that scene is named for a DIFFERENT actor. Only keys with a name join are used (MEASURED-static; no guess for unjoined keys)."""
    sc = script(qid)
    out = []
    if sc is None:
        return out
    names = {k: v.get('name') for k, v in sc.get('speakers', {}).items()}
    owners = {}                                         # single-speaker head scenes: key -> actor names using it
    for st in d['steps']:
        for it in st['interactions']:
            s = scene(sc, it['headScene'])
            keys = speakers(s) if s else []
            if len(keys) == 1 and it['actorName']:
                owners.setdefault(keys[0], set()).add(it['actorName'])
    for st in d['steps']:
        for it in st['interactions']:
            if not it['completesStep']:
                continue
            s = scene(sc, it['headScene'])
            keys = speakers(s) if s else []
            if not keys:
                continue
            desc = '/'.join('%s(%s)' % (k, names.get(k) or '?') for k in keys)
            if all(names.get(k) for k in keys) and it['actorName'] not in {names[k] for k in keys}:
                out.append('seq %d %s -> scene %d speaks %s' % (st['seq'], it['actorName'], it['headScene'], desc))
            elif len(keys) == 1 and len(owners.get(keys[0], ())) > 1:
                out.append('seq %d %s -> scene %d speaks %s, a key also heading scenes of %s' % (
                    st['seq'], it['actorName'], it['headScene'], desc, '/'.join(sorted(owners[keys[0]] - {it['actorName']}))))
    return out


def todo_qty(st):
    return max([t.get('qty') or 0 for t in st['todos']] + [0])


def blockers(qid):
    d, m = DEFS.get(qid), MQ[qid]
    out, kinds = [], []
    if d is None:
        return ['no definition in definitions-e25d.json'], ['no-definition']
    uns = sorted(set(d['capabilities']) - SERVED)
    if uns:
        out.append('closed capability: ' + ', '.join(uns))
        kinds.append('unserved-capability')
    for qb in m.get('questBattles') or []:
        p = 'data/original-client/quest-battles/%d.json' % qb['questBattleId']
        out.append('quest battle QB%d (territory %s; file %s)' % (qb['questBattleId'], qb.get('territoryIds'),
                                                                   'tracked in HEAD' if p in TRACKED else ('working tree only' if os.path.isfile(os.path.join(ROOT, p)) else 'absent')))
        kinds.append('quest-battle')
    for ins in m.get('instances') or []:
        p = 'data/original-client/duties/cfc-%d.json' % ins['cfcId']
        out.append('duty %s (CFC %d, IC %d, t%d, %s; duty file %s)' % (ins['name'], ins['cfcId'], ins['instanceContentId'], ins['territoryId'], ins.get('contentType'),
                                                                     'tracked in HEAD' if p in TRACKED else ('untracked working-tree file from another lane' if os.path.isfile(os.path.join(ROOT, p)) else 'absent')))
        kinds.append('instance')
    for st in d['steps']:
        for t in st['todos']:
            if '情感動作' in t['text']:
                out.append('seq %d ToDo 「%s」 is an emote objective (client-sheet ToDo text); no emote id in the data, emote is not a served capability' % (st['seq'], t['text']))
                kinds.append('emote-todo')
        if st['type'] == 'deliver-item' and todo_qty(st) > 1:
            out.append('seq %d deliver-item ToDo qty %d to %d NPCs: HEAD ClientQuests.cs:%d advances a deliver-item step on the first trade' % (
                st['seq'], todo_qty(st), len(st['targetEnpc']), HANDOVER_LINE))
            kinds.append('deliver-multi')
    ws = wrong_speaker(qid, d)
    if ws:
        out.append('scene map contradicts speaker keys: ' + '; '.join(ws))
        kinds.append('wrong-speaker')
    for g in d.get('gates') or []:
        out.append('gate: ' + g)
    if 'hand-over' in d['capabilities']:
        out.append('hand-over needs OF_QUEST_ALLOW_HANDOVER=1 (answer carrier M2 OPEN)')
    return out, kinds


def unassigned_cutscenes(qid, d):
    sc = script(qid)
    planned = {p['scene'] for st in d['steps'] for it in st['interactions'] for p in it['playPlan']}
    return [(s['scene'], [c for x in s['steps'] if x['kind'] == 'cutscene' for c in (x.get('cutsceneIds') or [])])
            for s in sc['scenes'] if any(x['kind'] == 'cutscene' for x in s['steps']) and s['scene'] not in planned]


# ---------------------------------------------------------------- registered quest 1: 69415 拂曉的使命 (no remap; e27Basis for order-dp seq 2)
def build_69415():
    q = copy.deepcopy(DEFS[69415])
    gates = q.pop('gates')
    for st in q['steps']:
        for it in st['interactions']:
            if st['seq'] == 2 and it['completesStep']:
                it['e27Basis'] = ['e27:speaker key FUFULUPA occurs only in scene 4 of the quest (client-lua-static)',
                                  'e27:script.speakers FUFULUPA = 弗弗魯帕 (global-consistent, 7 quests; client-lua-static name join)',
                                  'e27:seq 2 has one target, 弗弗魯帕 1002058 (client-sheet ToDo 和弗弗魯帕對話, listenerRow 2)']
    q['needsTestGrant'] = []
    q['prerequisitesInList'] = True
    q['e27'] = {
        'lane': 'msq2x-21-23', 'station': 152, 'patch': '2.2 (INFERRED)',
        'status': 'REGISTRATION CANDIDATE (engineering data). Nothing was played in the original client.',
        'source': 'definitions-e25d.json quest object; changed: gates removed (kept here), e27Basis on seq 2, playable list keys needsTestGrant/prerequisitesInList',
        'gatesAtSource': gates,
        'sceneMapFile': 'scenes/69415.json (existing, unchanged; it already maps seq 2 1002058 -> scene 4)',
        'open': [
            'scene 5 (THANCRED, 4 lines) and scene 6 (cutscene 460, cut/ffxiv/gaiuse/gaiuse20110, playedByQuests [69415]) are in no playPlan: '
            'like 13 installed quests (e.g. 69411, 69414, 66514) they stay unassigned; INFERRED from text only: scene 5 ends with Thancred saying he will '
            'tell Urianger, cutscene 460 opens with Thancred calling Urianger, so the original likely plays 5 -> 6 around the report; not used',
            'IsAcceptEvent/IsAnnounce have no SEQ_2 branch (only SEQ_1 ACTOR1/2 and SEQ_FINISH ACTOR4/5); how the client offers the seq-2 talk is unmeasured',
            '4 optional (choice) reward items need a choice window; no front choice path is known (same as msq-a 65949)',
        ],
    }
    return q


# ---------------------------------------------------------------- registered quest 2: 66993 先鋒組織 (speaker-pair remap of seq 2/5/8)
# (seq, actorId) -> (completing head scene, repeat scene or None); define order ACTOR2..6 / 9..13 / 16..20 = scene-pair order (MEASURED-static)
REMAP_66993 = {
    (2, 1003282): (4, 5), (2, 1000915): (6, 7), (2, 1000918): (8, 9), (2, 1001000): (10, 11),
    (5, 1009138): (14, None), (5, 1009139): (15, 16), (5, 1000248): (17, 18), (5, 1006263): (19, 20), (5, 1009140): (21, None),
    (8, 1009135): (26, None), (8, 1009136): (27, 28), (8, 1001679): (29, 30), (8, 1001657): (31, 32), (8, 1001691): (33, 34),
}
KEY_66993 = {1003282: 'REYNER', 1000915: 'CARVALLAIN', 1000918: 'RHOSWEN', 1001000: 'HNAANZA', 1009138: 'LAURENTIUS', 1009139: 'ALIANNE',
             1000248: 'CEINGULED', 1006263: 'URSANDEL', 1009140: 'ISILDAURE', 1009135: 'WILRED', 1009136: 'OURCEN', 1001679: 'SYNTGOHT',
             1001657: 'LANDEBERT', 1001691: 'YELLOWMOON'}


def scene_record(sc, n, template):
    s = scene(sc, n)
    rec = copy.deepcopy(template)
    rec.pop('suggestedSceneFlags', None)
    kinds = [x['kind'] for x in s['steps']]
    meth = [x.get('method') for x in s['steps']]
    rec.update(scene=n, role='talk', returns=[{'cond': x.get('condition'), 'args': json.dumps(x['args'], ensure_ascii=False)} for x in s['steps'] if x['kind'] == 'return'],
               isCutscene=False, cutscenes=[], fadeOutWithoutFadeIn=('FadeOut' in meth and 'FadeIn' not in meth), hasFade=('fade' in kinds),
               handsOverItems=False, startsQuestBattle=None, speakers=speakers(s), talkLines=kinds.count('talk'),
               offer=False, accepted=False, reward=False, completed=False, empty=False)
    return rec


def build_66993():
    sc = script(66993)
    q = copy.deepcopy(DEFS[66993])
    gates = q.pop('gates')
    smap = copy.deepcopy(load(os.path.join(Q, 'scenes', '66993.json')))
    template = next(x['scenes'][0] for x in smap['interactions'] if x['sequence'] == 3)
    for st in q['steps']:
        for it in st['interactions']:
            key = (st['seq'], it['actorId'])
            if key not in REMAP_66993:
                continue
            head, rep = REMAP_66993[key]
            it['e27Previous'] = {'headScene': it['headScene'], 'confidence': it['confidence']}
            it['headScene'] = head
            it['playPlan'] = [{'scene': head, 'playAfter': None, 'when': None}]
            it['confidence'] = 'speaker-pair'
            it['repeatScene'] = rep
            it['e27Basis'] = ['e27:speaker key %s occurs only in scene(s) %s of the quest (client-lua-static)' % (
                KEY_66993[it['actorId']], [head] + ([rep] if rep else [])),
                'e27:define order of the seq-%d actors equals the order of the speaker-key scene groups (client-lua-static defines + scenes)' % st['seq'],
                'e27:key-to-name join is romanisation only (script.speakers: no data join) - INFERRED' if not sc['speakers'][KEY_66993[it['actorId']]].get('name')
                else 'e27:script.speakers %s = %s (client-lua-static name join)' % (KEY_66993[it['actorId']], sc['speakers'][KEY_66993[it['actorId']]]['name'])]
    for x in smap['interactions']:
        key = (x['sequence'], x['actor']['id'])
        if key not in REMAP_66993:
            continue
        head, rep = REMAP_66993[key]
        x['e27Previous'] = {'headScene': x['headScene'], 'confidence': x['confidence'], 'scenes': [s['scene'] for s in x['scenes']]}
        x['headScene'] = head
        x['scenes'] = [scene_record(sc, head, template)]
        x['playPlan'] = [{'scene': head, 'playAfter': None, 'when': None}]
        x['confidence'] = 'speaker-pair'
        x['basis'] = ['speaker key %s (client-lua-static)' % KEY_66993[x['actor']['id']], 'actor define order = scene-group order (client-lua-static)']
        x['repeatScene'] = rep
        x['repeatSceneRecord'] = scene_record(sc, rep, template) if rep else None
        x['label'] = 'client-sheet (slot) + client-lua-static (scene, speaker key) + INFERRED (speaker-pair remap, e27 lane msq2x-21-23)'
    used = {s['scene'] for x in smap['interactions'] for s in x['scenes']} | {x['repeatScene'] for x in smap['interactions'] if x.get('repeatScene')}
    smap['e27Previous'] = {'unusedScenes': smap['unusedScenes'], 'readiness': smap['readiness']}
    smap['unusedScenes'] = [u for u in smap['unusedScenes'] if u['scene'] not in used]
    smap['readiness'] = dict(smap['readiness'], stepsWithOrderDpOnly=[])
    smap['e27'] = {'lane': 'msq2x-21-23', 'note': 'replacement for data/original-client/quests/scenes/66993.json; seq 2/5/8 rebuilt from speaker keys, '
                   'old values in e27Previous per interaction; scene 36 (cutscene 538) stays unassigned (OPEN)'}
    q['needsTestGrant'] = [66992]
    q['prerequisitesInList'] = False
    q['e27'] = {
        'lane': 'msq2x-21-23', 'station': 176, 'patch': '2.3 (INFERRED)',
        'status': 'REGISTRATION CANDIDATE (engineering data). Nothing was played in the original client.',
        'source': 'definitions-e25d.json quest object; changed: seq 2/5/8 interactions remapped by speaker key (old values in e27Previous), '
                  'gates removed (kept here), needsTestGrant [66992]/prerequisitesInList false',
        'gatesAtSource': gates,
        'sceneMapFile': 'scenes/66993.json must be REPLACED by %s/scenes/66993.json (SceneDocs reads only scenes/<id>.json)' % LANE,
        'whyRemap': 'generated map gives 雷納 scene 7 (speaker CARVALLAIN), 卡爾瓦蘭 8 (RHOSWEN), 勞倫修斯 17 (CEINGULED), 威爾雷德 30 (SYNTGOHT) '
                    'and 赫・納恩薩 its repeat scene 11; scenes 4/6/10/14/15/26/27/29 were unused',
        'open': [
            'previous quest 66992 絕不倒下 is not installed (quest battle QB89): 66993 runs only after questgrant 66992',
            'scene 36 (cutscene 538) is in no playPlan (precedent: 13 installed quests leave cutscene scenes unassigned); INFERRED from text: '
            'scene 35 (seq 9 阿爾菲諾) ends with FadeOut, so 36 likely follows it',
            'scene 14 (勞倫修斯) has a Menu (還記得勞倫修斯嗎？); the choice only selects lines inside the scene; precedent menus: 66001, 69420',
            'repeat scenes (5,7,9,11,16,18,20,28,30,32,34) are recorded only; no code plays them',
            'speaker-key-to-name join for 12 of 14 keys is romanisation (no data join); define order is the grounding',
        ],
    }
    return q, smap


STALLS = {66725: 'zone 198/205 warp entry has no handler', 66727: 'zone 198/205 warp entry', 66892: 'zone 198/205 warp entry',
          66896: 'zone 198/205 warp entry', 66984: 'zone 198/205 warp entry', 69418: 'scene 17 fade-out/zone-move stall',
          66989: 'scene 14 fade-out/zone-move stall', 66899: 'scene 4 trigger actor is not the step target',
          66978: 'scene 6 trigger actor is not the step target'}


def target(st):
    if st['kills']:
        names = []
        for k in st['kills']:
            if k['name'] not in names:
                names.append(k['name'])
        cnt = {n: sum(1 for k in st['kills'] if k['name'] == n) for n in names}
        return '[' + ','.join(n + (' x%d' % cnt[n] if cnt[n] > 1 else '') for n in names) + ']'
    if st['targetEnpc']:
        return '[%s%s]' % (st['targetEnpc'][0]['name'], '+%d' % (len(st['targetEnpc']) - 1) if len(st['targetEnpc']) > 1 else '')
    return ''


REGISTERED = {69415: 'seq 2 order-dp scene 4 confirmed by speaker key FUFULUPA (named 弗弗魯帕); scenes 5/6 (cutscene 460) unassigned OPEN',
              66993: 'seq 2/5/8 remapped by speaker key (generated map contradicted it); needs questgrant 66992; scene 36 (cutscene 538) unassigned OPEN'}


def inv_row(s, qid):
    m, d = MQ[qid], DEFS.get(qid)
    iss, rec = m['issuer'], m['receiver']
    who = '%s@%s' % (iss['name'], iss.get('territoryName'))
    if rec and rec.get('id') != iss.get('id'):
        who += ' -> %s@%s' % (rec['name'], rec.get('territoryName'))
    elif rec and rec.get('territoryId') != iss.get('territoryId'):
        who += ' -> %s@%s' % (rec['name'], rec.get('territoryName'))
    steps = '; '.join('%s:%s%s' % ('R' if st['seq'] == 255 else st['seq'], st['type'], target(st)) for st in d['steps'] if st['seq'] != 0) if d else '-'
    caps = ','.join(c + ('*' if c not in SERVED else '') for c in d['capabilities']) if d else '-'
    content = []
    for qb in m.get('questBattles') or []:
        content.append('QB%d' % qb['questBattleId'])
    for ins in m.get('instances') or []:
        content.append('%s (CFC %d)' % (ins['name'], ins['cfcId']))
    cs = len(m.get('cutscenes') or [])
    if cs:
        content.append('cutscenes %d' % cs)
    if qid in PL:
        notes = []
        if d and 'hand-over' in d['capabilities']:
            notes.append('hand-over needs OF_QUEST_ALLOW_HANDOVER=1')
        if d and d['requirements']['previous'] and any(x not in PL for x in d['requirements']['previous']):
            notes.append('previous %s not installed (needsTestGrant)' % [x for x in d['requirements']['previous'] if x not in PL])
        if qid in STALLS:
            notes.append('known partial stall (msq-c.md row %d, secondary citation): %s' % (s, STALLS[qid]))
        b = 'installed; ' + ('; '.join(notes) if notes else 'no static blocker (never played)')
        state = 'Y'
    elif qid in REGISTERED:
        b = 'REGISTERED by this lane: ' + REGISTERED[qid]
        state = 'N'
    else:
        bl, _ = blockers(qid)
        b = '; '.join(bl) or 'not installed'
        state = 'N'
    return '| %d | %s | %d | %s | %s | %d | %s | %s | %s | %s | %s |' % (s, PATCH[s], qid, m['name'], who, m['level'], steps, caps or '-', state, b, ', '.join(content) or '-')


def main():
    q1 = build_69415()
    q2, smap2 = build_66993()
    dump(q1, os.path.join(DST, '69415.json'))
    dump(q2, os.path.join(DST, '66993.json'))
    dump(smap2, os.path.join(DST, 'scenes', '66993.json'))
    route = msq['routes']['uldah']
    reg_q = []
    for q, st, files in ((q1, 152, None), (q2, 176, 'scenes/66993.json')):
        i = route.index(q['questId'])
        reg_q.append({'questId': q['questId'], 'name': q['name'], 'file': '%d.json' % q['questId'], 'station': st, 'patch': PATCH[st],
                      'route': 'uldah', 'previous': q['requirements']['previous'], 'previousJoin': q['requirements']['previousJoin'],
                      'next': route[i + 1], 'needsTestGrant': q['needsTestGrant'], 'capabilities': q['capabilities'],
                      'switches': ['OF_SCENES_NEW=1 (empty scenes[] are filled from interactions[] only in that mode; same as the installed post-2.0 quests)'],
                      'sceneMapReplace': files, 'insertAfterPlayable': route[i - 1]})
    not_reg, installed = [], []
    for s, qid in STATIONS.items():
        if qid in PL:
            installed.append({'questId': qid, 'name': MQ[qid]['name'], 'station': s, 'patch': PATCH[s]})
        elif qid not in (69415, 66993):
            bl, kinds = blockers(qid)
            not_reg.append({'questId': qid, 'name': MQ[qid]['name'], 'station': s, 'patch': PATCH[s], 'blockerKinds': sorted(set(kinds)), 'blockers': bl})
    d96 = DEFS[66996]
    st2 = next(st for st in d96['steps'] if st['seq'] == 2)
    proposal = {'questId': 66996, 'name': MQ[66996]['name'], 'status': 'PROPOSAL ONLY (not registered): shape of work/e26 trade-multi.json, which is not in HEAD; '
                'the per-NPC hand-over path (QuestTradeMulti.cs, OF_QUEST_TRADE_MULTI) is working-tree only',
                'trades': [{'seq': 2, 'mode': 'per-npc', 'counter': st2['todos'][0]['counter'], 'need': todo_qty(st2),
                            'items': sorted({(t['eventItemId'], t['name']) for it in st2['interactions'] for t in it.get('tradeItems', [])}),
                            'npcs': [{'enpc': it['actorId'], 'name': it['actorName'], 'tradeScene': it['playPlan'][0]['scene'],
                                      'afterScene': it['playPlan'][1]['scene'] if len(it['playPlan']) > 1 else None, 'confidence': it['confidence']}
                                     for it in st2['interactions'] if it['completesStep']]}],
                'basis': 'definitions-e25d.json seq 2 interactions; each trade scene has the volunteer\'s own speaker key (client-lua-static)',
                'open': ['unassigned cutscene scenes %s' % unassigned_cutscenes(66996, d96)]}
    reg = {
        'schema': 'e27-msq2x-21-23-register/1',
        'lane': 'msq2x-21-23',
        'status': 'engineering data; nothing was played in the original client. INERT: no loader reads this folder (QuestCatalog/QuestPlans read playable.json, '
                  'SceneDocs reads quests/scenes/<id>.json). The integrator merges quests[] into playable.json and replaces scenes files listed in sceneMapReplace.',
        'source': 'stations %d-%d of msq-arr.json convergenceSuffix (method of work/e26/plan/msq-c.md); checker tools/original-client/quests/e27_msq2x_21_23/check.py' % (FIRST, LAST),
        'patchSplit': {'label': 'INFERRED', '2.1': [142, 151], '2.2': [152, 165], '2.3': [166, 179],
                       'basis': 'consolegameswiki Seventh Astral Era Main Scenario Quests (2.1 10, 2.2 14, 2.3 14 quests; 80 for 2.1-2.55 = local stations 142-221); '
                                'issuer names at the boundaries agree with msq-arr (敏菲利亞, 敏菲利亞 / 敏菲利亞, 夕霧 / 敏菲利亞, 斯拉佛伯恩)'},
        'quests': reg_q,
        'installed': installed,
        'notRegistered': not_reg,
        'proposals': [proposal],
        'merge': ['append quests[].file objects to playable.json quests and set order (after insertAfterPlayable)',
                  'replace data/original-client/quests/scenes/66993.json with %s/scenes/66993.json' % LANE,
                  'update derived lists that still call 69415/66993 order-dp or blocked (scenes/index.json, playable-blocked-e25d.json)',
                  'rerun check.py --merged and test_check.py'],
    }
    dump(reg, os.path.join(DST, 'register.json'))
    rows = ['| st | patch | id | TC name | issuer -> receiver | Lv | steps (seq:type[target]) | caps (*=closed) | in playable | exact blocker (not installed) | duty / QB / cutscenes |',
            '|---|---|---|---|---|---|---|---|---|---|---|']
    rows += [inv_row(s, qid) for s, qid in STATIONS.items()]
    with open(os.path.join(OUT, 'inventory.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(rows) + '\n')
    print('wrote', DST, 'registered', len(reg_q), 'open', len(not_reg), 'installed', len(installed))


main()
