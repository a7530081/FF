"""Replay the registered 65964 scenes against synthetic responses. Never play the credits."""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DATA = ROOT / 'data'
OUT = HERE.parent / 'arr-city-rules/hope-ops.json'
sys.path.insert(0, str(ROOT / 'work/original-client-run'))
from scene_flow import SceneRun


def read(name):
    return json.loads((DATA / name).read_bytes())


def require(value, reason):
    if not value:
        raise ValueError('65964 ' + reason)


def build():
    q, = [v for v in read('original-client/quests/playable.json')['quests'] if v['questId'] == 65964]
    require(q['requirements']['previous'] == [65963] and q['rewards']['gil'] == 10000, 'handoff')
    require([p['id'] for p in read('story/msq/quests/67116.json')['requirements']['previousQuests']] == [65964],
            'next expansion')
    doc = read('original-client/quests/scenes/65964.json')
    lua = read('story/scenes/65964.json')
    scenes = {s['scene']: s['steps'] for s in lua['scenes']}
    clips = {i: [lua['defines'][v['args'][0]['define']]['value'] for v in scenes[i]
                 if v['method'] == 'PlayCutScene'] for i in (1, 5)}
    require(clips == {1: [730], 5: [781, 731, 732, 753, 733, 754]}, 'clip references')
    require([s['scene'] for s in doc['unusedScenes']] == [5], 'review credits separately')
    require([s['method'] for s in scenes[4] if s['method'] in
             ('YesNo', 'CancelEventScene', 'QuestReward', 'QuestCompleted')] ==
            ['YesNo', 'CancelEventScene', 'QuestReward', 'QuestCompleted'], 'confirmation order')
    require(next(s for s in scenes[4] if s['method'] == 'YesNo')['args'][-1] == {'define':'DEFAULT_NO'},
            'default refusal')
    ops = {}
    for stage, npc, row, plan, op in [(0, 1006384, 4261335, [0, 1, 2], 'accept'),
                                     (255, 1007603, 5419594, [4], 'complete')]:
        step, = [s for s in q['steps'] if s['seq'] == stage]
        target, = step['targetEnpc']
        require((target['enpcBaseId'],target['territoryId'],target['levelRow']) == (npc,155,row), 'site')
        interaction, = [s for s in doc['interactions'] if s['sequence'] == stage and s['actor']['id'] == npc]
        require([v['scene'] for v in interaction['playPlan']] == plan, 'registered plan')
        for answer in ([], [0], [1] if stage == 0 else [1, 0]):
            replay = SceneRun(65964, interaction, 65964, row, npc=npc)
            require(not replay.start().rules and replay.cur == plan[0], 'initial scene')
            first = replay.on_return(plan[0], answer)
            if answer[:1] != [1]:
                require(replay.done and not first.rules, 'cancellation')
                continue
            rule, = first.rules
            expected = dict(type='quest-op', op=op, questId=65964, npc=npc)
            if stage == 255:
                expected['choice'] = 0
            require(rule == expected, 'operation')
            for scene in plan[1:]:
                require(replay.cur == scene and not replay.on_return(scene, []).rules, 'follow-up')
            require(replay.done, 'end')
            ops[op] = rule
    return ops


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    content = json.dumps(build(), indent=2) + '\n'
    if args.write:
        OUT.write_bytes(content.encode())
    if args.check:
        require(OUT.read_text(encoding='utf8') == content, 'fixture drift')
    print('PASS 65964 offer, refusal, reward and link to 67116. Credits and live timing OPEN.')
