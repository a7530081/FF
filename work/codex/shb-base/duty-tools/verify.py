from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,tempfile
from build import TOOLS,ROOT,CODEX,VERSIONS,read

def run(cwd,args,env=None):
    p=subprocess.run(list(map(str,args)),cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    txt=p.stdout.decode('utf8','replace')
    if p.returncode:raise RuntimeError(txt[-3500:])
    return txt.strip()
def git(root,*args):return run(root,['git','-c','safe.directory='+root.as_posix(),*args])
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('slug',choices=VERSIONS)
    parser.add_argument('--base',default='origin/main')
    args=parser.parse_args()
    HW=CODEX/(args.slug+"-base")
    HERE=HW/"duty-results"
    PREFIX="data/original-client/proposals/"+args.slug+"-duties"
    base=git(ROOT,'rev-parse',args.base+'^{commit}')
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)/'copy'
        git(ROOT,'clone','--local','--shared','--no-checkout',ROOT,tree)
        git(tree,'sparse-checkout','set','--no-cone','/src/','/data/original-client/')
        git(tree,'checkout','--detach',base)
        arr=HW.parent/'arr-base/round2-duties/result-rule/result-rule.patch'
        manifests=read(HERE/'manifest.json')
        for patch in [arr,HW/'definitions/definitions.patch']+[HERE/r['patch'] for r in manifests]:
            git(tree,'apply','--check','--index','--ignore-space-change',patch)
            git(tree,'apply','--index','--ignore-space-change',patch)
        for r in manifests:
            assert hashlib.sha256((HERE/r['patch']).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==r['sha256']
            candidate=read(tree/PREFIX/f"duties/cfc-{r['cfc']}.json")
            assert candidate['duty']['territoryType']==r['zone'] and candidate['duty']['tcName']==r['name']
        jobs={r['quest'] for r in manifests}
        proj=tree/'data/original-client/quests/proposals'
        selected=[q for f in [args.slug+'-definitions.json'] for q in read(proj/f)['quests'] if q['questId'] in jobs]
        assert len(selected)==len(jobs)
        (tree/'selected.json').write_text(json.dumps(dict(quests=selected,aliases={})),encoding='utf8')
        test=tree/'replay'
        test.mkdir()
        shutil.copyfile(TOOLS/'Replay.cs',test/'Program.cs')
        csproj=test/'Test.csproj'
        csproj.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        cfg=test/'NuGet.Config'
        cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/'work/engine_route/dotnet/dotnet.exe'
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(test/'cli'),NUGET_PACKAGES=str(test/'nuget'),DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',DOTNET_CLI_TELEMETRY_OPTOUT='1')
        run(tree,[sdk,'restore',csproj,'--configfile',cfg,'--disable-build-servers'],env)
        results=run(tree,[sdk,'run','--project',csproj,'--no-restore','--disable-build-servers','-p:UseSharedCompilation=false','--',tree,args.slug],env)
        assert f'{len(manifests)}/{len(manifests)} positive'  in results and not git(tree,'diff','HEAD','--name-only','--','data/original-client/duties/index.json','data/original-client/quests/playable.json')
        (HERE/'verified.json').write_text(json.dumps(dict(base=base,quests=len(jobs),checks=results.splitlines(),indexChanged=False),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        print(results)
if __name__=='__main__':main()
