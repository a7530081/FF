"""Replay the four final identities against production DutySession, DutyCatalog and QuestRules."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import os
import shutil
import subprocess

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent
ROOT=HERE.parents[4]
G=['git','-c','safe.directory='+ROOT.as_posix()]
read=lambda p:json.loads(p.read_bytes())
def run(cmd,cwd,env=None):
    p=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    s=p.stdout.decode('utf-8-sig',errors='replace')
    if p.returncode:raise RuntimeError(s[-3000:])
    return s
def write(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n',encoding='utf-8',newline='\n')
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--base',required=True)
    args=parser.parse_args()
    native={r['cfc']:r for r in read(PARENT/'native-audit/rows.json')['rows']}
    terrain={r['cfc']:r for r in read(PARENT/'terrain/results.json')}
    with TemporaryDirectory(dir=HERE) as temp:
        repo=Path(temp)/'private'
        run(G+['clone','--quiet','--shared','--no-checkout',ROOT,repo],HERE)
        run(G+['sparse-checkout','set','--no-cone','/src/','/data/original-client/spawns/encounters/','/data/original-client/duties/','/data/original-client/quests/'],repo)
        run(G+['checkout','--quiet','--detach',args.base],repo)
        for p in [*(PARENT/f'cfc-{n}/cfc-{n}.patch' for n in (6,8,11,57)),PARENT/'result-rule/result-rule.patch']:
            run(G+['apply','--index',p],repo)
        for n in (6,8):
            filename = 'cfc8-modern-binding.patch' if n == 8 else 'modern-binding.patch'
            patch=PARENT/f'cfc-{n}/modern-binding'/filename
            run(G+['apply','--index','--ignore-space-change',patch],repo)
        d=repo/'data/original-client/duties'
        proof={}
        for n,b,inst,name in [(6,14504,3632938,422),(8,14533,3977791,1279),(11,1455,4001014,1680),(57,246,4039257,1801)]:
            record=read(d/f'cfc-{n}.json')
            groups=record['monsterGroups']
            points=[p['instanceId'] for g in groups if g['placement']['bnpcNameId']==name and g['model']['bnpcBase']==b for p in g['placement']['points']]
            assert points==[inst]
            row=native[n]
            assert any(m['nameId']==name and m['base']==b and m['rank']==2 and m['source']=='observation' for m in row['matchedActors'])
            assert any(m['nameId']==name and m['base']==b for m in row['communityModuleMatches'])
            proof[n]=dict(nativeObjective=row['defeatTexts'],name=name,base=b,legacyInstance=inst,
                          loadedField=terrain[n],module=row['communityModuleMatches'])
            if n in (6,8):
                replay=read(PARENT/f'cfc-{n}/modern-binding/replay.json')
                assert (replay['BNpcNameId'],replay['BNpcBaseId'],replay['InstanceId'])==(name,b,inst)
                proof[n]['correctedField']=replay
            if n==11:
                assert sum((p['BNpcNameId'],p['BNpcBaseId'],p['InstanceId'])==(name,b,inst) for p in terrain[n]['finals'])==1
        proposal='src/Reimagined.Runs/DutyFinalBindings.cs'
        shutil.copyfile(HERE/'DutyFinalBindings.cs',repo/proposal)
        path='data/original-client/duties/cfc-57.json'
        doc=read(repo/path)
        assert not doc['bosses']
        doc['bosses']=[dict(role='final',bnpcNameId=1801,tcName='泰坦',evidence='native name, legacy placement 4039257, observed base 246; three-part death identity required')]
        doc['counts']['bosses']=1
        write(repo/path,doc)
        run(G+['add','-N','--',proposal],repo)
        diff=subprocess.check_output(G+['diff','--',proposal,path],cwd=repo)
        (HERE/'final-binding.patch').write_bytes(diff)
        # Explicitly exercise the deliverable against the isolated index (prior 3 duty data layers applied).
        run(G+['apply','--cached','--check',HERE/'final-binding.patch'],repo)
        index=read(d/'index.json')
        for n in (6,8,11,57):
            assert n not in [r['cfc'] for r in index['duties']]
            index['duties'].append(dict(cfc=n,file=f'cfc-{n}.json'))
        write(d/'index.json',index)  # fixture index only, never included in the admission proposal
        original=read(repo/'data/original-client/quests/definitions-e25d.json')
        selected=[q for q in original['quests'] if q['questId'] in (66337,66368,66488,66393)]
        assert len(selected)==4
        write(repo/'selected-native.json',dict(quests=selected))
        proj=repo/'probe'
        proj.mkdir()
        shutil.copyfile(HERE/'Checks.cs',proj/'Program.cs')
        csproj=proj/'Test.csproj'
        csproj.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        config=proj/'NuGet.Config'
        config.write_text('<configuration><packageSources><clear /></packageSources></configuration>')
        sdk=ROOT/'work/engine_route/dotnet/dotnet.exe'
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(proj/'cli'),NUGET_PACKAGES=str(proj/'nuget'),DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',DOTNET_NOLOGO='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',MSBUILDDISABLENODEREUSE='1')
        run([sdk,'restore',csproj,'--configfile',config,'-p:NuGetAudit=false','--disable-build-servers'],repo,env)
        output=run([sdk,'run','--project',csproj,'--no-restore','--disable-build-servers','-p:UseSharedCompilation=false','--',repo],repo,env).strip()
        write(HERE/'verification.json',dict(base=run(G+['rev-parse','HEAD'],repo).strip(),currentIndexesUnchanged=True,proof=proof,checks=output.splitlines()))
        print(output)
if __name__=='__main__':main()
