"""Compile all duty proposals once and replay eight independent baselines in the same binary."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import importlib.util
import json
import shutil
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
BASE="15340cc"
S=HAND/"duty-service"
sys.path.insert(0,str(S))
import scope
from scope import driver,read

SUITES=[S,HAND/"duty-evidence",HAND/"duty-double",HAND/"duty-admission",HAND/"duty-talk-service",
        HAND/"duty-turn-in",WORK/"ew-base/70284-service",WORK/"sb-base/68610-service"]
PATCHES=[S/"duty-service.patch",HAND/"territory-dispatch/dispatch.patch",HAND/"flight-currents/flight-currents.patch",
         HAND/"duty-objective-roles/roles.patch",HAND/"duty-evidence/objective-win.patch",
         HAND/"duty-admission/admission.patch",HAND/"duty-post-talk/post-talk.patch",
         HAND/"duty-talk-service/contact.patch",HAND/"duty-turn-in/turn-in.patch",
         WORK/"ew-base/70000-follow/source.patch",WORK/"ew-base/70284-service/lunar.patch",
         WORK/"sb-base/68610-service/route.patch"]


def module(directory):
    spec=importlib.util.spec_from_file_location("batch_"+directory.name.replace("-","_"),directory/"verify.py")
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def render(i,directory):
    # Keep the original C# checks. Only namespace and fixture filenames differ.
    raw=(directory/"Probe.cs").read_text(encoding="utf8")
    src=raw.replace('File.ReadAllBytes("cases.json")',f'File.ReadAllBytes("cases-{i}.json")')
    src=src.replace('Path.GetFullPath($"',f'Path.GetFullPath($"suite-{i}-')
    start=src.splitlines()
    imports=[]
    while start and start[0].startswith("using ") and start[0].endswith(";"):
        imports.append(start.pop(0))
    block="\n".join(start)
    code,sep,records=block.partition("\nrecord ")
    assert "Console.WriteLine(" in code and imports
    return "\n".join([f"namespace Suite{i} {{",*imports,"static class Test { public static void Run(){",
                      code,"}}",sep+records,"}"])


def wrap():
    run="""var results=new Dictionary<string,System.Text.Json.JsonElement>();
void Replay(string name,Action act)
{
    var original=Console.Out;
    using var stdout=new StringWriter();
    try{Console.SetOut(stdout);act();}
    finally{Console.SetOut(original);}
    results.Add(name,System.Text.Json.JsonSerializer.Deserialize<System.Text.Json.JsonElement>(stdout.ToString()));
}
"""
    run+="".join(f'Replay("{d.name}",Suite{i}.Test.Run);\n' for i,d in enumerate(SUITES))
    run+="Console.WriteLine(System.Text.Json.JsonSerializer.Serialize(results));\n"
    return run+"\n".join(render(i,d) for i,d in enumerate(SUITES))


def objective_cases(bindings):
    expected=read(HAND/"duty-objective-roles/verified.json")["rows"]
    out=[]
    for b,r in zip(bindings,expected,strict=True):
        assert r["binding"]==[b[k] for k in ("quest","stage","content","zone")] and r["cfc"]==b["cfc"]
        out.append({**b,"listener":b["slot"],"slot":b["areaSlot"],"todo":r["todo"] or 0,
                    "texts":[v["text"] for v in r["objectives"]],"candidate":r["candidate"]})
    return out


def run():
    bindings=module(S).bindings()
    paired=module(HAND/"duty-double").pairs()
    contacts=module(HAND/"duty-talk-service").build()[0]
    rewards=module(HAND/"duty-turn-in")
    rewards.BASE=scope.BASE=scope.full.BASE=BASE
    reports=rewards.build()[0]
    inputs={"bindings":bindings,"paired":paired,"cases-1":objective_cases(bindings),
            "cases-4":contacts,"cases-5":reports}
    def setup(tree):
        assert scope.extract(tree)==read(S/"scope.json")
        for name,obj in inputs.items():
            (tree/(name+".json")).write_text(json.dumps(obj),encoding="utf8")
        fixtures=[HAND/"duty-finish/Fixture.cs.in",WORK/"ew-base/70284-service/BeforeChain.cs.in"]
        for i,path in enumerate(fixtures):
            shutil.copyfile(path,tree/f"src/Reimagined.Runs/TestOnly{i}.cs")
        for quest,era,begin,end in [(68610,"sb","68610-start","68610-follow")]:
            prefix=read(WORK/(era+"-base")/begin/"verified.json")
            suffix=read(WORK/(era+"-base")/end/"verified.json")
            assert prefix["quest"]==suffix["quest"]==quest and prefix["definitionSha256"]==suffix["definitionHash"]
            assert prefix["sha256"]==suffix["sha256"] and prefix["boat"]["sceneCandidate"]==6
            assert [guest["slot"] for guest in prefix["sceneBindings"]["6"]]==[9,7,5,8,6]
            assert prefix["stopBeforeDuty"]["content"]==20055
    extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json","data/original-client/travel","config/travel/flight.json"]
    with TemporaryDirectory(dir=HERE) as temp:
        path=Path(temp)
        (path/"Probe.cs").write_text(wrap(),encoding="utf8")
        stack=PATCHES.copy()
        stack[2]=rewards.flight(path)
        result=driver.replay(path,BASE,stack,setup,extra)
    assert list(result)==[s.name for s in SUITES]
    details=[]
    for d in SUITES:
        expected=read(d/"verified.json")["result"]
        observed=result[d.name]
        assert observed==expected,(d.name,[key for key in observed if observed[key]!=expected.get(key)])
        details.append(dict(directory=d.relative_to(WORK).as_posix(),checks=observed["checks"],
                            resultDigest=sha256(json.dumps(observed,sort_keys=True).encode()).hexdigest()))
    plans=[dict(patch=p.relative_to(WORK).as_posix(),sha256LF=sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest())
           for p in PATCHES]
    record=dict(base=BASE,live=False,registered=False,book=5239,patches=plans,suites=details,
                checks=sum(r["checks"] for r in details))
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(BASE,"patches",len(plans),"suites",len(details),"checks",record["checks"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
