"""Recheck generator output against the isolated prerequisite index and two full runs."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root', type=Path, required=True)
args = parser.parse_args()
root = args.root.resolve()
layer = Path(__file__).resolve().parent
if not root.is_relative_to(layer.parents[2]) or not (root / '.git').is_dir():
    parser.error('Expected an independent clone under work/codex with prerequisites through 10 staged')
def read(path):
    return json.loads(path.read_bytes())
def prior(path):
    return json.loads(subprocess.check_output(['git', '-C', str(root), 'show', ':' + path]))
out = root / 'work/e25d/out'
qs = 'data/original-client/quests/'
sg = qs + 'spawn-groups-e25d.json'
old, new = prior(sg), read(root / sg)
assert dict(old, groups=[]) == dict(new, groups=[])
changes = []
for a, b in zip(old['groups'], new['groups'], strict=True):
    if a != b:
        assert dict(a, placements=[]) == dict(b, placements=[])
        changes.append({'quest': b['questId'], 'seq': b['seq'], 'old': [p['levelRow'] for p in a['placements']],
                        'new': [p['levelRow'] for p in b['placements']]})
expected = read(layer.parent / 'verified-placements.json')
assert {(g['quest'],g['seq'],tuple(g['new'])) for g in changes} == {
    (g['quest'],g['seq'],tuple(p['levelRow'] for p in g['verifiedPlacements']))
    for g in expected['groups'] if g['needsReplacement']}
before, after = out / '10b-before', out / '10b-after'
files = sorted(f.name for f in before.glob('*.json'))
assert files == sorted(f.name for f in after.glob('*.json')) and len(files)==6
assert [f for f in files if read(before/f)!=read(after/f)] == ['data-ready.json']
a,b = read(before/'data-ready.json'),read(after/'data-ready.json')
ready = qs+'data-ready-e25d.json'
reference = prior(ready)
replaced=[]
for x,y,z in zip(a['quests'], b['quests'], [next(j for j in reference['quests'] if j['questId']==i['questId']) for i in a['quests']], strict=True):
    if x==y:continue
    assert dict(x,eventEnemyGroups=[]) == dict(y,eventEnemyGroups=[])
    for m,n,installed in zip(x['eventEnemyGroups'],y['eventEnemyGroups'],z['eventEnemyGroups'],strict=True):
        if m==n:continue
        assert dict(m,members=[])==dict(n,members=[]) and m['seq']==installed['seq']
        installed['members']=n['members']
        replaced.append([y['questId'],n['seq']])
assert replaced==[[65917,1],[65977,3],[65977,5]] and reference == read(root/ready)
print(json.dumps({'groups':changes,'unchanged_K1':sum(g['kind']=='event-enemy' for g in new['groups']),
                  'unchanged_unnamed':len(new['unnamedPlacements']),'changed_ready_members':replaced,
                  'ready':b['count'],'other_generated_outputs_unchanged':[f for f in files if f!='data-ready.json']},indent=2))
