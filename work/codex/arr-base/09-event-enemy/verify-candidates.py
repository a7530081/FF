"""Compare full generated outputs, then replay altered placement inputs in an isolated 09 clone."""
import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def read(path):
    return json.loads(path.read_bytes())


def by_id(doc, qid):
    quest, = (q for q in doc['quests'] if q['questId'] == qid)
    return quest


def run_builder(root, work, groups, case):
    src = work / (case + '.json')
    src.write_text(json.dumps(groups, ensure_ascii=False), encoding='utf-8')
    out = work / case
    env = dict(os.environ, E25C_SPAWNS=str(src))
    result = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(root / 'work/e25d/tools/build_playable_e25d.py'), str(out)],
                            cwd=root, env=env, capture_output=True)
    return result, out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', type=Path, required=True)
    args = ap.parse_args()
    root = args.root.resolve()
    if not root.is_relative_to(Path(__file__).resolve().parent) or not (root / '.git').is_dir():
        ap.error('use an independent Git clone inside the 09 layer')
    before, after = root / '.catalog-before', root / '.catalog-after'
    names = {p.name for p in before.glob('*.json')}
    assert names == {p.name for p in after.glob('*.json')} and len(names) == 6
    for name in sorted(names):
        old, new = read(before / name), read(after / name)
        if name == 'data-ready.json':
            field, = by_id(old, 65646)['eventEnemyGroups']
            assert len(field['members']) == 6 and all(e['levelRow'] is None for e in field['members'])
            field['fieldObservations'] = field['members']
            field['members'] = []
            field['kind'] = 'quest-gated field observations (no native Level row)'
            counted, = by_id(new, 65917)['eventEnemyGroups']
            assert [m['levelRow'] for m in counted['members']] == [3838969]
        assert old == new, name

    work = Path(tempfile.mkdtemp(prefix='placement-probes-', dir=root))
    groups = read(root / 'data/original-client/quests/spawn-groups-e25d.json')
    source, = (g for g in groups['groups'] if g['questId'] == 65917 and g['seq'] == 1)
    first, duplicate = source['placements']
    assert first == duplicate and first['levelRow'] == 3838969
    # Keep coordinates identical and change the native row: they must remain distinct.
    synthetic = copy.deepcopy(first)
    synthetic['levelRow'] = 9999901
    source['placements'].append(synthetic)
    proc, out = run_builder(root, work, groups, 'distinct-rows')
    assert proc.returncode == 0, proc.stderr.decode(errors='replace')[-500:]
    found, = by_id(read(out / 'data-ready.json'), 65917)['eventEnemyGroups']
    assert [m['levelRow'] for m in found['members']] == [3838969, 9999901]

    # Two incompatible locations for a single native row must stop the build.
    source['placements'].pop()
    duplicate['position'][0] += 1
    proc, _ = run_builder(root, work, groups, 'conflict')
    assert proc.returncode and b'invalid or conflicting counted placement' in proc.stderr
    print('six outputs compared; duplicate reference, distinct native rows, conflicting placement and six null-row observations verified')
