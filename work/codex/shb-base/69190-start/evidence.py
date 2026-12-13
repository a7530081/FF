"""Read TC tables and decode local instructions without running quest scripts."""
from pathlib import Path
import runpy,hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
m=runpy.run_path(str(work/'ew-base/70000-follow/verify.py'))
src=m['src']
refs=m['read'](m['HAND']/'objective-args/sources.json')
import sys
sys.path.insert(0,str(work/'systems/solo-round2'))
from native import rows
q=src.native('Quest',{69190})[69190]
t=src.params(q,'QuestParams',50,'ScriptArg')
assert (q['PreviousQuest[0]'],q['ClassJobLevel[0]'],q['IssuerStart'],q['IssuerLocation'])==(69189,80,1030557,7952534)
markers=[7952533,7952540,7952539,7952536,7952538,7952552,7955953,9942731,7955930]
assert [q[f'TodoParams[{j}].ToDoLocation[0]']for j in range(9)]==markers
assert [q[f'TodoParams[{j}].ToDoCompleteSeq']for j in range(9)]==list(range(1,10))
slots=[5,10,14,17,19,20,21,28,30]
npcs=[1030556,1030561,1030560,1030558,1030559,1030562]
assert [q[f'QuestListenerParams[{s}].Listener'] for s in slots]==npcs+[5010000,5020000,5010000]
assert [q[f'QuestListenerParams[{s}].ActorSpawnSeq']for s in slots]==list(range(1,10))
levels=rows("Level",["Type","Object","Territory","X","Y","Z"])
assert [i for i,v in levels.items() if v['Object']==1030562]==[7952549]
assert [(levels[i]['Type'],levels[i]['Object'],levels[i]['Territory']) for i in markers[5:]]==[(51,0,z) for z in (818,838,881,847)]
wanted=dict(zip(markers[:5]+[7952549,7952534,7952767],npcs+[1030557,2010235]))
observed={}
import runpy,struct,math,hashlib
g=runpy.run_path(str(work/'shb-base/69190-contact/verify.py'))
local=g['local'];u=local.u32
path="bg/"+g["rows"]("TerritoryType",["Bg"],{818})[818]["Bg"]
lvb,_=local.archives.read(path+".lvb")
header=20+u(lvb,32)
base=header+u(lvb,header)
sets={u(lvb,base+28*i+4):u(lvb,base+28*i+16) for i in range(u(lvb,header+4))}
key=path.rsplit("/",1)[0]+"/planevent.lgb"
data,_=local.archives.read(key)
group,=local.parse(data,objects=True)["groups"]
for layer in group["layers"]:
 for obj in layer.get("objects",[]):
    i=obj["id"]
    if i not in [7952533,7952534,7952540,7952539,7952536,7952538,7952549,7952552,7952767]: continue
    at=obj["at"]
    start=layer["at"];loc=start+u(data,start+20)
    mode,off,count=struct.unpack_from("<3I",data,loc)
    inc=[u(data,loc+off+j*4)for j in range(count)]
    assert i not in observed and i in wanted and u(data,at+48)==wanted[i]
    v=levels[i]
    assert v['Object']==wanted[i] and v['Type']==obj['type'] and v['Territory']==818
    assert mode==1 and inc==[154392] and sets[154392]==818
    assert layer['id']==(243976 if i in (7952549,7952767) else 243974)
    assert math.dist(struct.unpack_from('<3f',data,at+12),[v[c]for c in 'XYZ'])<.001
    observed[i]=dict(layer=layer['id'],offset=at,object=wanted[i])
assert set(observed)==set(wanted)
ref=refs['69190']
blob=(m['c'].branch.ARCHIVE/ref['raw']).read_bytes()
assert hashlib.sha256(blob).hexdigest()==ref['sha256']
ops=m['registered'](blob)
def at(scene,*pcs):
    return [ops[f'OnScene{scene:05}'][pc][3] for pc in pcs]
assert at(0,3)==['QuestOffer'] and at(1,73)==['QuestAccepted']
for i,scene in enumerate((7,12,16,19,21,22)):
    names=[x[3] for x in ops[f'OnScene{scene:05}']if str(x[3]).startswith('TEXT_')]
    assert names[0].endswith(('ALPHINAUD_000_040','URIANGER_000_050','YSHTOLA_000_060','THANCRED_000_070','RYNE_000_080','OFFICIAL03654_000_100')[i])
for j,(pc,width) in enumerate(((316,2),(568,3)),1):
    assert at(21,pc)==['Menu']
    assert all(at(21,pc+1+i)[0].endswith(f'_A{j}_000_{i:03}')for i in range(1,width+1))
for name in ('IsAcceptEvent','IsAnnounce'):
    seq=[x[3]for x in ops[name] if str(x[3]).startswith('SEQ_')]
    assert 'SEQ_5' not in seq and 'SEQ_6' not in seq
a=ops['IsAcceptEvent']
for j,pc in enumerate((5,59,107,149,185)):
    assert a[pc][3]==f'SEQ_{j}' and t[a[pc+3][3]]==[1030557,*npcs][j]
    assert a[pc+7][3]=='GetQuestUI8AL' and a[pc+14][3]=='GetQuestBitFlag8' and a[pc+16][2]==1
assert at(23,4)==at(31,7)==['PlayCutScene']
assert [t[at(i,j)[0]] for i,j in [(23,5),(31,8)]]==[2064,2065]
for i,expected in [(24,[747,67]),(32,[750,20066])]:
    assert at(i,9,15)==['ScreenImage','LogMessageContentOpen']
    assert [t[x]for x in at(i,10,16)]==expected
roles=runpy.run_path(str(work/'expansion-handoff/duty-objective-roles/collect_roles.py'))['collect']()
first,second=[next(r for r in roles['rows'] if r['cfc']==i) for i in (652,687)]
assert first['candidate']==[8210,10177] and first['todo']==5
assert [x['text'] for x in first['objectives']]==[21400,21401,21402,21403,21404,21419]
assert second['binding']==[69190,9,20066,847] and not second['objectives'] and not second['candidate']
print(key,hashlib.sha256(data).hexdigest(),observed[7952549],observed[7952767])
