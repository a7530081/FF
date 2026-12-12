"""Replay transfers together on the reviewed E26-live2 baseline."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys,subprocess,re,hashlib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
HAND=HERE.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="656efaf"
def check_projection():
    from importlib.util import spec_from_file_location,module_from_spec
    spec=spec_from_file_location("projection",HAND/"arr-catalog/project.py")
    project=module_from_spec(spec)
    spec.loader.exec_module(project)
    rel="data/original-client/quests/definitions-e25d.json"
    with TemporaryDirectory(dir=HERE) as tmp:
        root=Path(tmp)
        source=root/rel
        source.parent.mkdir(parents=True)
        out=root/"work/codex/out.json"
        out.parent.mkdir(parents=True)
        def load(commit):
            data=subprocess.check_output(["git","show",commit+":"+rel],cwd=ROOT)
            source.write_bytes(data)
            project.project(root,out)
            return json.loads(data)
        old=load("0ec1949")
        new=load(BASE)
        def steps(d):
            return next(s for q in d["quests"] if q["questId"]==65939 for s in q["steps"] if s["seq"]==2)
        prev,now=steps(old),steps(new)
        removed=prev["targetEobj"].pop(0)
        assert removed["eobjId"]==2001260 and removed["levelRow"]==3929792
        changed=0
        for x,y in zip(prev["interactions"],now["interactions"],strict=True):
            if x!=y:
                assert x["completesStep"] and not y["completesStep"]
                x["completesStep"]=False
                changed+=1
        assert old==new and changed==2
        source.write_bytes(source.read_bytes()+b" ")
        try:project.project(root,out)
        except ValueError as e:assert "review new source" in str(e)
        else:raise AssertionError("unexpected digest accepted")
def run():
    check_projection()
    dirs=["hw-base/arrival-routes","hw-base/arrival-late","sb-base/arrival-routes","shb-base/arrival-routes","ew-base/arrival-routes","dt-base/arrival-routes","hw-base/trade-routes","sb-base/trade-routes","shb-base/trade-routes","ew-base/trade-routes","dt-base/trade-routes","dt-base/70476-delivery"]
    scope.BASE=scope.full.BASE=BASE
    suites={d:read(WORK/d/"verified.json") for d in dirs}
    stack=read(HAND/"direct-start/verified.json")["patches"].copy()
    inputs={}
    for d,v in suites.items():
        assert v["patches"][:-1]==stack[:len(v["patches"])-1] and v["synthetic"] and not v["live"] and not v["registered"]
        stack.append(v["patches"][-1])
        name=Path(stack[-1]).stem
        assert name not in inputs
        inputs[name]=v["plans"]
    with TemporaryDirectory(dir=HERE) as tmp:
        dest=Path(tmp)
        blocks=[]
        runlines=[]
        for i,d in enumerate(dirs):
            source=(WORK/d/"Probe.cs").read_text(encoding="utf8").removeprefix("#nullable enable\n")
            imports,code=source.split("\n\n",1)
            assert imports.startswith("using ") and "Console.WriteLine(" in code
            blocks.append("namespace Suite%d {\n%s\nstatic class Probe { public static void Run(){\n%s\n}}}"%(i,imports,code))
            runlines.append(f'Replay("{d}",Suite{i}.Probe.Run);')
        wrapper="""#nullable enable
var results=new Dictionary<string,System.Text.Json.JsonElement>();
void Replay(string name,Action test){
    var orig=Console.Out;
    using var output=new StringWriter();
    try{Console.SetOut(output);test();}finally{Console.SetOut(orig);}
    results.Add(name,System.Text.Json.JsonSerializer.Deserialize<System.Text.Json.JsonElement>(output.ToString()));
}
"""
        (dest/"Probe.cs").write_text(wrapper+"\n".join(runlines+["Console.WriteLine(System.Text.Json.JsonSerializer.Serialize(results));"]+blocks),encoding="utf8")
        def setup(tree):
            scope.BASE=scope.full.BASE=BASE
            assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
            assert hashlib.sha256((tree/driver.BOOK/"complete.json").read_bytes().replace(b"\r\n",b"\n")).hexdigest()=="cb11a72a78e3f95847b7f8e4a7a8a060652ea86fe7dd6581dd216cd0be22dffc"
            for name,plans in inputs.items():
                (tree/(name+".json")).write_text(json.dumps(plans),encoding="utf8")
            fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
            fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
            (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
        result=driver.replay(dest,BASE,[WORK/p for p in stack],setup,b.module(HAND/"contact-settlement").extra())
    assert result=={d:v["result"] for d,v in suites.items()}
    totals={k:sum(r[k] for r in result.values()) for k in ("paid","routes","checks","denied")}
    assert totals["routes"]==32
    record=dict(base=BASE,live=False,registered=False,patches=stack,results=result,totals=totals)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(totals)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
