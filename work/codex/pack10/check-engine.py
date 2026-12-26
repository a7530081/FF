from pathlib import Path
import os,shutil,subprocess,json
O=Path(__file__).resolve().parent;R=O.parents[2];S=O/'reader-source';S.mkdir(exist_ok=True)
for name in ['Directory.Build.props','Directory.Build.targets','global.json']:
 if (R/name).is_file():shutil.copyfile(R/name,S/name)
for project in ['Reimagined.Server','Reimagined.Combat','Reimagined.Runs','Reimagined.Geometry']:
 for folder,dirs,files in os.walk(R/'src'/project):
  dirs[:]=[d for d in dirs if d not in ['bin','obj','.git']]
  for name in files:
   if Path(name).suffix in ['.cs','.csproj','.resx']:
    src=Path(folder)/name;dst=S/src.relative_to(R);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
C=O/'reader-check';C.mkdir(exist_ok=True)
(C/'Reader.csproj').write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../reader-source/src/Reimagined.Server/Reimagined.Server.csproj" /></ItemGroup></Project>',encoding='utf-8')
(C/'Program.cs').write_text('''using Reimagined.Server;
var table=MonsterSkillTable.Read(args[0]) ?? throw new Exception("not loaded");
var kits=table.AllKits().ToList();
if(table.MobCount!=311 || kits.Count==0) throw new Exception("bad coverage");
if(!kits.SelectMany(x=>x.Kit).Any(x=>x.ActionId==351)) throw new Exception("missing351");
Console.WriteLine(System.Text.Json.JsonSerializer.Serialize(new {mobs=table.MobCount,kits=kits.Count,attacks=kits.Sum(x=>x.Kit.Count),status="actual MonsterSkillTable.Read loaded"}));
''',encoding='utf-8')
(O/'NuGet.Config').write_text('<configuration><packageSources><clear/></packageSources></configuration>',encoding='utf-8')
tmp=O/'tmp';tmp.mkdir(exist_ok=True);env=os.environ.copy();env.update(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(O/'dotnet-home'),NUGET_PACKAGES=str(R/'work/engine_route/nuget'),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',MSBUILDDISABLENODEREUSE='1',DOTNET_CLI_UI_LANGUAGE='en',MSBuildEnableWorkloadResolver='false',TEMP=str(tmp),TMP=str(tmp))
dot=R/'work/engine_route/dotnet/dotnet.exe';out=O/'out/reader-v1';out.mkdir(parents=True,exist_ok=False)
p=subprocess.run([str(dot),'build',str(C/'Reader.csproj'),'--configfile',str(O/'NuGet.Config'),'--artifacts-path',str(out),'-c','Release','-m:1','--disable-build-servers','-p:UseSharedCompilation=false'],cwd=S,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(O/'reader-build.local.log').write_bytes(p.stdout);print('build exit',p.returncode,flush=True)
if p.returncode:print(p.stdout.decode('utf-8',errors='replace')[-1600:]);raise SystemExit(p.returncode)
p=subprocess.run([str(dot),str(out/'bin/Reader/release/Reader.dll'),str(O/'mob-skills.json')],cwd=O,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(O/'reader-result.local.log').write_bytes(p.stdout);print(p.stdout.decode('utf-8',errors='replace'),flush=True);assert p.returncode==0
(O/'engine-read-result.json').write_bytes(p.stdout)
