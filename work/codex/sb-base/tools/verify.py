"""Apply only the HW proposal in an independent checkout; test the production ARR loader."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
from collections import Counter
import json
import os
import subprocess
import shutil
from definitions import HERE, ROOT, TARGET, build, version, slug
from routes import read
TOOLS=Path(__file__).resolve().parent


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--base',required=True)
    parser.add_argument('version',type=int)
    base=parser.parse_args().base
    count=len(read(HERE.parent/'routes/main.json'))
    g=['git','-c','safe.directory='+ROOT.as_posix()]
    sdk=ROOT/'work/engine_route/dotnet/dotnet.exe'
    def run(args,cwd,env=None):
        result=subprocess.run(list(map(str,args)),cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        text=result.stdout.decode('utf-8',errors='replace')
        if result.returncode:
            raise RuntimeError(text[-4200:])
        return text
    with TemporaryDirectory(dir=HERE) as td:
        repo=Path(td)/'private'
        run(g+['clone','--quiet','--shared','--no-checkout',ROOT,repo],HERE)
        run(g+['sparse-checkout','set','--no-cone','/src/','/tests/Reimagined.Quests.Checks/','/data/','/config/','/Directory.Build.props','/global.json'],repo)
        run(g+['checkout','--quiet','--detach',base],repo)
        files=['data/original-client/quests/'+x for x in ('playable.json','definitions-e25d.json')]
        before=[(repo/p).read_bytes() for p in files]
        patch=HERE/'definitions.patch'
        run(g+['apply','--check',patch],repo)
        run(g+['apply',patch],repo)
        data=json.loads((repo/TARGET).read_bytes())
        assert data==build()
        assert before==[(repo/p).read_bytes() for p in files]
        assert not ({q['questId'] for q in data['quests']} & {q['questId'] for q in json.loads(before[0])['quests']})
        scratch=repo/'verify'
        scratch.mkdir()
        config=scratch/'NuGet.Config'
        config.write_text('<configuration><packageSources><clear /></packageSources></configuration>',encoding='utf-8')
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(scratch/'cli'),NUGET_PACKAGES=str(scratch/'nuget'),DOTNET_NOLOGO='1',
               DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',MSBUILDDISABLENODEREUSE='1',
               REIMAGINED_QUESTS_TMP=str(repo/'lane-events/quests'))
        sample=scratch/'sample'
        sample.mkdir()
        project=sample/'Load.csproj'
        project.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        shutil.copyfile(TOOLS/'LoadChecks.cs',sample/'Program.cs')
        suites={}
        for name,path,args,expected in [('proposal',project,['--',repo/TARGET,str(count)],f'DEFINITIONS {count}/{count}'),
                ('ARR',repo/'tests/Reimagined.Quests.Checks/Reimagined.Quests.Checks.csproj',[],'CHECKS 56/56')]:
            run([sdk,'restore',path,'--configfile',config,'-p:NuGetAudit=false','--disable-build-servers'],repo,env)
            out=run([sdk,'run','--project',path,'--no-restore','--disable-build-servers','-p:UseSharedCompilation=false',*args],repo,env)
            if expected not in out:
                raise RuntimeError(out[-2200:])
            suites[name]=[line for line in out.splitlines() if expected in line][-1]
        report=dict(base=run(g+['rev-parse','HEAD'],repo).strip(),quests=len(data['quests']),suites=suites,
                    stepTypes=dict(Counter(s['type'] for q in data['quests'] for s in q['steps'])),
                    disabled=all(not q['enabled'] for q in data['quests']),productionCatalogsUnmodified=True)
        (HERE/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(report)

if __name__=='__main__':
    main()
