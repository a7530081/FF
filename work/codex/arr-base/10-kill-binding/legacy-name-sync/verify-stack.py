"""Verify the prepared private 05..11 + 10c checkout without launching services."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ARR = HERE.parents[1]
ROOT = ARR.parents[2]
SDK = ROOT / "work/engine_route/dotnet/dotnet.exe"
MODES = {"golden":736, "rotation":12, "roles":26, "starters":27}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--patch", type=Path, required=True)
    args = parser.parse_args()
    root = args.checkout.resolve(strict=True)
    if not root.is_relative_to(HERE) or not (root / ".git").is_dir():
        parser.error("requires an isolated clone inside this layer")
    out = root / "verification"
    out.mkdir(exist_ok=True)
    env = dict(os.environ, DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(out/"cli"), NUGET_PACKAGES=str(out/"nuget"), DOTNET_NOLOGO="1",
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1", MSBUILDDISABLENODEREUSE="1",
               REIMAGINED_QUESTS_TMP=str(root/"lane-events/quests"), REIMAGINED_DUTY_TMP=str(out/"duty"), PYTHONUTF8="1")
    def run(*args):
        p=subprocess.run(list(map(str,args)),cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        text=p.stdout.decode("utf8",errors="replace")
        if p.returncode: raise RuntimeError(text)
        return text
    def save(name,data):
        (HERE/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    base=run("git","rev-parse","HEAD").strip()
    sha=hashlib.sha256(args.patch.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
    audit=json.loads((HERE/"audit.json").read_bytes())
    expected={(r["quest"],r["seq"],r["base"],r["legacyNames"][0]) for r in audit["rows"] if r["decision"]=="inferred"}
    assert len(expected)==14 and len(audit["controls"])==64
    for name in ("kill-bindings.json","kill-bindings-e25d.json"):
        path="data/original-client/quests/"+name
        old=json.loads(run("git","show",":"+path))["bindings"]
        new=json.loads((root/path).read_bytes())["bindings"]
        fields=("questId","seq","bnpcBaseId","bnpcNameId")
        key=lambda r:tuple(r[f] for f in fields)
        old_ids={key(r) for r in old}
        assert len(new)==len(old)+len(expected) and not expected & old_ids
        assert [r for r in new if key(r) in old_ids]==old
        added=[r for r in new if key(r) not in old_ids]
        assert {key(r) for r in added}==expected and all(r["label"]=="INFERRED" for r in added)
    populations={}
    for name,field in [("data-ready-e25d","quests"),("playable","quests"),("playable-blocked-e25d","blocked")]:
        path="data/original-client/quests/"+name+".json"
        old=json.loads(run("git","show",":"+path))[field]
        new=json.loads((root/path).read_bytes())[field]
        keys=lambda rows:{r["questId"] for r in rows}
        assert keys(old)==keys(new),(name,keys(old)^keys(new))
        if name=="playable": assert old==new
        populations[name]=len(new)
    route=json.loads(run(sys.executable,"-B","-X","utf8",ARR/"08-eobj/recount.py",root))["after"]
    assert route == json.loads((ARR/"11-instance-duty/route.json").read_bytes())["after"]
    save("route.json",dict(base=base,patch_sha256=sha,after=route,unchanged_from="11-instance-duty"))
    offline=out/"NuGet.Config"
    offline.write_text("<configuration><packageSources><clear/></packageSources></configuration>",encoding="utf8")
    modes={}
    for name,count in [("Quests",55),("Duty",10)]:
        project=root/("tests/Reimagined."+name+".Checks")
        run(SDK,"restore",project,"--configfile",offline,"-p:NuGetAudit=false","--disable-build-servers")
        raw=run(SDK,"run","--project",project,"--no-restore","--disable-build-servers","-p:UseSharedCompilation=false")
        (out/(name+".log")).write_text(raw,encoding="utf8"); m=re.search(r"CHECKS (\d+)/(\d+)",raw)
        assert m and int(m[1])==int(m[2])>=count,raw
        modes[name]=m[0]; print(name,m[0],flush=True)
    for name in ["event_flow","scene_flow","quest_battle_result","duty_flow"]:
        raw=run(sys.executable,"-B","-X","utf8","work/original-client-run/test_"+name+".py")
        last=raw.strip().splitlines()[-1]
        if name=="event_flow": assert re.fullmatch(r"[1-9]\d* passed, 0 failed",last),raw
        elif name=="scene_flow": assert re.fullmatch(r"ok [1-9]\d* fail 0 interactions walked [1-9]\d*",last),raw
        else:
            m=re.search(r"(\d+)/(\d+)",last)
            assert m and m[1]==m[2],raw
        modes[name]=last; print(name,last,flush=True)
    save("test-results.json",dict(base=base,patch_sha256=sha,suites=modes,populations=populations))
    art=out/"build"; project=root/"tests/Reimagined.JobSim/Reimagined.JobSim.csproj"
    run(SDK,"build",project,"--configfile",offline,"--artifacts-path",art,"-c","Release","-m:1","--disable-build-servers","-p:UseSharedCompilation=false")
    dll=art/"bin/Reimagined.JobSim/release/Reimagined.JobSim.dll"
    jobs=root/"evidence/jobs"; jobs.mkdir(parents=True,exist_ok=True)
    paths={"golden":art/"golden.txt","rotation":jobs/"rotation-golden-thm-blm.txt","roles":jobs/"rotation-golden-roles.txt","starters":jobs/"rotation-golden-starters.txt"}
    measured={}
    for mode,count in MODES.items():
        path=paths[mode]; raw=run(SDK,dll,mode,root,*([path] if mode=="golden" else []))
        assert re.search(rf"\b{count} scenarios\b",raw),raw
        measured[mode]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size)
        print(mode,count,measured[mode],flush=True)
    ref=json.loads((ARR/"11-instance-duty/gold-results.json").read_bytes())["measured"]
    save("gold-results.json",dict(base=base,patch_sha256=sha,scenarios=MODES,measured=measured,identical=measured==ref))
    assert measured==ref
if __name__=="__main__":
    main()
