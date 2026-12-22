"""Check only unresolved routes against the installed front and historical proposals."""
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from locate import ROOT as root, read, check


def safe(p):
    path = root / p
    check(path.resolve() == path and path.is_relative_to(root) and '..' not in path.parts, "bad evidence path")
    return path


def file(p):
    return read(safe(p).relative_to(root))


base='work/codex/integration/msq-triage/'
g=json.loads(file(base+'offline.json'))['firstBlockerQuestAndSeq']
ids={i:(k,s) for k,v in g.items() for i,s in v}
files=list(safe('work/codex/expansion-handoff').glob('*/*quest-status.json'))
from types import SimpleNamespace
from unittest.mock import patch
from collections import defaultdict
sys.path.insert(0,str(root/'work/original-client-run'))
import msq_runtime as r
plans=SimpleNamespace(scenes_new=True,quests={})
with patch.dict('os.environ',dict.fromkeys(r.GATES,'1')):
 installed=r.apply(plans)
refs=defaultdict(set)
for f in files:
 for a in json.loads(file(f)):
  if isinstance(a,dict) and a.get('id') in ids and a.get('status')=='paid' and a.get('reference'):
   refs[a['id']].add(a['reference'])
matches=defaultdict(list)
for q,(reason,seq) in sorted(ids.items()):
 row=plans.quests[q]
 stages=plans.msq_runtime.routes[q]['steps']
 blocked=[(s['seq'],s['block']) for s in stages if s['op']=='blocked']
 check(blocked and blocked[0]==(seq,reason.split('/',1)[1]),str(q))
 check([(s['seq'],s['block']) for s in row['steps']]==[(s['seq'],s['block']) for s in stages],str(q))
 for ref in sorted(refs.get(q,())):
  folder=safe('work/codex/'+ref)
  if not (folder/'verified.json').is_file():continue
  old=json.loads(file(folder/'verified.json'))
  if not isinstance(old,dict) or old.get('registered') is not False or old.get('synthetic') is not True:continue
  for plan in old.get('plans',[]):
   if not isinstance(plan,dict) or plan.get('Id',plan.get('Quest'))!=q:continue
   for step in plan.get('Steps',[plan]):
    if isinstance(step,dict) and step.get('Stage')==seq:
     matches[q].append([ref,seq,step.get('Kind')])

from hashlib import sha256
raw=file(base+'solo-source.json')
check(sha256(raw).hexdigest()=="787fed702da934b007e4becc9532a915b3eb3f50a9a69de0050dbe2714347a04","source receipt mismatch")
ev=json.loads(raw)
check(ev['stage']==ev['release']=='source' and ev['synthetic'] is True and
      not ev['verifiedCombat'] and not ev['liveClient'] and ev['flag']=='OF_CHAPTER_SOLO' and
      ev['catalogHash']==json.loads(file(base+'offline.json'))['catalog'],'unexpected solo evidence')
paid={r['id'] for r in ev['results'] if r['paid'] and r['replayDenied'] and r['denied']>=12}
from paired import paired_ids
paired=paired_ids()
check(paid=={67142,69174,67180,68085}|paired and len(ev['results'])==len(paid)
      and all(r['denied']>=15 for r in ev['results'] if r['id'] in paired),'incomplete solo check')
escort_raw=file(base+'escort-source.json')
check(sha256(escort_raw).hexdigest()=="cd0ef93f3b70a9bb2e1d33c9a8f2c19362c085a38cf3c34d8dad0d703f51e03d","escort receipt mismatch")
escort=json.loads(escort_raw)
check(escort['stage']==escort['release']=='source' and escort['synthetic'] is True and
      not escort['verifiedFollowing'] and not escort['liveClient'] and
      escort['flag']=='OF_CHAPTER_ESCORT' and escort['catalogHash']==ev['catalogHash'],
      'unexpected escort evidence')
from escort_check import verify_escort
verify_escort(escort,plans.msq_runtime.routes)
paid.update(r['id'] for r in escort['results'])
from trade_check import verify_trades
trade_raw=file(base+'trade-source.json')
check(sha256(trade_raw).hexdigest()=="536601b248b67123cad882a3d8269c9907fcd73825fe25d9613034ef9169cd47","trade receipt mismatch")
trade=json.loads(trade_raw)
check(trade['stage']==trade['release']=='source' and trade['synthetic'] is True and
      trade['liveClient'] is False and trade['flag']=='OF_CHAPTER_TRADE' and
      trade['catalogHash']==ev['catalogHash'],'unexpected trade evidence')
verify_trades(trade)
check(paid.isdisjoint(r['id'] for r in trade['results']),'duplicate claim')
paid.update(r['id'] for r in trade['results'])
from dialogue_check import verify_dialogue
from locate import catalog
from marginal import marginal
check(catalog()[0]==ev['catalogHash'],'catalog changed, refresh receipts')
dialogue_raw=file(base+'dialogue-source.json')
check(sha256(dialogue_raw).hexdigest()=="9cfd00717ecd637687c9aab4f0ea473a583df23e02e6a9e2d47a7266dc73fc09","dialogue receipt mismatch")
dialogue=json.loads(dialogue_raw)
check(dialogue['stage']==dialogue['release']=='source' and dialogue['synthetic'] is True and
      dialogue['liveClient'] is False and dialogue['verifiedScenes'] is False and
      dialogue['flag']=='OF_CHAPTER_DIALOGUE' and dialogue['catalogHash']==ev['catalogHash'],
      'unexpected dialogue evidence')
