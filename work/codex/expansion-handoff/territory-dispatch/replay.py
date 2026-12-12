"""Replay the supplemental service rule in an isolated copy. Uses synthetic callbacks only."""
import difflib
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
ROOT = WORK.parents[1]
PREV = WORK/"sb-base/68089-replay"
BRANCH = HERE.parent/"territory-branches"
BASE = "3edcf862c1e9ab3ec14b75e98ceee52c0a4072bb"
sys.path[:0] = [str(PREV),str(BRANCH)]
import verify as previous
import driver

read = previous.read


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")


def change(s, before, after):
    assert s.count(before)==1, before
    return s.replace(before,after)


def bridge():
    path = "src/Reimagined.Runs/TwoDutyRoute.cs"
    content = (PREV/"bridge.patch").read_text(encoding="utf8").splitlines()[5:]
    assert all(line.startswith("+") for line in content)
    old = "".join(s[1:]+"\n" for s in content)
    patched = change(old,"int? PriorCounter=null);","int? PriorCounter=null,TerritoryDispatch.Witness? Witness=null);")
    patched = change(patched,"            if (step.Type!=\"unresolved\" ||\n",
        """            if (step.Type!="unresolved" || e.Witness is not { } w ||
                w.Territory!=territory || w.PriorFlag!=e.Flag1 ||
                TerritoryDispatch.Query(owner,q.Id,p.Seq,activeAttempt,w,enabled) is not true ||
""")
    patched = change(patched,"ObservedArea:true))","ObservedArea:true,Witness:w))")
    patch = HERE/"require-dispatch.patch"
    diff = difflib.unified_diff(old.splitlines(True),patched.splitlines(True),"a/"+path,"b/"+path,n=1)
    patch.write_text(f"diff --git a/{path} b/{path}\n"+"".join(diff).replace("\n \n","\n\n"),encoding="utf8",newline="\n")
    return patch


def build_probe(tmp):
    intro = (HERE/"cases.cs.in").read_text(encoding="utf8")
    p = (PREV/"Probe.cs").read_text(encoding="utf8")
    p = change(p,"IEnumerable<E> Wrong",intro+"\nIEnumerable<E> Wrong")
    p = change(p,"        yield return e with { ObservedArea=false };","""        foreach(var wrong in UnknownArea(e)) yield return wrong;
        yield return e with { ObservedArea=false };""")
    p = change(p,'    Test(s.GetInventorySnapshot(Op()).Gil==start,"early payment");',"""    if(e.ObservedArea)
    {
        foreach(var invalid in UnknownArea(e))
        {
            Test(!s.TwoDutyStage(Op(),e.Attempt,invalid,true).Accepted,"bad callback admitted");
            Test(s.GetQuestSnapshot(Op()).Active.Single().Seq==e.Seq,"advanced on unknown");
            serviceRejected++;
        }
    }
    Test(s.GetInventorySnapshot(Op()).Gil==start,"early payment");""")
    p = change(p,"new {checks,bad,progress","new {checks,bad,compared,serviceRejected,progress")
    p += "\nrecord Check(int Quest,int Seq,TerritoryDispatch.Witness Event,bool? Expected);\n"
    (tmp/"Probe.cs").write_text(p,encoding="utf8",newline="\n")


def samples(tree,rows):
    query = previous.module("patched_area",tree/"tools/quest-territory-observation/query.py")
    out, route = [], {}
    for row in rows:
        q,s,slot = row["quest"],row["stage"],row["slots"][0]
        zone,bit = row.get("territory",200),row.get("bit",1)
        w = dict(owner="10",quest=q,seq=s,slot=slot,attempt=21,seqZero=0,dispatched=True,
                 source=5020000,kind=1,territory=zone,bit=bit,priorFlag=False)
        if q==68089:
            route[s] = w
        tests = [{},{"slot":slot+1},{"seqZero":s},{"seqZero":None},{"seqZero":256},{"priorFlag":True},
                 {"priorFlag":None},{"bit":None},{"bit":bit+1},{"source":5010000},{"kind":2},{"territory":0},
                 {"territory":zone+1},{"dispatched":False},{"dispatched":None},{"attempt":99},{"owner":"other"},
                 {"seq":s+1},{"quest":q+1}]
        for changes in tests:
            v = {**w,**changes}
            expected = None
            if v["dispatched"] and (v["owner"],v["attempt"],v["quest"],v["seq"])==("10",21,q,s):
                flags = {v["bit"]:v["priorFlag"]} if v["bit"] is not None else {}
                expected = query.player_accept(q,s,v["source"],v["kind"],v["territory"],flags,
                                              enabled=True,listener=v["slot"],seq_zero=v["seqZero"])
            if not changes:
                assert expected is (True if row["category"]=="conditional" else None)
            out.append(dict(quest=q,seq=s,event=v,expected=expected))
    write(tree/"comparison.json",out)
    events = read(tree/"events.json")
    for e in events:
        if e["seq"] in route:
            v = route[e["seq"]]
            assert all(e[k]==v[k] for k in ("owner","quest","seq","attempt","source","territory","kind"))
            assert e["flag1"] is v["priorFlag"] is False and e["observedArea"]
            e["witness"]=v
    assert [v["slot"] for v in route.values()]==[10,14]
    write(tree/"events.json",events)


def main():
    previous.BASE = BASE
    rows=read(BRANCH/"verified.json")["rows"]
    prior=read(PREV/"verified.json")
    paths=[WORK/v for v in prior["order"]]
    def key(v):
        return "null" if v is None else str(v)
    table=[f'        [({r["quest"]},{r["stage"]})]=({r["slots"][0]},{key(r.get("territory"))},{key(r.get("bit"))}),'
           for r in rows if r["category"]=="conditional"]
    assert len(table)==154
    paths += [BRANCH/"branches.patch",driver.patch(HERE,"dispatch.patch","TerritoryDispatch.cs.in",table),bridge()]
    extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json","data/original-client/travel","config/travel/flight.json"]
    def setup(tree):
        previous.prep(tree)
        samples(tree,rows)
    with TemporaryDirectory(dir=HERE) as tmp:
        tmp=Path(tmp)
        build_probe(tmp)
        patches=paths.copy()
        # Match the archive's line endings only on the pre-existing ClientTravel.cs hunk.
        target="src/Reimagined.Runs/ClientTravel.cs"
        with zipfile.ZipFile(io.BytesIO(subprocess.check_output(["git","archive","--format=zip",BASE,target],cwd=ROOT))) as z:
            crlf=b"\r\n" in z.read(target)
        assert paths[13].name=="flight-currents.patch"
        flight=paths[13].read_bytes().replace(b"\r\n",b"\n")
        split=flight.index(b"diff --git ",10)
        hunk=flight[:split]
        if crlf:
            hunk=b"".join(line.replace(b"\n",b"\r\n") if line[:1] in (b"+",b"-",b" ") and not line.startswith((b"+++",b"---")) else line
                          for line in hunk.splitlines(keepends=True))
        patches[13]=tmp/"local-flight.patch"
        patches[13].write_bytes(hunk+flight[split:])
        result=driver.replay(tmp,BASE,patches,setup,extra)
    assert result["serviceRejected"]==40 and result["compared"]==159*19
    assert all(result[k]==prior["result"][k] for k in ("progress","change","following","attuned","required"))
    write(HERE/"verified.json",dict(base=BASE,registered=False,synthetic=True,live=False,result=result,
                                    order=[p.relative_to(WORK).as_posix() for p in paths]))
    print(result)


if __name__=="__main__":
    main()
