"""Offline manifest 139-143 checks. Never load a character or change the served index."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data/original-client'
LANES = ROOT / 'work/e27/lanes'
sys.path.insert(0, str(ROOT / 'work/original-client-run'))
from event_flow import EXPANSION_PLACEMENTS, NpcTable

WINNERS = {144: 'sb', 399: 'hw', 612: 'sb', 635: 'sb', 737: 'sb',
           **dict.fromkeys((621, 813, 815, 817, 819, 820, 844, 962, 987), 'ew')}


def placements(path):
    # Each input is an add-only patch. Consume just placement files, never execute tooling.
    current = None
    lines = []
    with path.open('rb') as source:
        for line in source:
            if line.startswith(b'diff --git '):
                if current is not None:
                    yield current, b''.join(lines)
                current, lines = None, []
            elif line.startswith(b'+++ b/'):
                match = re.fullmatch(rb'\+\+\+ b/data/original-client/npcs/(\d+)\.json', line.strip())
                if match:
                    current = int(match[1])
            elif current is not None and line.startswith(b'+'):
                lines.append(line[1:])
    if current is not None:
        yield current, b''.join(lines)


def main():
    steps = json.loads((LANES / 'integration-manifest.json').read_bytes())['applySteps']
    expected, variants = {}, {}
    for step in steps[138:143]:
        name = step['lane'].split('-')[-1]
        path = ROOT / step['patch']
        if hashlib.sha256(path.read_bytes()).hexdigest().lower() != step['sha256'].lower():
            raise ValueError(path)
        for area, raw in placements(path):
            if area in WINNERS:
                variants.setdefault(area, {})[name] = json.loads(raw)
            if f'data/original-client/npcs/{area}.json' in step.get('exclude', []):
                continue
            if area in expected:
                raise ValueError(('unexpected overlap', area))
            expected[area] = name
            if json.loads(raw) != NpcTable.load(DATA / f'npcs/{area}.json').doc:
                raise ValueError(('source changed', area))
    for area, raw in placements(LANES / 'blk-npcs-shb/blk-npcs-shb.patch'):
        if area in WINNERS:
            variants.setdefault(area, {})['shb'] = json.loads(raw)
    assert len(expected) == 190 and set(expected) == EXPANSION_PLACEMENTS
    for value in ('', '0', 'true', '1'):
        with patch.dict(os.environ, OF_E27_EXPANSION_NPCS=value):
            for area in expected:
                if value == '1':
                    assert NpcTable.load_runtime(DATA, area).territory == area
                else:
                    assert NpcTable.runtime_path(DATA, area) is None
    for area, winner in sorted(WINNERS.items()):
        chosen = NpcTable.load(DATA / f'npcs/{area}.json').doc
        assert chosen == variants[area][winner] and expected.get(area, 'sb') == winner
        for name, other in variants[area].items():
            if name == winner:
                continue
            for key in ('npcs', 'eobjs'):
                def ids(doc):
                    return {x['instanceId'] for x in doc[key]}
                if area in (399, 612, 621, 635, 737, 962, 987):
                    base = {x['instanceId']: x for x in chosen[key]}
                    diff = [x for x in other[key] if x['instanceId'] in base and x != base[x['instanceId']]]
                    if diff:
                        keys = sorted({k for x in diff for k in set(x) | set(base[x['instanceId']])
                                       if x.get(k) != base[x['instanceId']].get(k)})
                        print('REVIEW', area, name, key, len(diff), keys)
                missing = ids(other) - ids(chosen)
                if missing:
                    print('OPEN', area, winner, 'excludes', name, key, len(missing), sorted(missing)[:8])
    for filename, key, field in (('aetherytes', 'aetherytes', 'aetheryteId'), ('zone-lines', 'zoneLines', 'exitInstanceId')):
        rows = {}
        for suffix in ('', 'hw', 'sb', 'shb', 'ew', 'dt'):
            path = DATA / (f'e27-blk-npcs-hw/{filename}.json' if suffix == 'hw'
                           else f'travel/{filename}' + ('-' + suffix if suffix else '') + '.json')
            for row in json.loads(path.read_bytes())[key]:
                rows.setdefault(row[field], []).append(suffix or 'base')
        overlaps = {k: v for k, v in rows.items() if len(v) > 1}
        assert (len(rows), len(overlaps)) == ((226, 45) if key == 'aetherytes' else (187, 17))
        print(field, 'distinct', len(rows), 'overlaps', len(overlaps), list(overlaps.items())[:12])
    print('PASS 190 opt-in placements, 14 designated sources')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    main()
