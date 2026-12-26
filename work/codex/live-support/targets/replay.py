"""A fresh, offline copy of committed Runs and a console probe. No host, network source, or user state."""
import difflib,io,json,os,subprocess,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
BASE="6f32a13"
WORK=ROOT/"work/codex"
SDK=ROOT/"work/engine_route/dotnet/dotnet.exe"
def run(cmd,cwd=ROOT,env=None):
    p=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr).decode("utf8","replace")[-2800:])
    return p.stdout
def blob(path):return run(["git","show",BASE+":"+str(path).replace("\\","/")])
def dump(data):return json.dumps(data,ensure_ascii=False,indent=1)+"\n"
def save(path,data):path.write_bytes(data.encode("utf8"))
def patch(path,body):
    lines=body.strip().splitlines()
    return "\n".join([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
                      f"@@ -0,0 +1,{len(lines)} @@",*["+"+v for v in lines]])+"\n"
def test(here,patches,setup):
    assert here.is_relative_to(WORK/"live-support") and __debug__
    with tempfile.TemporaryDirectory(dir=here) as tmp:
        tree=Path(tmp)
        data=run(["git","-c","core.autocrlf=false","archive","--format=zip",BASE,"src/Reimagined.Runs"])
        with zipfile.ZipFile(io.BytesIO(data)) as arc:
            for f in arc.namelist():
                assert (tree/f).resolve().is_relative_to(tree)
            arc.extractall(tree)
        for p in patches:
            assert p.resolve().is_relative_to(WORK/"live-support")
            for action in (["--check"],[]):
                run(["git","-c","core.autocrlf=false","apply","--whitespace=error","--no-index",*action,str(p)],tree,dict(os.environ,GIT_CEILING_DIRECTORIES=str(here)))
        setup(tree)
        proj=tree/"Probe"
        proj.mkdir()
        save(proj/"Probe.csproj",'<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable><TreatWarningsAsErrors>true</TreatWarningsAsErrors></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        save(proj/"Program.cs",(here/"Probe.cs").read_text(encoding="utf8"))
        cfg=tree/"NuGet.Config"
        save(cfg,"<configuration><packageSources><clear/></packageSources></configuration>")
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"pkg"),DOTNET_CLI_TELEMETRY_OPTOUT="1",
                 DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",MSBUILDDISABLENODEREUSE="1",DOTNET_NOLOGO="1",
                 TEMP=str(tree),TMP=str(tree),DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true")
        run([SDK,"restore",proj,"--configfile",cfg,"--disable-build-servers","-p:NuGetAudit=false"],tree,env)
        run([SDK,"build",proj,"--no-restore","--disable-build-servers","-p:UseSharedCompilation=false"],tree,env)
        return json.loads(run([SDK,proj/"bin/Debug/net8.0/Probe.dll"],tree,env))
