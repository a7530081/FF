from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="669f5376"
if not __debug__:raise RuntimeError()
sys.path.insert(0,str(WORK/"hw-base/67153-service"))
import walking
from walking import driver,batch
H=HERE.parent
def read(s):return json.loads((H/s).read_text(encoding='utf8'))
x=read('quest-reward-quality-audit/verified.json')
y=read('two-entry-gates/quest-status.json')
rows={r['id']:r for era in ['hw','sb','shb','ew','dt']for r in read('snow-e27/'+era+'-quest-status.json')}
for d in y['delta']:rows[d['id']].update(d)
meals=[z for z in x['open'] if rows[z['id']]['status']=='paid' and z['issues'][0]['reason']=='fixed-quality-unproven']

assert len(rows)==737 and len(meals)==15 and sum(len(z["items"])for z in meals)==16
assert not set(z["id"] for z in meals)&set(z["quest"]for z in read("pending-23/verified.json")["remaining"])
short=batch.module(H/"short-main")
sys.path.insert(0,str(WORK/"systems/solo-round2"))
import native
items=native.rows("Item",["CanBeHq"])
plans=[]
tests=[]
links=[]
def emit(data):
    return '['+','.join('new Row('+','.join(json.dumps(x) for x in val.values())+')' for val in data)+']'
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([z['id']for z in meals]):
    z,=[e for e in meals if e['id']==n]
    assert not k["enabled"] and not rows[n]["live"] and t["ItemRewardType"]==1
    assert not any("hq" in f.lower() and not f.startswith("OptionalItem") for f in t)
    values={}
    for field,key in [('items','Fixed'),('optionalItems','Options')]:
        data=[]
        for i,(e,j) in enumerate(zip(z[field],k["rewards"][field],strict=True)):
            prefix='OptionalItem' if key=='Options' else ''
            assert t[f'{prefix}Reward[{i}]']==e['item']==j['itemId']
            count_field=prefix+'CountReward' if prefix else 'ItemCountReward'
            assert t[f'{count_field}[{i}]']==e['count']==j['count']>0
            if prefix:
                assert t[f'OptionalItemIsHQReward[{i}]']==j['hq']==e['hq']
            else:
                assert items[e['item']]['CanBeHq'] and e['hq'] is None and 'hq' not in j
            data.append(dict(Item=e['item'],Count=e['count'],Quality=e['hq']))
        values[key]=data
    assert len(set(j['Item']for data in values.values()for j in data))==sum(map(len,values.values()))
    plans.append(f"{n}=>({emit(values['Fixed'])},{emit(values['Options'])}),")
    tests.append(dict(Quest=n,**values))
    links.append(dict(id=n,name=rows[n]['name'],reference=rows[n]['reference'],digest=digest,quality='OPEN'))
assert len(set(e['Quest']for e in tests))==15
patch=walking.write_patch(HERE/"quality.patch","FixedQualityReview",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__PLANS__","\n        ".join(plans)))
def setup(tree):
    (tree/"cases.json").write_bytes(json.dumps(tests).encode())
result=driver.replay(HERE,BASE,[patch],setup)
assert result['quests']==15 and result['matched']==38 and result['denied']>500,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,patches=[patch.relative_to(WORK).as_posix()],result=result,cases=tests,links=links)
(HERE/"verified.json").write_bytes((json.dumps(record,indent=2,ensure_ascii=False)+"\n").encode())
print(result)
