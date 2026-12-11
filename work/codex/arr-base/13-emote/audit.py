"""List emote steps and objective targets from the tested catalog and actual playable list."""
import json
import sys
from pathlib import Path


def inspect(root):
    data = root / 'data/original-client/quests'
    playable = {q['questId'] for q in json.loads((data / 'playable.json').read_bytes())['quests']}
    rows = []
    for q in json.loads((data / 'definitions-e25d.json').read_bytes())['quests']:
        for s in q['steps']:
            if s['type'] == 'use-emote':
                rows.append(dict(quest=q['questId'], seq=s['seq'], emotes=s.get('emoteIds', []),
                                 targets=[n['enpcBaseId'] for n in s['targetEnpc']],
                                 listed=q['questId'] in playable))
    return rows


if __name__ == '__main__':
    print(json.dumps(inspect(Path(sys.argv[1])), indent=2))
