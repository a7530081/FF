from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
BASE="46b5ea64"
if not __debug__:raise RuntimeError()
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,driver,read
old=WORK/"shb-base/dusk-receipts"
v=read(old/"verified.json")
em=read(HAND/"emote-eligibility/verified.json")
assert any(x['id']==69602 and x['emote']==231 and x['key']==69602 for x in em['sources'])
scope.BASE=scope.full.BASE=v["base"]
stack=v['patches']+em['patches']
comparison={}
def setup(tree):
    dst=tree/"src/Reimagined.Runs"
    (dst/"BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
    (dst/"Fixture.cs").write_bytes((old/"Fixture.cs.in").read_bytes())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    dest=tree/driver.BOOK/'complete.json'
    oldbook=read(dest)
    shared=sys.modules['project']
    assert Path(shared.__file__).resolve().is_relative_to(tree.resolve())
    full=shared.module("current_dusk",HAND/"full-named-catalog/verify.py")
    assert full.common is shared
    full.BASE=BASE
    dst2=tree/'current'
    dst2.mkdir()
    book,_,_,report=full.compose(dst2)
    now=read(book/'catalog.json')
    assert now['registered'] is False and len(now['quests'])==5239
    assert {k:v for k,v in now.items() if k!='quests'}=={k:v for k,v in oldbook.items() if k!='quests'}
    records=lambda doc:{q['questId']:q for q in doc['quests']}
    prior,current=map(records,[oldbook,now])
    assert len(current)==5239 and current.keys()==prior.keys()
    changed=sorted(q for q in prior if prior[q]!=current[q])
    print('changes',changed[:30],len(changed),report['sha256'],flush=True)
    assert changed==[66086,66284]
    assert report['sha256']=='e8d30c2c66795219e18d915ee0ec64d85e36866e262a9130398fa245c61f6430'
    comparison.update(changed=changed,sha256=report['sha256'])
    dest.write_bytes((book/'catalog.json').read_bytes())
    for file,key in [('cases','cases'),('returns','plans')]:
        (tree/(file+'.json')).write_text(json.dumps(v[key]),encoding="utf8")
result=driver.replay(HERE,BASE,[WORK/p for p in stack],setup,b.module(HAND/"contact-settlement").extra())
print(result)
assert result['positives']==2 and result['negatives']==18
assert all(result[k]==n for k,n in v['result'].items() if k!='checks')
assert result['checks']==v['result']['checks']+40
record=dict(base=BASE,catalogBase=BASE,comparedTo=v["base"],comparison=comparison,live=False,registered=False,synthetic=True,patches=stack,result=result)
(HERE/'verified.json').write_bytes((json.dumps(record,indent=2)+'\n').encode())
