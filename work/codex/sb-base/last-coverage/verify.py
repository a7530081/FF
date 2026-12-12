from pathlib import Path
from collections import Counter
import sys,json,hashlib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="f9c044d8"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import read,driver,scope

def digest(p):return hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
def write(name,obj):
    (HERE/name).write_bytes((json.dumps(obj,indent=1,ensure_ascii=False)+"\n").encode())
def run():
    state=read(WORK/"sb-base/council-68718/quest-status.json")
    origin=WORK/state["parent"]
    rows=[r for era in "hw sb shb ew dt".split() for r in read(origin/(era+"-quest-status.json"))]
    ids={r["id"]:r for r in rows}
    assert len(ids)==len(rows)==737
    for d in state["delta"]:ids[d["id"]].update(d)
    assert Counter(r["status"] for r in rows)==state["counts"]
    prev=read(HERE.parent/"delta-coverage/verified.json")
    stack=list(prev["patches"])
    assert len(stack)==277 and all(digest(WORK/p)==prev["sha256"][p] for p in stack)
    expected={}
    names="plain-interviews basin-rescue courier-68482 range-pairs-68065 aid-68073 gate-68082 hall-68502 doma-68561 ship-68607 council-68718".split()
    inputs={}
    preamble="#nullable enable\nusing Reimagined.Runs;\nusing System.Text.Json;\nusing R=Reimagined.Runs.RunService;\n"
    blocks=[];records=[]
    runs=["var all=new Dictionary<string,object>();"]
    for i,name in enumerate(names):
        folder=WORK/"sb-base"/name
        v=read(folder/"verified.json")
        assert v["synthetic"] and not v["live"] and not v["registered"]
        expected[name]=v["result"]
        for path in v["patches"]:

            if path not in stack:stack.append(path)
        src=(folder/"Probe.cs").read_text(encoding="utf8")
        import re
        inputs[name],=re.findall(r'File.ReadAllBytes\("([a-z]+\.json)"\)',src)
        assert len(set(inputs.values()))==len(inputs)
        src=src[src.index("var book="):]
        code,tail=src.split("Console.WriteLine(JsonSerializer.Serialize(")
        obj,types=tail.split("));",1)
        blocks.append("static object Suite"+str(i)+"(){\n"+code+"return "+obj+";\n}\n")
        records.append(types)
        runs.append(f'all["{name}"]=Suite{i}();')
    runs.append("Console.WriteLine(JsonSerializer.Serialize(all));")
    scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
        for name in names:
            file=inputs[name]
            (tree/file).write_bytes(json.dumps(read(WORK/"sb-base"/name/"verified.json")["proof"]).encode())
    import tempfile
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        d=Path(temp)
        src=preamble+"\n".join(runs)+"\n"+"\n".join(blocks+records)
        (d/"Probe.cs").write_bytes(src.encode())
        result=driver.replay(d,BASE,[WORK/f for f in stack],setup,b.module(HAND/"contact-settlement").extra())
    def stable(obj):return {n:{k:v for k,v in r.items() if k!="retries"}for n,r in obj.items()}
    assert stable(expected)==stable(result),result
    assert len(set(stack))==len(stack)==307
    assert "sb-base/delta-coverage/delivery.patch" in stack and "sb-base/tide-deliveries/tide.patch" not in stack and "sb-base/post-five/tide.patch" in stack
    sums=Counter()
    for v in result.values():sums.update(v)
    group=read(HERE.parent/"delta-coverage/queue.json")[:31]
    assert Counter(ids[i]["status"] for i in group)==dict(paid=31)
    assert set(group)=={x["Id"] for name in names for x in read(WORK/"sb-base"/name/"verified.json")["proof"]}
    assert all(not ids[i]["live"] and ids[i]["reference"].split("/")[-1] in names for i in group)
    write("quest-status.json",[ids[i] for i in group])
    queue=[r["id"]for r in rows if r["status"]=="queued"]
    assert queue==read(HERE.parent/"delta-coverage/queue.json")[31:] and queue[0]==68815
    write("queue.json",queue)
    sb=[ids[r["id"]]for r in read(origin/"sb-quest-status.json")]
    assert not any(r["status"]=="queued"for r in sb)
    write("sb-status.json",dict(counts=Counter(x["status"]for x in sb),rows=sb))
    write("verified.json",dict(base=BASE,live=False,registered=False,synthetic=True,patches=stack,
        sha256={f:digest(WORK/f)for f in stack},counts=state["counts"],totals=sums,result=result))
    (HERE/"apply-order.md").write_bytes(("# 合編順序\n\n先依 [前 277 份](../delta-coverage/apply-order.md) 套用，再依下列順序套用。只用獨立副本。保留 post-five/tide.patch。前一組用 delta-coverage/delivery.patch 取代 tide-deliveries/tide.patch，不要兩份都套。新組呼叫 AttachTideDeliveries，回執型別 TideDeliveryProof。\n\n"+"".join(f"{i}. [{f}](../../{f})\n"for i,f in enumerate(stack[277:],278))).encode())
    print(len(stack),sums)
if __name__=="__main__":
    if not __debug__:raise RuntimeError()
    run()
