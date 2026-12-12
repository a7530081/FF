"""Compile the five console probes together on one isolated copy and also check the observation-only patch."""
import io,os,sys,zipfile,tempfile,json,shutil,importlib.util
from pathlib import Path
from hashlib import sha256
HERE=Path(__file__).resolve().parent
LS=HERE.parent
sys.path.insert(0,str(LS/"targets"))
import reports
from replay import BASE,WORK,test,run,save,dump,blob
ORDER=["targets/targets.patch","turn-in/turn-in.patch","objectives/objectives.patch","catalog/filter.patch",
       "field/field.patch","battles/station-battles.patch","handoff/report-trades.patch","field/lighthouse.patch"]
NAMES=["targets","turn-in","objectives","catalog","field"]
def load(path):return json.loads(path.read_bytes())
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj
def program():
    code="""using System.Text.Json;
var results=new Dictionary<string,JsonElement>();
void Replay(string name,Action probe){
    var output=Console.Out;
    using var stream=new StringWriter();
    Console.SetOut(stream);
    try{probe();}finally{Console.SetOut(output);}
    results.Add(name,JsonSerializer.Deserialize<JsonElement>(stream.ToString()));
}
"""
    bodies=[]
    for i,name in enumerate(NAMES):
        lines=(LS/name/"Probe.cs").read_text(encoding="utf8").removeprefix("#nullable enable\n").splitlines()
        usings=[]
        while lines[0].startswith("using ") and lines[0].endswith(";"):usings.append(lines.pop(0))
        assert usings
        code+=f'Replay("{name}",Suite{i}.Check.Run);\n'
        bodies.append("\n".join([f"namespace Suite{i} {{",*usings,"static class Check { public static void Run(){",*lines,"}}}"]))
    return code+"Console.WriteLine(JsonSerializer.Serialize(results));\n"+"\n".join(bodies)

def main():
    file,proposal=reports.create()
    patches=[LS/p for p in ORDER]
    assert patches[-2]==file
    tc=module("station_targets",LS/"targets/verify.py")
    tc.evidence_cache=tc.evidence()
    obs=module("station_review",LS/"battles/verify.py")
    result={}
    book="data/original-client/quests/"
    extra=["data/jobs",book+"definitions-e25d.json",book+"playable.json",book+"quest-exp.json",
           book+"spawn-groups-e25d.json",book+"station-trial.json"]
    def setup(tree):
        with zipfile.ZipFile(io.BytesIO(run(["git","-c","core.autocrlf=false","archive","--format=zip",BASE,*extra]))) as z:
            assert all((tree/f).resolve().is_relative_to(tree) for f in z.namelist())
            z.extractall(tree)
        for args in (["--check"],[]):
            run(["git","apply","--no-index","--whitespace=error",*args,str(patches[-1])],tree,
                dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        for file in ("playable.json","station-trial.json"):
            assert (tree/book/file).read_bytes()==blob(book+file)
        defs={v["questId"]:v for v in load(tree/book/"definitions-e25d.json")["quests"]}
        assert [n for n in defs if defs[n]!=tc.defs[n]]==[65939]
        assert len(defs[65939]["steps"][2]["targetEobj"])==1
        assert load(tree/reports.DEST)==proposal and reports.replay(proposal)==130
        overlay=load(tree/"data/original-client/proposals/stations/targets.json")
        assert not overlay["enabled"] and overlay==tc.evidence_cache
        selected=[defs[k] for k in [66079,*tc.needed]]
        trials=[tc.read(tc.QD/f"trial/{n}.json") for n in tc.needed if (tc.QD/f"trial/{n}.json").is_file()]
        def subset(name,rows):save(tree/(name+".json"),dump(dict(quests=rows)))
        subset("original",selected)
        for name,rows in [("selected",selected),("trials",trials),("playable",[tc.play[66079]])]:
            subset(name,tc.project(rows,overlay,True))
        subset("sample",[tc.play[n] for n in (66004,65948)])
        shutil.copyfile(tree/book/"playable.json",tree/"live.json")
        ids=[66079,65843,65938,66039,66004]
        for name,keys in [("mixed",ids),("inverted",ids[::-1]),("duplicate",[66004,66004]),("broken",[65843]),("null-name",[66039])]:
            subset(name,[defs[n] for n in keys])
        save(tree/"missing.json",'{"quests":[{"questId":66004}]}')
        save(tree/"bad.json",'{"quests":[')
        doc=load(tree/"live.json")
        doc["quests"].extend(tc.project([defs[n] for n in (65917,65939,65938)],overlay,True))
        save(tree/book/"field-only.json",dump(doc))
        broken=load(tree/book/"spawn-groups-e25d.json")
        row,=[r for r in broken["groups"] if r["questId"]==65917]
        row["placements"][1]["levelRow"]=3838969
        save(tree/"wrong.json",dump(broken))
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
        policy=module("battle_observer",tree/"work/e26/tools/station_battle_support.py")
        result["battles"]=obs.replay(policy,policy.load_catalog())
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        root=Path(temp)
        save(root/"Probe.cs",program())
        result.update(test(root,patches[:-1],setup))
    for name,seen in result.items():
        expected=load(LS/name/"verified.json")
        assert seen==expected.get("result",expected.get("replay")),(name,seen)
    total=sum(result[k]["checks"] for k in NAMES)
    assert total==987 and result["battles"]["cases"]==12 and result["battles"]["denied"]==296
    report=dict(base=BASE,live=False,enabled=False,registered=False,checks=total,reportChecks=130,results=result,
                patches=[dict(path=k,sha256LF=sha256(f.read_bytes().replace(b"\r\n",b"\n")).hexdigest()) for k,f in zip(ORDER,patches)])
    save(HERE/"verified.json",dump(report))
    print(total,result["battles"])
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    main()
