from pathlib import Path
import sys
import json
import shutil

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import driver,scope,read
BASE="3ab44c80"


import subprocess
WORK=HAND.parent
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


if not __debug__:raise RuntimeError()
short=batch.module(HAND/"short-main")
sys.path.insert(0,str(WORK/"systems/solo-round2"))
import native
lv=native.rows("Level",["Object","Type","Territory"])
proof=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69931,70272]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1]
    slots=[(20,3,2012112,8951668,958),(21,3,1042016,9024249,958)] if n==69931 else [(5,2,1045401,9836195,963),(6,2,1045402,9836196,963),(7,2,1045403,9836197,963),(17,5,1045412,9842558,956),(23,5,1045766,10011076,956)]
    for i,s,obj,row,z in slots:
        assert t[f"QuestListenerParams[{i}].Listener"]==obj and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==s
        assert lv[row]==dict(Object=obj,Territory=z,Type=45 if obj==2012112 else 8)
    if n==69931:assert len(ops["OnScene00024"])==1949
    else:assert ops["OnScene00007"][0][3]=="BindCharacter" and lv[9842563]["Type"]==51
    proof.append(dict(id=n,source=digest,slots=slots))
scope.full.BASE=scope.BASE=BASE
def setup(tree):
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").rstrip().splitlines()
name="src/Reimagined.Runs/EntryObservation.cs"
path=HERE/"entry.patch"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
result=driver.replay(HERE,BASE,[path],setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["accepted"]==3 and result["rejected"]==73
(HERE/"verified.json").write_bytes((json.dumps(dict(base=BASE,live=False,registered=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
