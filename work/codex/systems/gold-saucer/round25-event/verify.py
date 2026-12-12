"""Apply the published arcade scorer and new disabled proposal to an isolated directory."""
from collections import Counter
from dataclasses import asdict,replace
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from bindings import HERE,collect,AWARDS


def make_patch(data):
    chunks=[]
    for name,body in [("arcade-wallet.py",(HERE/"wallet.py").read_text(encoding="utf8")),
                      ("arcade-bindings.json",json.dumps(data,separators=(",",":")))]:
        p="arcade_wallet.py" if name=="arcade-wallet.py" else name
        lines=body.rstrip().splitlines()
        chunks.extend([f"diff --git a/{p} b/{p}","new file mode 100644","--- /dev/null","+++ b/"+p,
                       f"@@ -0,0 +1,{len(lines)} @@",*["+"+line for line in lines]])
    target=HERE/"settlement.patch"
    target.write_text("\n".join(chunks)+"\n",encoding="utf8",newline="\n")
    return target


def replay(api):
    c=Counter()
    def restored(w):
        after=api.restore(json.loads(json.dumps(asdict(w))))
        assert after==w
        c["reload"]+=1
        return after
    def refuse(w,op,group="invalid"):
        assert api.transition(w,op,enabled=True) is None
        c[group]+=1
    def accept(w,op,dg,dm):
        assert api.transition(w,op) is None and api.transition(w,op,enabled=1) is None
        c["off"]+=2
        updated,receipt=api.transition(w,op,enabled=True)
        assert receipt==(op.operation,op.kind,op.visit.actor,op.visit.token,dg,dm)
        assert (updated.gil,updated.mgp)==(w.gil+dg,w.mgp+dm)
        assert api.transition(restored(updated),op,enabled=True)==(updated,receipt)
        c["retry"]+=1
        return updated
    W,R,V=api.Wallet,api.Request,api.Visit
    cashier=V(1,10,144,5580999,1011038,0,0)
    top=R(1,"exchange",cashier,True,10)
    start=W(1,100,0)
    for initial,quantity in [(0,500),(499,1),(497,3)]:
        result=accept(W(1,quantity*10,initial),replace(top,value=quantity),-10*quantity,quantity)
        assert (result.gil,result.mgp)==(0,500)
    for w,n in [(start,11),(start,0),(start,-1),(start,True),(start,1.0),(W(1,9999,500),1),
                (W(1,9999,499),2),(W(1,9999,501),1)]:
        refuse(w,replace(top,value=n),"exchangeLimits")
    for wrong in [replace(top,kind="withdraw"),replace(top,confirmed=False),
                  replace(top,visit=replace(cashier,placement=5038690)),replace(top,visit=replace(cashier,zone=1))]:
        refuse(start,wrong,"cashier")
    w=accept(start,top,-100,10)
    refuse(w,replace(top,value=3))
    refuse(w,replace(top,operation=2))
    for id_,item in api.DATA["machines"].items():
        machine=int(id_)
        cases=list(AWARDS[machine].items())
        if machine==2359297:
            cases=[(1,20),(2,20),(3,30),(4,30),(5,50),(6,50)]
        for point in item["placements"]:
            v=V(1,11,144,point,item["object"],machine,3)
            admit=R(2,"admit",v,True)
            cancel=R(3,"cancel",v,True)
            for kw in ({"fee":11},{"fee":-1},{"fee":True},{"placement":0},{"zone":143},
                       {"object_id":2000000},{"machine":2359301},{"actor":2},{"token":10}):
                refuse(w,replace(admit,visit=replace(v,**kw)),"admission")
            refuse(w,replace(admit,confirmed=False),"admission")
            active=accept(w,admit,0,-3)
            assert active.active==v
            refuse(active,replace(admit,operation=10,visit=replace(v,token=13)),"busy")
            refuse(active,replace(top,operation=10,visit=replace(cashier,token=13),value=1),"busy")
            cancelled=accept(active,cancel,0,0)
            assert cancelled.active is None and cancelled.mgp==7
            refuse(cancelled,replace(admit,operation=4),"spent")
            for value,prize in cases:
                finish=R(4,"finish",v,True,value)
                refuse(w,finish,"noAdmission")
                refuse(cancelled,finish,"cancelled")
                after=accept(restored(active),finish,0,prize)
                assert after.active is None and after.mgp==7+prize
                c["settlements"]+=1
                refuse(after,replace(finish,operation=5),"paid")
                refuse(after,cancel,"paid")
                refuse(after,replace(finish,value=None),"changedRetry")
                assert api.transition(after,admit,enabled=True)[0]==after
                for ki in ("placement","zone","object_id","machine","actor","fee","token"):
                    refuse(active,replace(finish,visit=replace(v,**{ki:getattr(v,ki)+1})),"foreign")
                refuse(active,replace(finish,confirmed=False),"unconfirmed")
            for unknown in [None,False,0,-1,1.0,"未確認"]:
                refuse(active,R(8,"finish",v,True,unknown),"unpriced")
            near=accept(W(1,0,api.DATA["maxMgp"]),admit,0,-3)
            refuse(near,R(7,"finish",v,True,cases[0][0]),"overLimit")
            reopened=accept(cancelled,replace(admit,operation=6,visit=replace(v,token=12)),0,-3)
            refuse(reopened,R(7,"finish",v,True,cases[0][0]),"stale")
    return c


def main():
    data=collect()
    patch=make_patch(data["catalog"])
    with TemporaryDirectory(dir=HERE) as tmp:
        for src in (HERE.parent/"activities/arcade/rules.patch",patch):
            for check in (["--check"],[]):
                subprocess.run(["git","apply","--no-index",*check,str(src)],cwd=tmp,check=True,
                               env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        sys.path.insert(0,tmp)
        import arcade_wallet as api
        assert Path(api.__file__).resolve().parent==Path(tmp).resolve()
        data["synthetic"]=replay(api)
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(data["synthetic"])


if __name__=="__main__":
    main()