verified,entry_points=verify_dialogue(dialogue,plans.msq_runtime.routes)
check(paid.isdisjoint(verified),'duplicate dialogue receipt')
paid.update(verified)
from hunt_check import verify_receipt
hunt_raw=file(base+'hunt-source.json')
check(sha256(hunt_raw).hexdigest()=="6de91b8b4fabd06ef5d1bdf69700d38cb2c52d7b93df291cd938460e82051245","hunt receipt mismatch")
hunt=json.loads(hunt_raw)
check(hunt['stage']==hunt['release']=='source' and hunt['synthetic'] is True and
      hunt['liveClient'] is False and hunt['verifiedCombat'] is False and
      hunt['flag']=='OF_CHAPTER_HUNT_REVIEW' and hunt['catalogHash']==ev['catalogHash'],
      'unexpected hunt evidence')
verify_receipt(hunt)
check(hunt['collections']==[
 dict(id=68847,seq=2,paid=True,synthetic=True,replayDenied=True),
 dict(id=69957,seq=255,paid=True,synthetic=True,replayDenied=True)] and hunt['mixed']==[70475,70486],
 'collection result mismatch')
check(68847 not in paid and 69957 not in paid,"duplicate collection")
check(hunt['dropRoute']==dict(id=67150,paid=True,synthetic=True,replayDenied=True)
      and 67150 not in paid,'drop route incomplete')
check(hunt['paired']==[dict(id=i,paid=True,synthetic=True,replayDenied=True) for i in (68844,70461)]
      and paid.isdisjoint([68844,70461]),'mixed site claims')
paid.update([68847,67150,69957,68844,70461])
check(paid.isdisjoint(r["id"] for r in hunt["results"]),"duplicate hunt")
paid.update(r["id"] for r in hunt["results"])
added=paid.intersection(ids)
# Group by every unresolved stage, including blockers after the first stop.
groups=defaultdict(list)
for quest in sorted(set(ids)-added):
 reasons=tuple(sorted({s["block"] for s in plans.msq_runtime.routes[quest]["steps"] if s["block"]}))
 check(reasons,"missing blocker")
 groups[reasons].append(quest)
ranked=[]
for reasons,quests in groups.items():
 # Potential coverage only. Resolving a category still needs per-quest evidence.
 covered=sorted(q for keys,values in groups.items() if set(keys)<=set(reasons) for q in values)
 ranked.append(dict(reasons=reasons,exact=quests,covered=covered))
ranked.sort(key=lambda r:(-len(r["covered"])/len(r["reasons"]),-len(r["covered"]),r["reasons"]))
check(sum(len(r["exact"]) for r in ranked)==len(ids)-len(added),"incomplete queue")
# Preserve owner-selected batch numbers even when the remaining marginal costs change.
plan=json.loads(file(base+'batch-plan.json'))
scope=[q for batch in plan for q in batch['potential']]
pending=set(ids)-added
check(entry_points.keys()<=pending,"entry-only evidence credited")
for q,seq in entry_points.items():
 groups_at_entry=[s for s in plans.msq_runtime.routes[q]["steps"] if s["seq"]==seq]
 check(len(groups_at_entry)==1 and groups_at_entry[0]["block"]=="instance-entry","stale duty entry")
check(len(plan)==39 and len(scope)==len(set(scope))==320 and pending<=set(scope),'plan drift')
batches=[]
for number,batch in enumerate(plan,1):
 left=[q for q in batch['potential'] if q in pending]
 batches.append(dict(batch=number,addReasons=batch['addReasons'],potential=left,count=len(left),
                     sourceChecks=sorted(set(batch['potential'])-pending)))
check(sum(b['count'] for b in batches)==len(pending),'plan count mismatch')
candidates={k:v for k,v in matches.items() if k not in paid and any(x[2] in ('talk','interact-eobj') for x in v)}
duties=json.loads(file('work/codex/integration/expansion-duty/readiness.json'))['rows']
zones=defaultdict(list)
for d in duties:
 zones[d['zone']].append(d['cfc'])
check(len(installed)==723 and len(ids)==363,'refresh audit before changing scope')
print(json.dumps(dict(installed=len(installed),blocked=len(ids),historical=len(refs),
 stageMatches=len(matches),reviewOnly=len(candidates),newClaims=len(added),
 collectionReportOnly={},mixedStageOnly=[[70475,5],[70486,2]],entryOnly=entry_points,sourceSyntheticOnly=sorted(added),remainingAfterSource=len(ids)-len(added),
 sharedZones={k:v for k,v in zones.items() if len(v)>1},
 proposals=candidates,workQueue=ranked,marginalBatches=batches,updatedOrder=marginal(groups)),sort_keys=True,indent=2))
