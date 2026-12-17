"""Verify the 22 opt-in dialogues against stage-1, local placements and existing scene records."""
import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CLIENT = ROOT / 'data/original-client'
SCENES = ROOT / 'data/story/scenes'
ZONES = (128, 129, 131, 132, 133)


def read(source):
    return json.loads(source.read_text(encoding='utf-8-sig'))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode()).hexdigest()


def build():
    stage = read(CLIENT / 'systems/doh-stage1/stage1.json')
    classes = {c['abbr']: c['classJob'] for c in stage['classes']}
    assert sorted(classes.values()) == list(range(8, 19))
    npc_tables = {z: read(CLIENT / f'npcs/{z}.json')['npcs'] for z in ZONES}
    quests = []
    for job, job_id in classes.items():
        initial, = [q for q in stage['quests'] if q['class'] == job and q['kind'] == 'guild-join']
        intro, = [q for q in stage['quests'] if q['class'] == job and q['kind'] == 'talk']
        assert initial['previous'] == [] and intro['previous'] == [initial['quest']]
        assert initial['issuer'] == intro['issuer'] and intro['target'] and not initial['target']
        assert not initial['reward'] and not intro['reward']['optionalItems']
        assert intro['classJobParam'] == job_id
        for q in (initial, intro):
            qid = q['quest']
            story = read(SCENES / f'{qid}.json')
            assert (story['questId'], story['name']) == (qid, q['name'])
            assert q['level'] == q['classJobCategory']['id'] == 1 and not q['requirements']
            steps = []
            for seq, npc in [(0, q['issuer']), (255, q['target'])]:
                if not npc:
                    continue
                role = 'issuer+target' if q is initial else ('issuer' if not seq else 'target')
                (zone, actor), = [(z, a) for z, rows in npc_tables.items() for a in rows if a['enpcBaseId'] == npc]
                slot = actor['instanceId']
                lv = actor['levelRow']
                assert (lv['row'], lv['territory'], lv['match']) == (slot, zone, 'instanceId')
                assert actor['spawn']['policy'] == 'standing'
                link, = [h for h in actor['handlers'] if h.get('questId') == qid]
                assert (link['handlerId'], link['role'], link['level'], link['kind']) == (qid, role, 1, 'Quest')
                method = 'YesNo' if q is initial else ('QuestOffer' if not seq else 'QuestReward')
                scene, = [s for s in story['scenes'] if any(k.get('method') == method for k in s['steps'])]
                index = scene['scene']
                assert index == (0 if not seq else 2 if job == 'FSH' else 1)
                methods = [s.get('method') for s in scene['steps']]
                assert 'return' in methods
                if q is initial:
                    assert not {'QuestOffer', 'QuestReward'}.intersection(methods)
                else:
                    assert story['defines']['ACTOR1' if seq else 'ACTOR0']['value'] == npc
                    assert story['defines']['CLASSJOB']['value'] == job_id
                    assert ('QuestCompleted' if seq else 'QuestAccepted') in methods
                steps.append(dict(seq=seq, op='accept' if q is intro and not seq else 'complete',
                                  npc=npc, instance=slot, territory=zone, position=actor['position'],
                                  scenes=[index], role=role))
            quests.append({'questId': qid, 'class': job, 'kind': q['kind'], 'nativeId': story['nativeId'],
                           'stageHash': digest(q), 'sceneHash': digest(story), 'steps': steps})
    assert len({q['questId'] for q in quests}) == 22 and sum(len(q['steps']) for q in quests) == 33
    return dict(schema=1, quests=quests)


if __name__ == '__main__':
    actual = build()
    data = (HERE / 'plans.json').read_bytes().replace(b'\r\n', b'\n')
    if actual != json.loads(data):
        raise SystemExit('Artisan introduction sources changed. Review before using.')
    print('PASS 11 classes, 22 dialogues, 33 placement/scene checks', hashlib.sha256(data).hexdigest())
