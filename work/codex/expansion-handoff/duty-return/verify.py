"""Rebuild and test the disabled duty/return observation patch."""
from collections import Counter,defaultdict
from dataclasses import replace,fields
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from collect_pairs import HERE,collect,FAMILY


def export(rows):
    rules=[]
    for r in rows:
        a=r["area"]
        rules.append([r["quest"],r["sequence"],r["cfc"],r["content"],r["instanceZone"],r["listener"]["slot"],
                      a and a["territory"],a and a["listener"]["slot"],a and a["needsSeqZero"]])
    assert len({(row[0],row[1]) for row in rules})==len(rules)
    out=[]
    for name,body in [("gate.py",(HERE/"gate.py").read_text(encoding="utf8")),
                      ("rules.json",json.dumps(rules,separators=(",",":")))]:
        p=f"tools/quest-duty-return/{name}"
        lines=body.rstrip().splitlines()
        out.extend([f"diff --git a/{p} b/{p}","new file mode 100644","--- /dev/null","+++ b/"+p,
                    f"@@ -0,0 +1,{len(lines)} @@",*["+"+s for s in lines]])
    target=HERE/"pairs.patch"
    target.write_text("\n".join(out)+"\n",encoding="utf8",newline="\n")
    return target


def check(module,data):
    g=module
    count=Counter()
    receipts={}
    order=defaultdict(list)
    def test(label,value,expected):
        assert value is expected,(label,value,expected)
        count[label]+=1
    for n,r in enumerate(data["bindings"],1000):
        q,s=r["quest"],r["sequence"]
        ctx=(1,21,q,s,n)
        t=g.Ticket(*ctx,r["cfc"],r["content"],r["instanceZone"])
        e=g.Result(t,t,t,FAMILY,r["listener"]["slot"],False,True,True)
        receipts[q,s]=e
        order[q].append((s,n))
        test("off",g.victory(*ctx,e),None)
        test("won",g.victory(*ctx,e,enabled=True),True)
        for field,value,expected in [("family","QUESTBATTLE",False),("slot",e.slot+1,False),
                                     ("won",False,False),("won",1,None),("flag1",True,False),
                                     ("flag1",None,None),("dispatched",False,None)]:
            test("result",g.victory(*ctx,replace(e,**{field:value}),enabled=True),expected)
        for part in ("registered","entered","reported"):
            for key in fields(t):
                for v in (getattr(t,key.name)+1,True):
                    bad=replace(e,**{part:replace(t,**{key.name:v})})
                    test("mixedTicket",g.victory(*ctx,bad,enabled=True),False)
        for v in (0,True,None):
            test("instance",g.victory(*ctx[:4],v,e,enabled=True),None)
        a=r["area"]
        current=(1,21,q,s+1,n)
        arrival=g.Arrival(*current,a["listener"]["slot"] if a else 1,5020000,1,a["territory"] if a else 1,
                          True,False,0 if a and a["needsSeqZero"] else None)
        test("off",g.returned(*current,e,arrival),None)
        if not a:
            test("unproven",g.returned(*current,e,arrival,enabled=True),None)
            continue
        test("observed",g.returned(*current,e,arrival,enabled=True),True)
        for key in ("actor","attempt","quest","stage","origin_instance","slot","source","kind","territory"):
            for value in (getattr(arrival,key)+1,True):
                invalid=replace(arrival,**{key:value})
                unknown = key=="slot" and type(value) is not int
                test("wrongArrival",g.returned(*current,e,invalid,enabled=True),None if unknown else False)
        for key,v,expected in [("dispatched",False,None),("flag1",None,None),("flag1",True,False)]:
            test("unknownFlag",g.returned(*current,e,replace(arrival,**{key:v}),enabled=True),expected)
        for bad in [None,replace(e,won=False),replace(e,entered=replace(t,instance=n+1))]:
            test("missingReceipt",g.returned(*current,bad,arrival,enabled=True),None)
        if a["needsSeqZero"]:
            for zero in (None,False,-1,256,s+1):
                test("zero",g.returned(*current,e,replace(arrival,seq_zero=zero),enabled=True),None)
    for q,items in order.items():
        if len(items)==2:
            for (s,n),(other,_) in [items,items[::-1]]:
                test("otherBattle",g.victory(1,21,q,s,n,receipts[q,other],enabled=True),False)
    for quest,excluded in data["excluded"]:
        for s,n in order[quest]:
            e=receipts[quest,s]
            t=replace(e.reported,cfc=excluded)
            wrong=replace(e,registered=t,entered=t,reported=t)
            test("declarationOnly",g.victory(1,21,quest,s,n,wrong,enabled=True),False)
    return dict(cases=sum(count.values()),byCase=count,dual=[q for q in order if len(order[q])==2])


def main():
    data=collect()
    patch=export(data["bindings"])
    with TemporaryDirectory(dir=HERE) as tmp:
        for flag in (["--check"],[]):
            subprocess.run(["git","apply","--no-index",*flag,str(patch)],cwd=tmp,check=True,
                           env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        spec=importlib.util.spec_from_file_location("duty_pair",Path(tmp)/"tools/quest-duty-return/gate.py")
        gate=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=gate
        spec.loader.exec_module(gate)
        data["synthetic"]=check(gate,data)
    data.update(registered=False,live=False,officialProgress=False)
    lines=["# 五版的副本結果與下一個地圖回呼","",
           "依原生階段列出。遊戲欄位空缺維持 OPEN。末欄為 R10 quest_progress_execution.jsonl.gz 行號。","",
           "|版本|任務|階段|CFC 與台服名稱|實例內容／副本區域|返區階段／區域／監聽槽|需另給 SEQ_0|R10 行|",
           "|---|---|---:|---|---|---|---|---:|"]
    for r in data["bindings"]:
        a=r["area"]
        target=f'{a["stage"]}／{a["territory"]}／{a["listener"]["slot"]}' if a else "OPEN"
        zero=("是" if a["needsSeqZero"] else "否") if a else "—"
        lines.append(f'|{r["version"]}|{r["quest"]} {r["name"]}|{r["sequence"]}|{r["cfc"]} {r["dutyName"]}|'
                     f'{r["content"]}／{r["instanceZone"]}|{target}|{zero}|{r["r10Line"]}|')
    (HERE/"matrix.md").write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(data["synthetic"])


if __name__=="__main__":
    main()
