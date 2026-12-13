from pathlib import Path
import json, sys,struct,hashlib
root=Path.cwd()
sys.path.insert(0,str(root/'work/codex/hw-base/multi-talk-placements'))
from collect import rows,archives,cstr,u32,parse
patch=root/'work/e27/lanes/open-aetheryte/FINAL/open-aetheryte-FINAL.patch'
doc=json.loads('\n'.join(s[1:] for s in patch.read_text(encoding='utf8').split('diff --git ')[1].splitlines()[6:] if s.startswith('+')))
items=doc['rows']
gaps=[v for v in items if not v['placement']]
levels=rows('Level',['Type','Object','Territory','X','Y','Z'])
found={v['aetheryteId']:[i for i,l in levels.items() if (l['Type'],l['Object'],l['Territory'])==(12,v['aetheryteId'],v['territory'])] for v in gaps}
sheet=rows('Aetheryte',['Territory','Invisible','RequiredQuest']+[f'Level[{j}]' for j in range(4)],set(found))
links={t[f'Level[{j}]']:k for k,t in sheet.items() for j in range(4) if t[f'Level[{j}]']}
arrivals=[]
matches=[]
for zone,t in rows('TerritoryType',['Bg'],{v['territory'] for v in gaps}).items():
    lvb,_=archives.read('bg/'+t['Bg']+'.lvb')
    header=20+u32(lvb,32)
    first=header+u32(lvb,header)
    sets={u32(lvb,first+28*i+4):u32(lvb,first+28*i+16) for i in range(u32(lvb,header+4))}
    table=20+u32(lvb,40)
    files=[cstr(lvb,table+u32(lvb,table+4*i)) for i in range(u32(lvb,44))]
    for path in files:
        if not path.endswith(('/planmap.lgb','/planner.lgb','/planevent.lgb','/planlive.lgb')):continue
        data,_=archives.read(path)
        for group in parse(data,True)['groups']:
            for layer in group['layers']:
                for obj in layer.get('objects',[]):
                    if obj['id'] in links and sheet[links[obj['id']]]['Territory']==zone:
                        arrivals.append((obj['id'],obj['type'],path,obj['at']))
                    if obj['type']!=12:continue
                    at=obj['at']
                    k=u32(data,at+48)
                    if k not in sheet or sheet[k]['Territory']!=zone:continue
                    ref=layer['at']+u32(data,layer['at']+20)
                    mode,offset,count=struct.unpack_from('<3I',data,ref)
                    areas=[sets.get(u32(data,ref+offset+i*4)) for i in range(count)]
                    matches.append([k,zone,obj['id'],layer['id'],mode,areas,path,at,list(struct.unpack_from('<3f',data,at+12))])
assert len(items)==68 and len(gaps)==len(sheet)==23
assert len(links)==len(arrivals)==32 and set(links)=={x[0] for x in arrivals}
assert len(matches)==11 and {m[0] for m in matches}=={16,55,*range(62,70),89}
assert all(m[4:6]==[1,[m[1]]] and m[6].endswith('/planmap.lgb') for m in matches)
assert {k:v for k,v in found.items() if v}=={62:[5673555]}
out=[]
for v in gaps:
    k=v['aetheryteId']
    t=sheet[k]
    mm=[m for m in matches if m[0]==k]
    assert (v['territory'],v['invisible'])==(t['Territory'],t['Invisible'])
    assert bool(mm)!=bool(t['Invisible'])
    assert not found[k] or found[k]==[mm[0][2]]
    pts=[]
    for i,kind,path,at in arrivals:
        if links[i]!=k:continue
        assert kind==40 and (not mm or i!=mm[0][2])
        pts.append(dict(level=i,type=kind,path=path,offset=at))
    assert len(pts) in (1,4)
    placement=None
    if mm:
        _,zone,instance,layer,mode,areas,path,at,xyz=mm[0]
        placement=dict(instance=instance,type=12,layer=layer,mode=mode,areas=areas,path=path,offset=at,xyz=xyz)
    out.append(dict(id=k,territory=t['Territory'],invisible=t['Invisible'],placement=placement,
                    levelReferences=pts,interaction='OPEN'))
target='data/original-client/e27-open-aetheryte/placement-evidence.json'
payload=json.dumps(dict(enabled=False,sourceLF=hashlib.sha256(patch.read_text(encoding='utf8').encode()).hexdigest(),
                        rows=out),ensure_ascii=False,indent=2).splitlines()
body='\n'.join([f'diff --git a/{target} b/{target}','new file mode 100644','--- /dev/null',f'+++ b/{target}',
                f'@@ -0,0 +1,{len(payload)} @@',*['+'+s for s in payload]])+'\n'
import subprocess
subprocess.run(['git','apply','--check','--whitespace=error-all','-'],input=body.encode(),check=True)
here=Path(__file__).resolve().parent
digest=hashlib.sha256(body.encode()).hexdigest()
for name,value in [('placement.patch',body),('SHA256SUMS',digest+'  placement.patch\n')]:
    if sys.argv[1:]==['--emit']:(here/name).write_bytes(value.encode())
    assert (here/name).read_text(encoding='utf8')==value
print('23 gaps, 11 type 12, 32 type 40, no activation',digest)
