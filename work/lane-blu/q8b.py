import json,glob,collections
from pathlib import Path
place=collections.defaultdict(list)  # bnpcNameId -> [{kind,file,territoryType,placeNameId}]
for f in glob.glob('data/original-client/spawns/*.json')+glob.glob('data/original-client/spawns/encounters/*.json'):
    if Path(f).name.startswith('_'): continue
    d=json.load(open(f,encoding='utf-8'))
    t=d.get('territory',{})
    for sec in ('ambient','candidateClusters'):
        for g in d.get(sec,[]) or []:
            try: i=g['bnpcName']['id']['value']
            except Exception: continue
            place[int(i)].append({'kind':'spawns','file':Path(f).as_posix(),'territoryType':t.get('territoryType'),'placeNameId':t.get('placeNameId'),'section':sec})
dutyfiles={}
for f in glob.glob('work/lane-duty-data*/duties/cfc-*.json')+glob.glob('data/original-client/duties/cfc-*.json'):
    d=json.load(open(f,encoding='utf-8'))
    cfc=int(Path(f).stem.split('-')[1])
    bosses=[b.get('bnpcNameId') for b in d.get('bosses',[]) if isinstance(b,dict)] if isinstance(d,dict) else []
    dutyfiles.setdefault(cfc,[]).append({'file':Path(f).as_posix(),'bossBnpcNameIds':bosses})
json.dump({'place':{str(k):v for k,v in place.items()},'duties':{str(k):v for k,v in dutyfiles.items()}},open('work/lane-blu/placement-index.json','w',encoding='utf-8'))
print(len(place),len(dutyfiles),sorted(dutyfiles))
