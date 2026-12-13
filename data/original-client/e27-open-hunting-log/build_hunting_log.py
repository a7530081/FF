"""Refresh target names and coverage from native TC sheets, preserving the reviewed page snapshot."""
import json
import os
from pathlib import Path
import sys

HOME = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("REPO_ROOT", HOME.parents[2]))
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet


def spawn_index():
    """Group ambient candidates by name and territory across every BNpcBase, once per layout instance."""
    result = {}
    for path in sorted((ROOT / 'data/original-client/spawns').glob('[0-9]*.json')):
        seen = set()
        for group in json.loads(path.read_bytes())['ambient']:
            nid = group['bnpcName']['id']['value']
            rows = group['points']
            instances = {row['instanceId'] for row in rows}
            if len(instances) != group['count'] or seen & instances:
                raise ValueError(f'{path.name}: ambiguous ambient instance count')
            seen.update(instances)
            source = group['levelRange']
            low, high = source['value']
            entry = result.setdefault(nid, {}).setdefault(path.stem, dict(count=0, levelRange=[low, high], tier=source['tier']))
            if entry['tier'] != source['tier']:
                raise ValueError('inconsistent spawn evidence')
            entry['count'] += len(instances)
            entry['levelRange'] = [min(low, entry['levelRange'][0]), max(high, entry['levelRange'][1])]
    return result


def refresh(snapshot, exd):
    spawns = spawn_index()
    base = read_sheet(exd, 'MonsterNoteTarget').rows
    names = read_sheet(exd, 'BNpcName').rows
    notes = read_sheet(exd, 'MonsterNote').rows
    index = {}
    for entry in snapshot['targets']:
        key = entry['monsterNoteTargetId']
        row = base[key]
        n = row['Column1']
        name = names[n]['Column0'] if n else ''
        if key == 0 or not n or not name.strip():
            continue
        if key in index or n != entry['bnpcNameId']:
            raise ValueError('target identity drift')
        entry['bnpcNameTc'] = name
        entry['spawnTerritories'] = spawns.get(n, {})
        index[key] = entry
    valid = {i for i, row in base.items() if i and row['Column1'] and names[row['Column1']]['Column0'].strip()}
    if set(index) != valid:
        raise ValueError('snapshot needs a new target review')
    snapshot['targets'] = list(index.values())
    for group in snapshot['groups']:
        covered = 0
        for page in group['pages']:
            raw = notes[page['rowId']]
            ids = [raw[f'Column{column}'] for column in range(2, 6) if raw[f'Column{column}']]
            if ids != [slot['monsterNoteTargetId'] for slot in page['targets']]:
                raise ValueError('page reference drift')
            for slot in page['targets']:
                match = index[slot['monsterNoteTargetId']]
                for field in ('bnpcNameId', 'bnpcNameTc'):
                    slot[field] = match[field]
            if ids and all(index[i]['spawnTerritories'] for i in ids):
                covered += 1
        group['pagesFullySpawnable'] = covered
    return snapshot


if __name__ == '__main__':
    path = HOME / 'hunting-log.json'
    candidate = refresh(json.loads(path.read_text(encoding='utf8')), Path(os.environ.get('E27_TC_EXD') or os.environ['EXD_ROOT']))
    text = json.dumps(candidate, ensure_ascii=False, indent=1) + '\n'
    if '--out' in sys.argv:
        Path(sys.argv[sys.argv.index('--out') + 1]).write_bytes(text.encode('utf8'))
    elif '--write' in sys.argv:
        path.write_bytes(text.encode('utf8'))
    elif text != path.read_text(encoding='utf8'):
        raise SystemExit('review changes before using --write')
