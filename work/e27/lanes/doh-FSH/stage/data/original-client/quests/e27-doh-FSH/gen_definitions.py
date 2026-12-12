"""E27 lane doh-FSH: writes the playable.json-shaped definitions and scene maps of the two 漁師 quests that need only served capabilities
(66670 如何加入漁師行會 = guild-join dialogue, 66643 代理漁頭希希蒲 = accept + report), by the same structure rule as scene_mapper.py
('structure:offer' / 'structure:reward' / 'join'), from data/story/** and the installed templates (65719 = guild join, 65557 = accept + report).
The scene maps are HAND-BUILT by this rule, not produced by scene_mapper.py (its records.json has no 漁師 quest): label INFERRED.
--selftest: rebuilds the interactions of scenes/65557.json with the same code and requires equality on the generated fields.
run: python -I -B -X utf8 gen_definitions.py [--root REPO] [--out DIR] [--selftest]"""
import copy, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
arg = lambda k, d: Path(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
REPO = arg('--root', HERE.parents[3])
OUT = arg('--out', HERE)
Q = REPO / 'data/original-client/quests'
jl = lambda p: json.loads(Path(p).read_text('utf-8'))
LABEL = 'client-sheet (slot) + client-lua-static (scene) + INFERRED (alignment; hand-built by lane doh-FSH, not scene_mapper.py)'


def returns_of(scene):
    """scene map 'returns': every Lua return with its condition; a conditional empty return is dropped when the same condition also returns a value."""
    rs = [(s.get('condition'), json.dumps(s['args'], ensure_ascii=False, separators=(', ', ': '))) for s in scene['steps'] if s['kind'] == 'return']
    valued = {c for c, a in rs if a != '[]'}
    return [{'cond': c, 'args': a} for c, a in rs if not (a == '[]' and c is not None and c in valued)]


def scene_entry(scene, role):
    steps = scene['steps']
    speakers = sorted({s['speakerKey'] for s in steps if s.get('speakerKey')} | ({'SYSTEM'} if any(s['kind'] == 'system_talk' for s in steps) else set()))
    return {'scene': scene['scene'], 'role': role, 'returns': returns_of(scene), 'isCutscene': False, 'cutscenes': [], 'fadeOutWithoutFadeIn': False,
            'hasFade': any(s['kind'].startswith('fade') for s in steps), 'handsOverItems': any(s['kind'] == 'trade' for s in steps), 'startsQuestBattle': None,
            'speakers': speakers, 'talkLines': sum(1 for s in steps if s['kind'] in ('talk', 'system_talk')),
            'offer': any(s['kind'] == 'quest_offer' for s in steps), 'accepted': any(s['kind'] == 'quest_accepted' for s in steps),
            'reward': any(s['kind'] == 'quest_reward' for s in steps), 'completed': any(s['kind'] == 'quest_completed' for s in steps), 'empty': False}


def interaction(seq, actor, step_type, trigger, scene, role, nxt, basis, confidence='structure'):
    return {'sequence': seq, 'actor': actor, 'trigger': trigger, 'stepType': step_type, 'headScene': scene['scene'], 'scenes': [scene_entry(scene, role)],
            'confidence': confidence, 'basis': basis, 'completesStep': True, 'nextSequenceOnComplete': nxt,
            'playPlan': [{'scene': scene['scene'], 'playAfter': None, 'when': None}], 'hasCutscene': False, 'needsFadeOrZoneMove': False, 'handsOverItems': False,
            'tradeItems': [], 'startsQuestBattle': None, 'label': LABEL}


def npc(rec, evidence='client-sheet'):
    p = rec['placement']
    return {'enpcBaseId': rec['id'], 'name': rec['name'], 'territoryId': p['territoryId'], 'levelRow': p['levelId'], 'position': [round(v, 3) for v in p['position']], 'evidence': evidence}


def build(root_quests, playable, scenes_story):
    pl = {q['questId']: q for q in playable['quests']}
    out = {}
    # ---- 66670: guild join dialogue, shape of 65719 (E21 gen_guild_joins.py); Quest.ClassJobUnlock of 66670 is 0 in the sheet (MEASURED), so no classJobUnlock
    d = root_quests[66670]
    q = copy.deepcopy(pl[65719]); iss = npc(d['issuer'])
    q.update(questId=66670, name=d['name'], nativeId=d['nativeId'], level=1, groups=['class:FSH'], sceneMapFile='scenes/66670.json', sceneSchema=2)
    q['requirements'].pop('classJobUnlock', None); q['requirements'].pop('classJobUnlockNote', None)
    q['requirements'].update(categoryName='所有職業', categoryId=1, previous=[], previousJoin='all', classJobUnlockNote='Quest.ClassJobUnlock = 0 in the sheet (MEASURED); the class comes from 66643 QuestParam CLASSJOB 18')
    q['issuer'] = dict(iss); q['receiver'] = dict(iss, evidence='INFERRED')
    st = q['steps'][0]; st['targetEnpc'] = [dict(iss)]
    st['interactions'][0].update(actorId=iss['enpcBaseId'], actorName=iss['name'])
    q['generatedBy'] = 'data/original-client/quests/e27-doh-FSH/gen_definitions.py (E27 lane doh-FSH): shape of 65719; join answer = the YesNo boolean (event_flow.GUILD_JOIN_RESULT); dispatch INFERRED'
    q.pop('order', None); q.pop('e25cKept', None)
    sc = scenes_story[66670]['scenes'][0]
    actor = {'id': iss['enpcBaseId'], 'define': None, 'name': iss['name'], 'listenerKind': 'offer', 'listenerRow': None, 'condition': None}
    sm = copy.deepcopy(jl(root_quests['_dir'] / 'scenes/65719.json'))
    sm.update(questId=66670, nativeId=d['nativeId'], name=d['name'], level=1, method='lane doh-FSH gen_definitions.py (structure rule of scene_mapper.py; hand-built)')
    ia = interaction(0, actor, 'guild-join-dialogue', 'talk-issuer', sc, 'talk', None, ['join:single-scene'], 'join')
    ia['label'] = LABEL
    sm['interactions'] = [ia]
    sm['evidence'] = {'slots': 'client-sheet', 'scenes': 'client-lua-static', 'alignment': 'INFERRED', 'validationKeys': 'none (hand-built; 65719 is the measured-shape template)'}
    out['66670'] = (q, sm)
    # ---- 66643: accept (scene 0 QuestOffer) + report (scene 2 QuestReward); shape of 65557
    d = root_quests[66643]
    q = copy.deepcopy(pl[65557]); iss = npc(d['issuer']); tgt = npc(d['target'])
    q.update(questId=66643, name=d['name'], nativeId=d['nativeId'], level=1, genre='漁師任務', groups=['class:FSH'], sceneMapFile='scenes/66643.json', capabilities=[], tier='A')
    q.pop('order', None)
    q['requirements'] = {'categoryName': '所有職業', 'categoryId': 1, 'startClassJobId': None, 'previous': [66670], 'previousJoin': 'all', 'evidence': 'client-sheet'}
    q['issuer'] = iss; q['receiver'] = tgt
    q['rewards'] = {'gil': d['rewards']['gil'], 'expFactor': d['rewards']['expFactor'], 'expAmount': None,
                    'items': [{'itemId': i['itemId'], 'name': i['name'], 'count': i['count']} for i in d['rewards']['items']], 'optionalItems': [],
                    'systemRewards': [], 'evidence': 'client-sheet'}
    s0, s255 = copy.deepcopy(pl[65557]['steps'][0]), copy.deepcopy(pl[65557]['steps'][-1])
    s0['targetEnpc'] = [dict(iss)]
    s0['journalText'] = d['text']['journal'][0]['text']
    s0['interactions'][0].update(actorId=iss['enpcBaseId'], actorName=iss['name'])
    s0['scenes'] = [{'scene': 0, 'offer': True, 'accepted': True, 'reward': False, 'completed': False}]
    s255['targetEnpc'] = [dict(tgt)]
    s255['todos'] = [{'index': 0, 'text': d['objectives']['todos'][0]['text'], 'qty': 1, 'counter': 'UI8AL', 'counterMax': 0}]   # sheet ToDo qty is 0 (MEASURED); 1 = one talk, as the 65557 report todo
    s255['journalText'] = d['text']['journal'][-1]['text']
    s255['interactions'][0].update(actorId=tgt['enpcBaseId'], actorName=tgt['name'])
    s255['scenes'] = [{'scene': 2, 'offer': False, 'accepted': False, 'reward': True, 'completed': True}]
    q['steps'] = [s0, s255]
    q['generatedBy'] = 'data/original-client/quests/e27-doh-FSH/gen_definitions.py (E27 lane doh-FSH): shape of 65557 accept + report; scene map hand-built by the structure rule (INFERRED)'
    sm = copy.deepcopy(jl(root_quests['_dir'] / 'scenes/65557.json'))
    sm.update(questId=66643, nativeId=d['nativeId'], name=d['name'], level=1, sequences=[0, 255], noScene=[],
              method='lane doh-FSH gen_definitions.py (structure rule of scene_mapper.py; hand-built)')
    sm['evidence'] = {'slots': 'client-sheet', 'scenes': 'client-lua-static', 'alignment': 'INFERRED', 'validationKeys': 'none (hand-built; selftest compares the same code on 65557)'}
    scs = scenes_story[66643]['scenes']
    a0 = {'id': iss['enpcBaseId'], 'define': 'ACTOR0', 'name': iss['name'], 'listenerKind': 'offer', 'listenerRow': None, 'condition': None}
    a1 = {'id': tgt['enpcBaseId'], 'define': 'ACTOR1', 'name': tgt['name'], 'listenerKind': 'npc', 'listenerRow': 0, 'condition': [0, 0]}
    sm['interactions'] = [interaction(0, a0, 'accept', 'talk-issuer', scs[0], 'offer', 255, ['structure:offer', 'join:speaker-name']),
                          interaction(255, a1, 'report', 'talk', scs[2], 'reward', None, ['structure:reward', 'join:speaker-name'])]
    out['66643'] = (q, sm)
    return out


def main():
    rq = {k: jl(REPO / f'data/story/quests/quests/{k}.json') for k in (66670, 66643)}
    rq['_dir'] = Q
    pb = jl(Q / 'playable.json')
    ss = {k: jl(REPO / f'data/story/scenes/{k}.json') for k in (66670, 66643, 65557)}
    if '--selftest' in sys.argv:
        ref = jl(Q / 'scenes/65557.json')
        d = jl(REPO / 'data/story/quests/quests/65557.json')
        sc = ss[65557]['scenes']
        mine = {0: interaction(0, None, 'accept', 'talk-issuer', sc[0], 'offer', 1, []), 255: interaction(255, None, 'report', 'talk', sc[2], 'reward', None, [])}
        bad = []
        for r in ref['interactions']:
            if r['sequence'] in mine:
                for k in ('returns', 'speakers', 'talkLines', 'offer', 'accepted', 'reward', 'completed', 'handsOverItems', 'hasFade', 'isCutscene', 'fadeOutWithoutFadeIn'):
                    a, b = r['scenes'][0][k], mine[r['sequence']]['scenes'][0][k]
                    if a != b:
                        bad.append((r['sequence'], k, a, b))
        print('selftest 65557 seq 0/255:', 'OK' if not bad else bad)
        return 1 if bad else 0
    out = build(rq, pb, ss)
    for qid, (q, sm) in out.items():
        for sub, obj in ((qid + '.json', {'schema': 'e27-doh-FSH-definition/1', 'status': 'DEFINITION ONLY: inert until registered (register.json); nothing was run in the client or the server', 'quest': q}),
                         ('scenes/' + qid + '.json', sm)):
            p = Path(OUT) / sub
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print('wrote', list(out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
