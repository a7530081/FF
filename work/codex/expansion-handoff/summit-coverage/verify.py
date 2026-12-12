from pathlib import Path
from collections import Counter
import sys,json,hashlib
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
BASE="c8bd0532"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import read,driver,scope

def digest(p):return hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
def write(name,obj):
    (HERE/name).write_bytes((json.dumps(obj,indent=1,ensure_ascii=False)+"\n").encode())
def run():
    state=read(WORK/"hw-base/desert-contacts/quest-status.json")
    origin=WORK/state["parent"]
    rows=[r for era in "hw sb shb ew dt".split() for r in read(origin/(era+"-quest-status.json"))]
    ids={r["id"]:r for r in rows}
    assert len(ids)==len(rows)==737
    for d in state["delta"]:ids[d["id"]].update(d)
    assert Counter(r["status"] for r in rows)==state["counts"]
    prev=read(HAND/"foothill-coverage/verified.json")
    stack=list(prev["patches"])
    assert len(stack)==229 and all(digest(WORK/p)==prev["sha256"][p] for p in stack)
    expected={}
    names="branch-contacts forest-ranges travel-contacts cave-trades hall-visits desert-contacts".split()
    preamble="#nullable enable\nusing Reimagined.Runs;\nusing System.Text.Json;\nusing R=Reimagined.Runs.RunService;\n"
    blocks=[];records=[]
    runs=["var all=new Dictionary<string,object>();"]
    for i,name in enumerate(names):
        folder=WORK/"hw-base"/name
        v=read(folder/"verified.json")
        assert v["synthetic"] and not v["live"] and not v["registered"]
        expected[name]=v["result"]
        for path in v["patches"]:
            if path not in stack:stack.append(path)
        src=(folder/"Probe.cs").read_text(encoding="utf8")
        if name=="desert-contacts":src=src.replace("Point","DesertPoint")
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
        import subprocess
        projected,_=json.loads(subprocess.check_output([sys.executable,"-B","-X","utf8",str(HAND/"reward-row-replay/verify.py"),"--project"],cwd=WORK.parents[1]))
        hashes=read(WORK/"hw-base/hall-visits/verified.json")["projected"]
        extra=[x for x in projected if str(x["id"]) in hashes]
        assert len(extra)==8 and {str(x["id"]):hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest() for x in extra}==hashes
        catalog=tree/"data/original-client/items/items.json"
        data=read(catalog)
        assert not set(hashes).intersection(str(x["id"]) for x in data["rows"])
        data["rows"].extend(extra)
        catalog.write_bytes(json.dumps(data,ensure_ascii=False).encode())
        for name in names:
            file=name.split("-")[0]
            (tree/(file+".json")).write_bytes(json.dumps(read(WORK/"hw-base"/name/"verified.json")["proof"]).encode())
    import tempfile
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        d=Path(temp)
        src=preamble+"\n".join(runs)+"\n"+"\n".join(blocks+records)
        (d/"Probe.cs").write_bytes(src.encode())
        result=driver.replay(d,BASE,[WORK/f for f in stack],setup,b.module(HAND/"contact-settlement").extra())
    def stable(obj):return {n:{k:v for k,v in r.items() if k!="retries"}for n,r in obj.items()}
    assert stable(expected)==stable(result),result
    assert len(set(stack))==len(stack)==247
    sums=Counter()
    for v in result.values():sums.update(v)
    group=read(HAND/"foothill-coverage/queue.json")[:23]
    assert Counter(ids[i]["status"] for i in group)==dict(paid=23)
    write("quest-status.json",[ids[i] for i in group])
    write("queue.json",[r["id"] for r in rows if r["status"]=="queued"])
    write("verified.json",dict(base=BASE,live=False,registered=False,synthetic=True,patches=stack,
        sha256={f:digest(WORK/f)for f in stack},counts=state["counts"],totals=sums,result=result))
    (HERE/"apply-order.md").write_bytes(("# 合編順序\n\n先依 [前 229 份](../foothill-coverage/apply-order.md) 套用，再依下列順序套用。只用獨立副本。\n\n"+"".join(f"{i}. [{f}](../../{f})\n"for i,f in enumerate(stack[229:],230))).encode())
    print(len(stack),sums)
if __name__=="__main__":
    if not __debug__:raise RuntimeError()
    run()
