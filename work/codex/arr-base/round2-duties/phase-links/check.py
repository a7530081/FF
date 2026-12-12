"""Resolve director-managed IDs against all four packaged root LGBs, including background and SharedGroup paths."""
from pathlib import Path
import csv
import hashlib
import json
import sys
import zipfile
import zlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
sys.path.insert(0,str(ROOT/'tools/scene_bridge'))
from lgb_probe import parse,cstr
store=ROOT.parent/'FINAL FANTASY XIV TC/素材提取/ffxiv'
index={r['hash']:r['archive_file'] for r in csv.DictReader((store/'020000.csv').open(encoding='utf-8-sig')) if r['status']=='ok'}
results=[]
with zipfile.ZipFile(store/'020000.zip') as archive:
    members={Path(p).name:p for p in archive.namelist()}
    for cfc,zone,bg,name in ((15,1043,'w1d4',2118),(16,1044,'w1d5',2136)):
        candidate=json.loads((HERE.parents[1]/f'15-duty-coverage/candidates/cfc-{cfc}.json').read_bytes())
        director=candidate['directorSheets']
        managed={r['Column0'] for r in director['ContentDirectorManagedSG']}
        target_ids={p['instanceId'] for g in candidate['monsterGroups'] if g['placement']['bnpcNameId']==name for p in g['placement']['points']}
        sources=[];matched=[];actors=[]
        for file in ('bg','planmap','planevent','planlive'):
            vpath=f'bg/ffxiv/wil_w1/dun/{bg}/level/{file}.lgb'
            key=f'{zlib.crc32(vpath.encode())^0xffffffff:08x}'
            raw=archive.read(members[index[key]])
            parsed=parse(raw,True)
            sha=hashlib.sha256(raw).hexdigest()
            flat=[(layer['name'],obj) for group in parsed['groups'] for layer in group['layers'] for obj in layer.get('objects',[])]
            sources.append(dict(path=vpath,sha256=sha,objectCount=len(flat)))
            for layer,obj in flat:
                if obj['type']==9:actors.append(dict(file=file,layer=layer,id=obj['id']))
                if obj['id'] in (managed|target_ids):
                    kind=obj['typeName']
                    matched.append(dict(file=file,layer=layer,id=obj['id'],kind=kind,resource=cstr(raw,obj['at']+obj['next4']) if kind=='SharedGroup' else None))
        results.append(dict(cfc=cfc,zone=zone,contentTodo=[(x['_subrow'],x['Column1']) for x in director['ContentTodo']],managedCount=len(managed),
                  missingManaged=sorted(managed-{r['id'] for r in matched}),nativeMatches=matched,legacyBossIds=sorted(target_ids),nativeBattleNpc=actors,sources=sources))
(HERE/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for r in results:
    print(r['cfc'],r['managedCount'],len(r['nativeMatches']),len(r['nativeBattleNpc']),[(t['kind'],t['resource']) for t in r['nativeMatches'][:4]])
