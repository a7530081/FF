from pathlib import Path
import sys,json
here=Path(__file__).resolve().parent
root=here.parents[3]
sys.path.insert(0,str(root/'work/codex/systems/solo-round2'))
import native

fields=['BNpcBaseBoss','ContentDirectorManagedSG','LGBEventRange','Cutscene','ContentTodo','ContentDirectorBattleTalk','InstanceContentType','ContentRoute','ContentFinderCondition','InstanceContentTextDataObjectiveStart','InstanceContentTextDataObjectiveEnd']
ins=native.rows('InstanceContent',fields)
cfc=native.rows('ContentFinderCondition',['Content','ContentLinkType','ContentType','TerritoryType','ContentMemberType'])
from collections import Counter
import struct
sys.path.insert(0,str(root/'work/codex/hw-base/multi-talk-placements'))
from collect import archives,cstr,u32,parse
sg=native.rows('ContentDirectorManagedSG',['Unknown0','Unknown1'],{164,202})
ids={v["Unknown0"] for v in sg.values()}
out=[]
for z,t in native.rows('TerritoryType',['Bg'],{1202,1270}).items():
    buf,_=archives.read('bg/'+t['Bg']+'.lvb')
    table=20+u32(buf,40)
    files=[cstr(buf,table+u32(buf,table+4*i)) for i in range(u32(buf,44))]
    for path in files:
        if not path.endswith('.lgb'):continue
        data,_=archives.read(path)
        for group in parse(data,True)['groups']:
            for layer in group['layers']:
                for obj in layer.get('objects',[]):
                    if obj['id'] not in ids:continue
                    out.append([z,obj['type'],obj['id'],path,obj['at'],layer['id']])

assert len(out)==len(ids)==len(sg)==16
assert {r[2] for r in out}==ids and all(r[1]==6 for r in out)
assert Counter(r[0] for r in out)=={1202:5,1270:11}
for (group,sub),v in sg.items():
    row,=[r for r in out if r[2]==v['Unknown0']]
    assert row[0]=={164:1202,202:1270}[group]
    row.extend([group,sub,v['Unknown1']])
names=native.rows('ContentType',['Name'],{2,4})
assert names[4]['Name']=='討伐殲滅戰'
catalog=[]
for n,c in sorted(cfc.items()):
    if c['ContentType']!=4:continue
    a=ins[c['Content']]
    assert c['ContentLinkType']==1 and a['ContentFinderCondition']==n
    assert a['ContentTodo']==a['BNpcBaseBoss']==0
    catalog.append([n,c['Content'],c['TerritoryType'],c['ContentMemberType'],a['InstanceContentType'],a['ContentTodo'],a['BNpcBaseBoss']])
assert Counter((r[3],r[4]) for r in catalog)=={(3,4):95,(2,4):5,(3,17):1}
assert [r[0] for r in catalog if r[4]!=4]==[1042]
pairs=[]
service=(here.parent/'duty-service/duty-service.patch').read_text(encoding='utf8')
for quest,stage,one,todo,second,content,zone,slot,group in [
    (69179,5,659,4,666,20064,846,26,0),
    (70495,4,827,77,984,20095,1202,14,164),
    (70840,4,1027,96,1030,20100,1270,22,202)]:
    a=ins[cfc[one]['Content']]
    assert cfc[one]['ContentType']==2 and a['ContentTodo']==todo and a['ContentFinderCondition']==one
    assert [second,content,zone,3,4,0,0] in catalog
    assert ins[content]['ContentDirectorManagedSG']==group
    assert f'[({quest},{stage})]=new({second},{content},{zone},{slot},' in service
    pairs.append(dict(quest=quest,first=one,firstTodo=todo,second=second,stage=stage,listener=slot,
                      managedGroup=group,clear='OPEN',progress=False))
record=dict(live=False,registered=False,columns=['cfc','content','zone','memberType','instanceType','todo','boss'],
            rows=catalog,sgColumns=['zone','type','instance','path','offset','layer','group','sub','unknown1'],
            managed=sorted(out),pairs=pairs)
target=here/'verified.json'
if sys.argv[1:]==['--emit']:target.write_bytes((json.dumps(record,indent=1)+'\n').encode())
assert json.loads(target.read_bytes())==record
print(len(catalog),len(out),[p['second'] for p in pairs])
