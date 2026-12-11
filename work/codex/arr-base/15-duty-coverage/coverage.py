"""Summarize 23 generated sheets, pack10 action matches and data needed for safe admission."""
import argparse, hashlib, json
from pathlib import Path

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root',type=Path,required=True)
parser.add_argument('--drafts',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
root=args.root.resolve()
def read(p):return json.loads(p.read_bytes())
road=read(root/'work/codex/arr-base/roadmap.json')['duties']
known={d['cfc'] for d in read(root/'data/original-client/duties/index.json')['duties']}
mob=read(root/'work/codex/pack10/mob-skills.json')['mobs']
entry_notes={1:'one final instance, matching native link and observed base; offline rules only',
   6:'native final name matches, but legacy base 255 disagrees with observed 14504',
   8:'three same-name legacy final instances, more than one observed base',
   11:'five same-name legacy final instances; final death cannot use name alone',
   57:'candidate Titan name 1801 appears with two bases; native final link empty',
   58:'candidate Garuda name 1644 appears with two bases; native final link empty',
   15:'native final link empty; 1043 multi-stage duty, terminal actor/phase not proven',
   16:'native final link empty; name repeats across 1044 stages; 830 separate duty'}
rows=[]
for order,m in enumerate(road,1):
    c=m['cfc']
    d=read(args.drafts/f'cfc-{c}.json')
    duty=d['duty']; t=duty['territoryType']
    pairs=[]
    for g in d['monsterGroups']:
        name=g['placement']['bnpcNameId']; base=g['model']['bnpcBase']
        actions=sorted({a['actionId'] for a in mob.get(str(name),{}).get('actions',[]) if not a.get('bases') or base in a['bases']})
        pairs.append(dict(name=name,base=base,count=len(g['placement']['points']),actions=actions))
    finals=[{k:b[k] for k in ('bnpcNameId','tcName','placementBaseCandidates','observedBases')} for b in d['bosses'] if b['role']=='final']
    row=dict(order=order,cfc=c,name=duty['tcName'],quests=m['quests'],territory=t,bg=duty['bg'],instance=duty['instanceContentRow'],
             players=duty['totalPlayers'],requiredLevel=duty['levelRequired'],sync=duty['levelSync'],allowUndersized=duty['allowUndersized'],
             dutySupportRow=duty['dawnContentRow'],originalFile=c in known,counts=d['counts'],entranceCandidate=d['entrance']['marker'],
             observedExitCount=len(d['exit']['observedExitObjects'] or []),layoutSource=d['layout']['source'],
             collisionBytes=(root/f"state/conversion-cache/territories/{duty['bg']}/collision/collision.rcol").stat().st_size if
                 (root/f"state/conversion-cache/territories/{duty['bg']}/collision/collision.rcol").is_file() else None,
             final=finals,pack10=pairs,admission='existing' if c in known else 'offline-rule-admitted' if c==1 else 'candidate-only',
             reason=entry_notes.get(c,'existing catalog' if c in known else 'no territory-specific runtime encounter; observations/layout cannot establish final and active duty actors'))
    rows.append(row)
assert len(rows)==23 and len(known)==5 and sum(not r['originalFile'] for r in rows)==18
args.output.write_text(json.dumps({'rows':rows,'pack10_note':'action IDs only, filtered by BNpcName and applicable bases. Timing and damage are inferred.',
    'return_rule':'DutyHost returns saved launch Territory/X/Y/Z/Rot. This is distinct from a measured exit interaction.'},indent=2,ensure_ascii=False)+'\n',encoding='utf8')
