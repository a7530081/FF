"""Check that only inferred name rows changed on the isolated 11 + 10c stack."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess

def read(path):
    return json.loads(path.read_bytes())

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
args=parser.parse_args()
root=args.root.resolve()
layer=Path(__file__).resolve().parent
if not root.is_relative_to(layer.parents[2]) or not (root/'.git').is_dir():
    parser.error('an independent clone with staged 11 prerequisites is required')
def prior(name):
    return subprocess.check_output(['git','-C',str(root),'show',':'+name])
q='data/original-client/quests/'
audit=read(layer/'audit.json')
key=lambda x:(x['questId'],x['seq'],x['bnpcBaseId'])
approved={(r['quest'],r['seq'],r['base']):r['legacyNames'][0] for r in audit['rows'] if r['decision']=='inferred'}
before=json.loads(prior(q+'kill-bindings.json'))
after=read(root/(q+'kill-bindings.json'))
added=[r for r in after['bindings'] if r.get('rule')=='IC-E25D-KILL-E4']
assert {key(r):r['bnpcNameId'] for r in added}==approved and len(added)==14
assert [r for r in after['bindings'] if r not in added]==before['bindings']
assert {k:v for k,v in after.items() if k not in ('bindings','e25d')}=={k:v for k,v in before.items() if k not in ('bindings','e25d')}
spawn=q+'spawn-groups-e25d.json'
raw=(root/spawn).read_bytes()
assert raw==prior(spawn)
groups=json.loads(raw)
o=root/'work/e25d/out'
generated={}
for name in ['definitions','data-ready','playable','playable-rules-ready','playable-before-after','playable-blocked']:
    a=read(o/'10c-before'/(name+'.json')); b=read(o/'10c-final'/(name+'.json'))
    if name in ('definitions','playable-blocked'):
        field='quests' if name=='definitions' else 'blocked'
        old={x['questId']:x for x in a[field]};new={x['questId']:x for x in b[field]}
        assert list(old)==list(new)
        changed=[k for k in old if old[k]!=new[k]]
        assert set(changed)=={k[0] for k in approved}
        generated[name]={'rows':len(old),'order_and_membership_unchanged':True,'changed':changed}
    elif name=='playable-before-after':
        assert dict(a,topBlockReasons=[])==dict(b,topBlockReasons=[])
        generated[name]={'changes':['topBlockReasons']}
    else:
        assert a==b
        generated[name]={'unchanged':True,'count':len(b.get('quests',[]))}
out={'approved':len(added),'quests':len({k[0] for k in approved}),'remaining_candidates':59-len(added),
     'eligible_without_other_gates':0,'controls':len(audit['controls']),
     'before_bindings':len(before['bindings']),'after_bindings':len(after['bindings']),
     'spawn_sha256_before_and_after':sha256(raw).hexdigest(),'groups':dict(Counter(g['kind'] for g in groups['groups'])),
     'placements_including_field':sum(len(g['placements']) for g in groups['groups']),
     'unnamed_placements':len(groups['unnamedPlacements']),'outputs':generated}
args.out.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(out['approved'],out['quests'],out['groups'])
