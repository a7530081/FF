"""Generate the disabled data candidates; replay the offline Runs proposal in a fresh private directory."""
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile
from inspect_tc import BASE, HERE, ROOT, collect, core, run


def write(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")


def package(selected,bindings,missing):
    # 67870 has no quest accept/reward path, so don't register a synthetic report endpoint.
    proposal=deepcopy([selected[67820],selected[67933]])
    for row in proposal:
        row["steps"][1]["type"]="unresolved"
        row["openReasons"] += ["ordinary-trade-not-integrated","repeatable-quest-state-not-supported"]
    write(HERE/"guarded.json",dict(registered=False,quests=proposal))
    write(HERE/"items-extra.json",dict(registered=False,rows=missing))
    target = "src/Reimagined.Runs/AnimaJournal.cs"
    query=bindings[67870]
    def values(items):return ", ".join(map(str,items))
    def pair(items):return f"new({items[0]}, {items[1] if len(items)>1 else 0})"
    keys={
        "GEAR":"\n".join(f'        [{x["job"]}] = new({pair(x["give"])}, {pair(x["receive"])}),'
                         for x in bindings[67820]["gear"]),
        "JOBS":values(bindings[67933]["jobs"]),
        "CODES":"\n".join(f'        ["{v}"] = {k},' for k,(v,) in core.scan("ClassJob",[1]) if k in query["jobs"]),
        "KNIGHT":values(map(pair,query["knight"])), "OTHER":values(query["other"]),
        "RECIPES":"\n".join(f'        new({r["id"]}, {r["order"]}, {r["category"]}, {r["sand"]}, [{values(map(tuple,r["cost"]))}]),'
                            for r in query["exchange"])}
    template = (HERE/"AnimaRules.cs.txt").read_text(encoding="utf8")
    for k,v in keys.items():
        assert template.count("{{"+k+"}}")==1
        template=template.replace("{{"+k+"}}",v)
    code=template.splitlines()
    lines = [f"diff --git a/{target} b/{target}","new file mode 100644","--- /dev/null","+++ b/"+target,
             f"@@ -0,0 +1,{len(code)} @@",*["+"+s for s in code]]
    patch = HERE/"ordinary.patch"
    patch.write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
    return patch


def main():
    original,bindings,missing,names = collect()
    patch = package(original,bindings,missing)
    assert len(missing)==84
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        tree=Path(folder)
        write(tree/"original.json",dict(registered=False,quests=list(original.values())))
        write(tree/"examples.json",bindings)
        data=json.loads(run(["git","show",BASE+":data/original-client/items/items.json"],ROOT))
        data["rows"].extend(missing)
        assert len(data["rows"])==len({x["id"] for x in data["rows"]})
        (tree/"items.json").write_text(json.dumps(data,ensure_ascii=False,separators=(",",":")),encoding="utf8")
        with zipfile.ZipFile(io.BytesIO(run(["git","archive","--format=zip",BASE,"src/Reimagined.Runs"],ROOT))) as z:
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
                    tree/"original.json",HERE/"guarded.json",tree/"examples.json",tree/"items.json"],probe,env)
        results=json.loads(output.decode("utf8").splitlines()[-1])
    write(HERE/"verified.json",dict(base=BASE,registered=False,missing=len(missing),replay=results,
                                     bindings=bindings,items=names))
    print(results)


if __name__=="__main__":
    main()
