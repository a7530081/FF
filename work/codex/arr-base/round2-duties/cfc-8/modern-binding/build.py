"""Build the reviewed CFC8 data correction from its first data layer and the immutable encounter input."""
import difflib,json,math,subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
area=here.parents[1]
repo=area.parents[3]
encpath='data/original-client/spawns/encounters/1041.json'
dutypath='data/original-client/duties/cfc-8.json'
def raw(path):
    return subprocess.check_output(['git','-C',str(repo),'show','c7c326c:'+path]).decode().replace('\r\n','\n')
src=raw(encpath)
enc=json.loads(src)
g,=[g for g in enc['ambient'] if g['bnpcName']['id']['value']==1279 and g['bnpcBase']['value']==428]
p,=g['points']
assert g['bnpcBase']['value']==428 and p['instanceId']==3977791
obs=json.loads((area/'local/observations.json').read_bytes())
points=[(r['x'],r['y'],r['z']) for r in obs if r['zone_id']==1041 and r['objecttype']=='BattleNpc' and r['nid']==1279 and int(r['base_id'])==14533]
assert {int(r['base_id']) for r in obs if r['zone_id']==1041 and r['objecttype']=='BattleNpc' and r['nid']==1279}=={429,989,9020,14533}
distances=sorted(math.dist(v,p['position']) for v in points)
assert len(points)==9 and 1.27<min(distances)<1.29
model=json.loads(raw('data/original-client/bnpc-models.json'))['bases']
assert model['428']==model['14533'] and model['14533']['modelChara']==230
legacy=dict(g['bnpcBase'])
g['bnpcBase']=dict(value=14533,source='territory1041/name1279: 9 observed rows; TC BNpcBase and same model/equipment; placement retained',tier='INFERRED',rowInTcSheet=True)
g['legacyBNpcBase']=legacy
cluster,=[r for r in enc['candidateClusters'] if r['bnpcName']['id']['value']==1279 and r['bnpcBase']['value']==14533]
g['x_arr']['observedInAku'].update(rows=cluster['rows'],clusters=cluster['clusters'])
import sys
sys.path.insert(0,str(repo/'tools/job_audit'))
from local_excel import read_sheet
sheet=read_sheet(repo.parent/'FINAL FANTASY XIV TC/素材提取/named_tables/exd','BNpcBase',row_ids={428,14533},source_columns=set(range(6)))
assert sheet.rows[428]==sheet.rows[14533]
# Keep the authored group key and its pack references as the original placement lineage.
dsrc=(area/'local/rebuilt/cfc-8.json').read_text('utf8')
d=json.loads(dsrc)
group,=[t for t in d['monsterGroups'] if t['placement']['bnpcNameId']==1279 and t['model']['bnpcBase']==428]
group['model'].update(bnpcBase=14533,baseTier='INFERRED',modelChara=230)
group['placement']['status']='legacy anchor 3977791, modern base inferred from same-territory observations and same model; no live arrival or victory evidence'
b,=d['bosses']
assert b['bnpcNameId']==1279 and b['placementBaseCandidates']==[428,429,989] and b['observedBases']['14533']==9
b['placementBaseCandidates']=[14533]
b['placementGroups']=[group['groupKey']]
b['mechanics']='Final identity inferred from native instance/name link, unique observed base at the final arena with matching model, matching public encounter and floor-valid legacy anchor. Boss timeline and original client victory unmeasured.'
def patch(path,before,obj):
    after=json.dumps(obj,ensure_ascii=False,indent=1)
    lines=lambda s:s.splitlines(keepends=False)
    return 'diff --git a/{0} b/{0}\n'.format(path)+'\n'.join(difflib.unified_diff(lines(before),lines(after),'a/'+path,'b/'+path,lineterm=''))+'\n'
separation={}
for other in enc['ambient']:
    if other['bnpcName']['id']['value']!=1279:continue
    pos,=other['points']
    separation[pos['instanceId']]={b:min(math.dist([r[k] for k in ('x','y','z')],pos['position']) for r in obs if r['zone_id']==1041 and r['nid']==1279 and int(r['base_id'])==b) for b in (429,989,9020,14533)}
assert separation[3977798][14533]>206 and separation[3992822][14533]>287
assert separation[3977798][429]<0.21 and separation[3992822][989]<0.01
patchtext=patch(encpath,src,enc)+patch(dutypath,dsrc,d)
(here/'cfc8-modern-binding.patch').write_text(patchtext,encoding='utf8')
(here/'evidence.json').write_text(json.dumps(dict(territory=1041,instance=p['instanceId'],legacyBase=428,modernBase=14533,nearestByLegacyInstanceAndObservedBase=separation,name=1279,anchor=p['position'],observations=len(points),distinctPositions=len(set(points)),distancesMetres=distances,model=model['14533']),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
