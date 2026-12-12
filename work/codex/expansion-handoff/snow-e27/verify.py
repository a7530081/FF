"""Check all top-level era C# deliveries together, in a throwaway copy."""
from collections import Counter
from pathlib import Path
import sys,json,subprocess,re,hashlib
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
ROOT=WORK.parents[1]
BASE="3f535ad8"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import read,driver,scope
eras=["hw","sb","shb","ew","dt"]

suites={67124:"67124-receipts",67131:"67131-payment",67137:"67137-payment",67180:"67180-watch",67193:"67193-payment",67203:"67203-payment"}
def digest(p):return hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
def run():
    origin=HAND/"arrival-coverage"
    rows=sum([read(origin/(e+"-quest-status.json")) for e in eras],[])
    lookup={r["id"]:r for r in rows}
    assert len(lookup)==len(rows)==737 and Counter(r["status"] for r in rows)==read(origin/"verified.json")["counts"]
    old=read(HAND/"e27-service-order/verified.json")
    stack=list(old["patches"])
    assert all(digest(WORK/f)==old["sha256"][f] for f in stack)
    src=HERE/"Probe.cs"
    files=[];runs=[];expected={}
    for n,name in suites.items():
        d=WORK/"hw-base"/name
        v=read(d/"verified.json")
        assert not v["live"] and not v["registered"] and v["synthetic"] and (v.get("quest")==n or (n==67203 and v["quests"]==[67203,67204]))
        assert v["result"]["paid"]>0
        for p in v["patches"]:
            if p not in stack:stack.append(p)
        final=WORK/v["patches"][-1]
        assert final.parent==d
        if isinstance(v.get("sha256"),str):assert digest(final)==v["sha256"]
        row=lookup[n]
        assert row["status"]=="queued" and not row["live"]
        row.update(status="paid",reference="hw-base/"+name,gap=None)
        expected[str(n)]=v["result"]
        s=(d/"Probe.cs").read_text(encoding="utf8").replace("#nullable enable","").strip()
        header,s=s.split("var book=",1)
        s="var book="+s.replace("synthetic-","synthetic-"+str(n)+"-")
        assert s.count("Console.WriteLine(JsonSerializer.Serialize(")==1
        s=s.replace("Console.WriteLine(JsonSerializer.Serialize(","return JsonSerializer.Serialize(").rstrip()
        assert s.endswith("));")
        files.append("namespace Suite"+str(n)+" {\n"+header+"public static class Test {public static string Replay(){\n"+s[:-2]+";\n}}}\n")
        runs.append(f'replays["{n}"]=JsonSerializer.Deserialize<JsonElement>(Suite{n}.Test.Replay());')
    core=(HAND/"e27-service-order/Probe.cs").read_text(encoding="utf8")
    idx=core.index("Console.WriteLine(")
    core=core[:idx]+"var replays=new Dictionary<string,JsonElement>();\n"+"\n".join(runs)+"\n"+core[idx:].replace("new{quests=","new{replays,quests=")
    src.write_text("#nullable enable\n"+core+"\n"+"\n".join(files),encoding="utf8",newline="\n")
    scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        target=tree/"src/Reimagined.Runs"
        for path,filename in [("ew-base/70284-service/BeforeChain.cs.in","BeforeChain.cs"),("hw-base/67137-payment/Fixture.cs.in","Ready.cs"),("expansion-handoff/duty-reward-quality/Blocked.cs.in","Full.cs")]:
            (target/filename).write_bytes((WORK/path).read_bytes())
        for f,folder,key in [("category142","67131-payment","allowed"),("lines","67137-dialogue","talkKeys")]:
            (tree/(f+".json")).write_text(json.dumps(read(WORK/"hw-base"/folder/"verified.json")[key]),encoding="utf8")
    result=driver.replay(HERE,BASE,[WORK/p for p in stack],setup,b.module(HAND/"contact-settlement").extra())
    assert result["unsafeDefaults"]==0 and result["quests"]==5239
    strip=lambda obj:{n:{k:v for k,v in r.items() if k!="retries"} for n,r in obj.items()}
    assert strip(result["replays"])==strip(expected)
    counts=Counter(x["status"] for x in rows)
    for era in eras:
        (HERE/(era+"-quest-status.json")).write_text(json.dumps([r for r in rows if r["era"]==era],indent=1,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")
    (HERE/"apply-order.md").write_text("# 五版服務合編與蒼天戰鬥驗收\n\n只在獨立副本使用。含必要的提案資料，未含正式註冊或副本素材。\n\n"+"\n".join(f"{i}. [{f}](../../{f})"for i,f in enumerate(stack,1))+"\n",encoding="utf8",newline="\n")
    report=dict(base=BASE,live=False,registered=False,synthetic=True,counts=counts,patches=stack,
        sha256={f:digest(WORK/f) for f in stack},result=result)
    (HERE/"verified.json").write_text(json.dumps(report,indent=1)+"\n",encoding="utf8",newline="\n")
    print(len(stack),counts,result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
