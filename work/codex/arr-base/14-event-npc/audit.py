"""Audit level-row-only NPCs against the actual territory tables and Quest listener windows."""
import argparse
import json
from pathlib import Path


def load(path):
    return json.loads(path.read_bytes())


def inventory(root):
    data = root / 'data/original-client'
    catalog = load(data / 'quests/definitions-e25d.json')['quests']
    native = load(data / 'quests/npc-placements-e25d.json')
    rows = []
    for quest in catalog:
        if 'event-npc' not in quest['capabilities']:
            continue
        for step in quest['steps']:
            for actor in step['targetEnpc']:
                base, terr = actor['enpcBaseId'], actor['territoryId']
                placements = [p for p in native['placements'] if p['enpcBaseId'] == base and p['territory'] == terr]
                if not placements or not all(p.get('source') == 'level-row' for p in placements):
                    continue
                front = load(data / f'npcs/{terr}.json')['npcs']
                rows.append(dict(questId=quest['questId'], seq=step['seq'], npc=base, territory=terr,
                                 catalogLevel=actor['levelRow'], levels=[p['levelRow'] for p in placements],
                                 frontendInstances=[p['instanceId'] for p in front if p['enpcBaseId'] == base],
                                 windows=[w for w in native['questConditional']
                                          if w['questId'] == quest['questId'] and w['enpcBaseId'] == base]))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path)
    print(json.dumps(inventory(parser.parse_args().checkout), ensure_ascii=False, indent=2))
