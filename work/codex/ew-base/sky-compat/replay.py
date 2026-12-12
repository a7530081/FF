"""Replay the unchanged HW and renamed EW probes separately against the same combined patch list."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import shutil
import sys
import subprocess

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver

def one(q):
    for name,body in runpy.run_path(str(HERE/"verify.py"))["collect"]().items():
        assert (HERE/name).read_text(encoding="utf8")==body,name
    spec=read(HERE/"verified.json")
    base=scope.BASE=scope.full.BASE=spec["base"]
    stack=[WORK/p for p in spec["patches"]]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        runs=tree/"src/Reimagined.Runs"
        for name in ("SkyJourney","EwSkyJourney"):
            assert (runs/(name+".cs")).is_file()
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (67185,67204,69945,69946):
            assert not book[n]["enabled"]
            if n in (67185,67204):
                assert not book[n]["rewards"]["systemRewards"]
                assert [(s["seq"],s["type"]) for s in book[n]["steps"]]==[(0,"accept"),(255,"report")]
            else:
                assert book[n]["requirements"]["previous"]==[n-1] and book[n]["level"]==85
        assert [(s["seq"],s["type"]) for s in book[69945]["steps"]]==[
            (0,"accept"),(1,"unresolved"),(2,"unresolved"),(3,"talk"),(4,"unresolved"),(5,"unresolved"),(255,"report")]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",runs/"BeforeChain.cs")
    hw=q=="67185"
    baseline=WORK/("hw-base/67185-service" if hw else "ew-base/69945-service")
    source=baseline if hw else HERE
    program=(source/"Probe.cs").read_text(encoding="utf8")
    # Wrap each original case, never an individual operation. A retry gets
    # an unused synthetic file and starts with pre-case counters and prizes.
    loop="foreach(bool cid in new[]{true,false})" if hw else "for(int choice=0;choice<4;choice++)"
    totals="(n,checks,denied,paid)" if hw else "(n,checks,denied,paid,following,doors,halls,islands,opened,wins,returns)"
    file="sky-test-{id}" if hw else "sky69945-{choice}"
    head,body=program.split(loop+"\n{\n")
    body,tail=body.split("\n}\nConsole.WriteLine(")
    assert body.count(file+".json")==1 and tail.count("new{checks,")==1
    body=body.replace(file+".json",file+"{retrySuffix}.json")
    tail=tail.replace("new{checks,","new{retries,checks,")
    wrapper="""
{
    var prior=TOTALS;
    SAVE
    for(int retryIndex=0;;retryIndex++){
        string retrySuffix=retryIndex==0?"":$"-retry-{retryIndex}";
        try{
BODY
            break;
        }
        catch(IOException ex) when(retryIndex<2 && OperatingSystem.IsWindows() &&
            (ex.HResult & 65535)==1175 && ex.StackTrace?.Contains("WriteEnvelope")==true){
            TOTALS=prior;
            RESTORE
            retries++;
            System.Threading.Thread.Sleep(150);
        }
    }
}
Console.WriteLine("""
    wrapper=wrapper.replace("TOTALS",totals).replace("SAVE","" if hw else "int prizeCount=prizes.Count;")
    wrapper=wrapper.replace("RESTORE","" if hw else "prizes.RemoveRange(prizeCount,prizes.Count-prizeCount);")
    program=head+"int retries=0;\n"+loop+wrapper.replace("BODY",body)+tail
    with TemporaryDirectory(dir=HERE) as tmp:
        loc=Path(tmp)
        (loc/"Probe.cs").write_text(program,encoding="utf8",newline="\n")
        actual=driver.replay(loc,base,stack,setup,b.module(HAND/"contact-settlement").extra())
    retries=actual.pop("retries")
    assert 0<=retries<=(4 if hw else 8)
    expected=read(baseline/"verified.json")["result"]
    assert actual==expected,(q,actual,expected)
    print(json.dumps(dict(result=actual,retries=retries)))

def main():
    # scope.extract redirects module globals into its temporary tree.
    # Discard those globals by isolating each driver in its own process.
    spec=read(HERE/"verified.json")
    results={}
    retries={}
    for q in ("67185","69945"):
        child=subprocess.run([sys.executable,"-B","-X","utf8",str(HERE/"replay.py"),"--one",q],
                             cwd=HERE,stdout=subprocess.PIPE,check=True)
        data=json.loads(child.stdout.splitlines()[-1])
        results[q]=data["result"]
        retries[q]=data["retries"]
    report=dict(base=spec["base"],patches=spec["patches"],synthetic=True,live=False,registered=False,
                separateBuilds=True,separateProcesses=True,results=results,retries=retries)
    (HERE/"replay.json").write_text(json.dumps(report,indent=1)+"\n",encoding="utf8",newline="\n")
    print(json.dumps(report))

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    if len(sys.argv)==1:
        main()
    else:
        assert len(sys.argv)==3 and sys.argv[1]=="--one" and sys.argv[2] in ("67185","69945")
        one(sys.argv[2])
