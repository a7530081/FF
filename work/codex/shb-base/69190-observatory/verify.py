"""Offline replay, fresh TC evidence; no runtime registration."""
from pathlib import Path
import json,sys,shutil,hashlib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/'expansion-handoff'
sys.path.insert(0,str(HAND/'duty-batch'))
import verify as b
from verify import scope,read,driver
BASE='0800a3e1'
scope.BASE=scope.full.BASE=BASE
import runpy
src=HERE.parent/'69190-contact'
evidence=json.loads(json.dumps(b.module(src).verify()))
assert evidence==read(src/'verified.json')
m=runpy.run_path(str(WORK/'ew-base/70000-follow/verify.py'))
def decode(n):
    row=read(HAND/'objective-args/sources.json')[str(n)]
    buf=(m['c'].branch.ARCHIVE/row['raw']).read_bytes()
    assert hashlib.sha256(buf).hexdigest()==row['sha256']
    return m['registered'](buf)
ops=decode(69190)
report=ops['OnScene00044']
assert [report[i][3] for i in [215,216,217,218]]==['Menu','TEXT_LUCKMF111_03654_Q5_000_000','TEXT_LUCKMF111_03654_A5_000_001','TEXT_LUCKMF111_03654_A5_000_002']
assert report[262:264]==[('EQ',0,4,1),('JMP',0,282,0)]
assert not any(x[3] in ('BindCharacter','CreateCharacter','PlayCutScene') for x in report)
nextops=decode(69209)
assert nextops['OnScene00000'][3][3]=='QuestOffer' and nextops['OnScene00001'][110][3]=='QuestAccepted'
assert not any(x[3] in ('BindCharacter','CreateCharacter','PlayCutScene') for x in nextops['OnScene00001'])
items=m['native']('Item',['Name','CanBeHq'],{23992,27904})
assert len(items)==2 and not any(i['CanBeHq'] for i in items.values())
sys.path.insert(0,str(WORK/'hw-base/67153-service'))
import walking
patch=walking.write_patch(HERE/'observatory.patch','Observatory',(HERE/'Observatory.cs.in').read_text(encoding='utf8'))
stack=[WORK/p for p in read(HAND/'direct-start/verified.json')['patches']]
stack+=[HAND/'duty-admission/admission.patch',HAND/'duty-paired-evidence/paired-objective.patch',patch]
import subprocess
def reviewed_catalog(tree):
    import shutil
    from hashlib import sha256
    stable=scope.full.stable
    temp=tree/"book"
    temp.mkdir()
    shutil.copyfile(stable.HERE/"stable.patch",tree/"stable.patch")
    stable.HERE=tree
    shared=stable.isolate(temp)
    full=shared.module("full",HAND/"full-named-catalog/verify.py")
    assert full.common is shared
    def compose(ref,name):
        full.BASE=ref
        dst=tree/name
        dst.mkdir()
        book,_,_,report=full.compose(dst)
        return shared.read(book/"catalog.json"),report["sha256"]
    old,original=compose("052d98a7","reviewed")
    assert original in {read(HAND/"multi-talk-audit/verified.json")["fullDigest"],"cb11a72a78e3f95847b7f8e4a7a8a060652ea86fe7dd6581dd216cd0be22dffc"}
    rows,current=compose(BASE,"whole")
    def playable(ref):
        return json.loads(subprocess.check_output(["git","show",ref+":data/original-client/quests/playable.json"],cwd=WORK))
    a,c=playable("052d98a7"),playable(BASE)
    extra=c["quests"][len(a["quests"]):]
    assert [x["questId"] for x in extra]==[66284,66086]
    assert dict(c,quests=c["quests"][:-2])==a
    replaced={x["questId"]:x for x in extra}
    assert len(rows["quests"])==5239 and rows["registered"] is False
    diff=[x["questId"] for x,y in zip(old["quests"],rows["quests"],strict=True) if x!=y]
    print("catalog diff",diff,original,current,flush=True)
    assert set(diff)==set(replaced)
    assert dict(old,quests=[replaced.get(x["questId"],x) for x in old["quests"]])==rows
    (tree/driver.BOOK).mkdir(exist_ok=True,parents=True)
    shared.write(tree/driver.BOOK/"complete.json",rows)
    (HERE/"catalog-check.json").write_text(json.dumps(dict(source="052d98a7",base=BASE,original=original,current=current,changed=diff,unchanged=5239-len(diff)),indent=1)+"\n",encoding="utf8")
scope.full.catalog=reviewed_catalog

def setup(tree):
    assert scope.extract(tree)==read(HAND/'duty-service/scope.json')
    shutil.copyfile(HAND/'duty-finish/Fixture.cs.in',tree/'src/Reimagined.Runs/Fixture.cs')
    targets=evidence['candidates']
    assert len(targets)==7 and sum(x['objective'] for x in targets)==1
    (tree/'targets.json').write_text(json.dumps([[x[k] for k in ['npc','layout','slot','candidate','cast']] for x in targets]),encoding='utf8')
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/'contact-settlement').extra())
print(result)
assert result['answers']==[1,2] and result['held']==9 and result['denied']>=55
record=dict(base=BASE,live=False,registered=False,synthetic=True,dispatch='OPEN',secondVictory='OPEN',fixtures=[7,11],
            patches=[p.relative_to(WORK).as_posix() for p in stack],items=items,
            sha256=hashlib.sha256(patch.read_text(encoding='utf8').encode()).hexdigest(),result=result)
(HERE/'verified.json').write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode())
