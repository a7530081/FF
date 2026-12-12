"""Build the reviewed CFC6 data correction from its first data layer and the immutable encounter input."""
import difflib,json,math,subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
area=here.parents[1]
repo=area.parents[3]
encpath='data/original-client/spawns/encounters/1040.json'
dutypath='data/original-client/duties/cfc-6.json'
def raw(path):
    return subprocess.check_output(['git','-C',str(repo),'show','c7c326c:'+path]).decode().replace('\r\n','\n')
src=raw(encpath)
enc=json.loads(src)
g,=[g for g in enc['ambient'] if g['bnpcName']['id']['value']==422]
p,=g['points']
assert g['bnpcBase']['value']==255 and p['instanceId']==3632938
obs=json.loads((area/'local/observations.json').read_bytes())
points=[(r['x'],r['y'],r['z']) for r in obs if r['zone_id']==1040 and r['objecttype']=='BattleNpc' and r['nid']==422]
assert {int(r['base_id']) for r in obs if r['zone_id']==1040 and r['objecttype']=='BattleNpc' and r['nid']==422}=={14504}
distances=sorted(math.dist(v,p['position']) for v in points)
assert len(points)==16 and sum(v<1 for v in distances)==4
model=json.loads(raw('data/original-client/bnpc-models.json'))['bases']
assert model['255']==model['14504'] and model['14504']['modelChara']==18
legacy=dict(g['bnpcBase'])
g['bnpcBase']=dict(value=14504,source='territory1040/name422: 16 observed rows; TC BNpcBase and same model/equipment; placement retained',tier='INFERRED',rowInTcSheet=True)
g['legacyBNpcBase']=legacy
cluster,=[r for r in enc['candidateClusters'] if r['bnpcName']['id']['value']==422 and r['bnpcBase']['value']==14504]
g['x_arr']['observedInAku'].update(rows=cluster['rows'],clusters=cluster['clusters'])
import sys
sys.path.insert(0,str(repo/'tools/job_audit'))
from local_excel import read_sheet
sheet=read_sheet(repo.parent/'FINAL FANTASY XIV TC/素材提取/named_tables/exd','BNpcBase',row_ids={255,14504},source_columns=set(range(6)))
assert sheet.rows[255]==sheet.rows[14504]
# Keep the authored group key and its pack references as the original placement lineage.
dsrc=(area/'local/rebuilt/cfc-6.json').read_text('utf8')
d=json.loads(dsrc)
group,=[t for t in d['monsterGroups'] if t['placement']['bnpcNameId']==422]
group['model'].update(bnpcBase=14504,baseTier='INFERRED',modelChara=18)
group['placement']['status']='legacy anchor 3632938, modern base inferred from same-territory observations and same model; no live arrival or victory evidence'
b,=d['bosses']
assert b['bnpcNameId']==422 and b['placementBaseCandidates']==[255] and b['observedBases']=={'14504':16}
b['placementBaseCandidates']=[14504]
b['mechanics']='Final identity inferred from native instance/name link, unique observed base, matching public encounter and floor-valid legacy anchor. Boss timeline and original client victory unmeasured.'
def patch(path,before,obj):
    after=json.dumps(obj,ensure_ascii=False,indent=1)
    lines=lambda s:s.splitlines(keepends=False)
    return 'diff --git a/{0} b/{0}\n'.format(path)+'\n'.join(difflib.unified_diff(lines(before),lines(after),'a/'+path,'b/'+path,lineterm=''))+'\n'
patchtext=patch(encpath,src,enc)+patch(dutypath,dsrc,d)
(here/'modern-binding.patch').write_text(patchtext,encoding='utf8')
(here/'evidence.json').write_text(json.dumps(dict(territory=1040,instance=p['instanceId'],legacyBase=255,modernBase=14504,name=422,anchor=p['position'],observations=len(points),distinctPositions=len(set(points)),distancesMetres=distances,model=model['14504']),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
