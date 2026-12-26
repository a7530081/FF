"""Run the native identity and acceptance probes in one fresh, offline SDK build."""
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile
from identity import BASE, HERE, ROOT, dump, inspect, run


def package(data,candidates):
    dump(HERE/"guarded.json",dict(registered=False,quests=candidates))
    target="src/Reimagined.Runs/QuestJobIdentity.cs"
    text=(HERE/"QuestJobIdentity.cs.in").read_text(encoding="utf8")
    inputs={
        "JOBS":[f'["{r["code"]}"] = {r["id"]},' for r in data["jobs"]],
        "LEVELS":[f'[{q}] = {n},' for q,n in data["category35"].items()],
        "POINTS":[f'{q} => ({r["issuer"]}, {r["location"]}, {r["territory"]}, {v["requirements"]["previous"][0]}),'
                  for (q,r),v in zip(data["proof"].items(),candidates,strict=True) if v["questId"]==q]}
    assert len(inputs["POINTS"])==2
    for key,lines in inputs.items():
        pad=12 if key=="POINTS" else 8
        assert text.count("{{"+key+"}}")==1
        text=text.replace("{{"+key+"}}","\n".join(" "*pad+line for line in lines))
    content=text.splitlines()
    delta=[f"diff --git a/{target} b/{target}","new file mode 100644","--- /dev/null","+++ b/"+target,
           f"@@ -0,0 +1,{len(content)} @@",*["+"+s for s in content]]
    patch=HERE/"identity.patch"
    patch.write_text("\n".join(delta)+"\n",encoding="utf8",newline="\n")
    return patch


def main():
    data,candidates=inspect()
    patch=package(data,candidates)
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        tree=Path(folder)
        dump(tree/"expect.json",data)
        with zipfile.ZipFile(io.BytesIO(run(["git","archive","--format=zip",BASE,"src/Reimagined.Runs","data/jobs"],ROOT))) as z:
            z.extractall(tree)
        probe=tree/"probe"
        probe.mkdir()
        (probe/"probe.csproj").write_text(
            '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType>'
            '<TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings>'
            '<Nullable>enable</Nullable></PropertyGroup><ItemGroup><ProjectReference '
            'Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        (probe/"Program.cs").write_bytes((HERE/"Check.cs").read_bytes())
        cfg=tree/"offline.config"
        cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
        env=os.environ|dict(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),
                            DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
                            GIT_CEILING_DIRECTORIES=str(HERE))
        run(["git","apply","--no-index",patch],tree,env)
        run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
        output=run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",
                    tree/"data/jobs",HERE/"guarded.json",tree/"expect.json"],probe,env)
        results=json.loads(output.decode("utf8").splitlines()[-1])
    groups={}
    for q,(exp,cat) in data.pop("primaryUnavailable").items():
        groups.setdefault(f"{exp}/{cat}",[]).append(q)
    (HERE/"primary-unavailable.ndjson").write_text(
        "".join(json.dumps(dict(expansion=int(k.split('/')[0]),primaryCategory=int(k.split('/')[1]),quests=v),
                          separators=(",",":"))+"\n" for k,v in sorted(groups.items())),encoding="utf8",newline="\n")
    dump(HERE/"verified.json",dict(results=results,**data))
    print(results)


if __name__=="__main__":
    main()
