"""Compile and test the unregistered trade proposal in an isolated, offline Runs copy."""
from collections import Counter
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile
from audit import HERE, ROOT, collect, route

BASE = "90b6ccb9d3a2fac592daf33924579672d00aa626"
run = route.run


def write(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")


def package(original,bindings):
    proposal = deepcopy(original)
    for row in proposal:
        row["steps"][1]["type"]="unresolved"
        row["openReasons"] += ["event-item-acquisition-unobserved", "event-item-consumption-unobserved"]
    write(HERE/"guarded.json",dict(registered=False,quests=proposal))
    target = "src/Reimagined.Runs/EventTradeJournal.cs"
    rows = [f'        [{q}] = new({r["item"]}, {r["receiver"]}, {r["level"]}, {r["territory"]}),'
            for q,r in sorted(bindings.items())]
    template = (HERE/"TradeRule.cs.txt").read_text(encoding="utf8")
    code = template.replace("{{RULES}}","\n".join(rows)).splitlines()
    lines = [f"diff --git a/{target} b/{target}","new file mode 100644","--- /dev/null","+++ b/"+target,
             f"@@ -0,0 +1,{len(code)} @@",*["+"+s for s in code]]
    patch = HERE/"trade.patch"
    patch.write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
    return patch


def main():
    original,bindings,groups = collect()
    patch = package(original,bindings)
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        tree=Path(folder)
        write(tree/"original.json",dict(registered=False,quests=original))
        write(tree/"examples.json",list(bindings.values()))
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
                    tree/"original.json",HERE/"guarded.json",tree/"examples.json"],probe,env)
        results=json.loads(output.decode("utf8").splitlines()[-1])
    report = dict(base=BASE,scope=Counter(v["kind"] for v in groups.values()),replay=results,
                  bindings=bindings,candidates=groups)
    write(HERE/"verified.json",report)
    print(report["scope"],results)


if __name__=="__main__":
    main()
