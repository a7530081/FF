"""Replay all 25 task-24 patches on one isolated checkout. No servers, external packages or live client."""
import argparse,hashlib,json,os,runpy,shutil,subprocess,sys,tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
ARR=HERE.parent
CODEX=ARR.parent
ROOT=CODEX.parents[1]
DUTIES=ARR/'round2-duties'
ORDER=[6,8,57,11,58,15,16,830,27,32,72,77,79,59,60,61,84]
PATCHES=[DUTIES/f'cfc-{n}/cfc-{n}.patch' for n in ORDER]+[
    DUTIES/'result-rule/result-rule.patch',DUTIES/'cfc-6/modern-binding/modern-binding.patch',
    DUTIES/'cfc-8/modern-binding/cfc8-modern-binding.patch',DUTIES/'final-binding/final-binding.patch',
    *(ARR/f'round2-trials/{k}.patch' for k in ('k2','emote','event_npc')),
    CODEX/'hw-base/01-definitions/01-definitions.patch']
def run(cwd,args,env=None):
    p=subprocess.run(list(map(str,args)),cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    s=p.stdout.decode('utf8','replace')
    if p.returncode:raise RuntimeError(s[-2500:])
    return s.strip()
def git(cwd,*args):return run(cwd,['git','-c','safe.directory='+cwd.as_posix(),*args])
def read(p):return json.loads(p.read_bytes())
def write(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def replay(tree,base):
    git(ROOT,'clone','--shared','--local','--no-checkout',ROOT,tree)
    git(tree,'sparse-checkout','set','--no-cone','/src/','/config/','/data/','/tests/','/tools/quest-trials/','/docs/MASTER-SPEC-V3.1.md')
    git(tree,'checkout','--detach',base)
    patches=[]
    for path in PATCHES:
        git(tree,'apply','--check','--index','--ignore-space-change',path)
        git(tree,'apply','--index','--ignore-space-change',path)
        patches.append(dict(path=path.relative_to(CODEX).as_posix(),sha256=hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()))
    assert len(patches)==25
    installed=tree/'data/original-client/duties'
    initial=(installed/'index.json').read_bytes()
    live={r['cfc'] for r in read(installed/'index.json')['duties']}
    assert not set(ORDER)&live
    actual={int(f.stem) for f in (installed/'result-contracts').glob('*.json')}
    assert actual==set(ORDER)
    runpy.run_path(str(DUTIES/'fixture.py'))['fixture'](tree)
    testroot=tree/'isolated-tests'
    testroot.mkdir()
    cfg=testroot/'NuGet.Config'
    cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
    env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(testroot/'cli'),NUGET_PACKAGES=str(testroot/'pkg'),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',MSBUILDDISABLENODEREUSE='1',REIMAGINED_QUESTS_TMP=str(tree/'lane-events/quests'))
    sdk=ROOT/'work/engine_route/dotnet/dotnet.exe'
    def probe(name,source,*args):
        tmp=testroot/name
        tmp.mkdir()
        proj=tmp/'Probe.csproj'
        proj.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        shutil.copyfile(source,tmp/'Program.cs')
        return suite(proj,*args)
    def suite(project,*args):
        run(tree,[sdk,'restore',project,'--configfile',cfg,'--disable-build-servers','-p:NuGetAudit=false'],env)
        return run(tree,[sdk,'run','--project',project,'--no-restore','--disable-build-servers','-p:UseSharedCompilation=false','--',*args],env).splitlines()
    checks={}
    for kind in ('replay','result-rule'):
        output=probe(kind,DUTIES/kind/'Program.cs',tree)
        passed=[s for s in output if s.endswith('PASS')]
        assert len(passed)==17,output
        checks[kind]=passed
    # Fixture index is in its own data root. The applied checkout's production index stays byte-identical.
    fixture=testroot/'death-fixture'
    dest=fixture/'data/original-client/duties'
    shutil.copytree(installed,dest)
    index=read(dest/'index.json')
    for n in (6,8,11,57):index['duties'].append(dict(cfc=n,file=f'cfc-{n}.json'))
    write(dest/'index.json',index)
    shutil.copyfile(tree/'fixture-native.json',fixture/'selected-native.json')
    checks['death']=probe('death',DUTIES/'final-binding/Checks.cs',fixture)
    cases=read(HERE/'fixture.json')
    assert cases['dutyOrder']==ORDER
    for case in cases['finals']:
        result=f"{case['cfc']} DutyPlacedEnemy {{ Name = {case['name']}, Base = {case['base']}, Placement = {case['placement']} }} Q{case['quest']} {case['seq']}->{case['next']} exactly once"
        assert result in checks['death'],result
    assert sum('exactly once' in l for l in checks['death'])==len(cases['finals'])
    trials=runpy.run_path(str(ARR/'round2-trials/verify.py'))
    for key in ('k2','emote','event_npc'):
        code=tree/f'tools/quest-trials/{key}.py'
        rows=read(code.with_suffix('.json'))
        assert rows==trials['rules'](key) and all(not r['enabled'] for r in rows)
        evaluate=runpy.run_path(str(code))['evaluate']
        for row in rows:trials['cases'](key,row,evaluate)
        checks[key]=len(rows)
    hw=CODEX/'hw-base/01-definitions'
    hd=tree/'data/original-client/quests/proposals/hw-300-definitions.json'
    assert read(hd)==runpy.run_path(str(hw/'generate.py'))['build']()
    checks['hw-loader']=probe('hw',hw/'LoadChecks.cs',hd)[-1]
    assert '94/94' in checks['hw-loader']
    for path in runpy.run_path(str(ARR/'07-quest-battle/entry-supplement/prepare.py'))['FIXTURES']:
        target=tree/path
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/path,target)
    for name,total in [('Duty',11),('Quests',56)]:
        checks[name]=suite(tree/f'tests/Reimagined.{name}.Checks')[-1]
        assert f'{total}/{total}' in checks[name]
    protected=['data/original-client/duties/index.json','data/original-client/quests/playable.json','data/original-client/quests/definitions-e25d.json']
    assert initial==(installed/'index.json').read_bytes() and not git(tree,'diff','HEAD','--name-only','--',*protected)
    return dict(base=git(tree,'rev-parse','HEAD'),patches=patches,checks=checks,preserved=protected,installedDutyIds=sorted(live))
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--base',default='origin/main')
    parser.add_argument('--keep',action='store_true',help='retain the isolated checkout after successful verification')
    args=parser.parse_args()
    base=git(ROOT,'rev-parse','--verify',args.base+'^{commit}')
    if args.keep:
        tree=Path(tempfile.mkdtemp(dir=HERE,prefix='private-'))/'copy'
        report=replay(tree,base)
        print(tree)
    else:
        with tempfile.TemporaryDirectory(dir=HERE,prefix='private-') as t:
            report=replay(Path(t)/'copy',base)
    write(HERE/'verified.json',report)
    print(f"{report['base']} {len(report['patches'])} patches; {report['checks']['Duty']}; {report['checks']['Quests']}")
if __name__=='__main__':main()
