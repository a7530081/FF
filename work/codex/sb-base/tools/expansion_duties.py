"""Reuse ARR's duty generator and test only per-quest/territory result contracts supported by native ToDo rows."""
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import defaultdict
import hashlib,json,os,subprocess,sys
from expansion_abilities import CODEX,ROOT,HW,G,read,write,load
add=load('diff_tools',HW/'03-abilities/build.py').add
def run(cmd,wd,env=None):
    r=subprocess.run(list(map(str,cmd)),cwd=wd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);s=r.stdout.decode('utf8',errors='replace')
    if r.returncode:raise RuntimeError(s[-3500:])
    return s
def main(tag,base):
    exp=CODEX/(tag+'-base');out=exp/'duties';out.mkdir(exist_ok=True)
    obligations=read(exp/'routes/duties.json');ids=sorted({r['cfc'] for r in obligations})
    ref=lambda p:subprocess.check_output(G+['show','c7c326c:'+p],cwd=ROOT).decode('utf8')
    obs=ref('work/codex/arr-base/15-duty-coverage/observations.py').replace("{q['cfc'] for q in read('work/codex/arr-base/roadmap.json')['duties']}",repr(set(ids)))
    gen=ref('work/lane-duty/tools/build_duties.py').replace('DUTIES = [r["cfc"] for r in route["duties"]]','DUTIES = '+repr(ids))
    gen=gen[:gen.index('    indexed = {d["cfc"]: d for d in index["duties"]}')]
    with TemporaryDirectory(dir=out) as td:
        tmp=Path(td)
        for name,script,args in [('obs',obs,['--root',ROOT,'--output',tmp/'obs.json']),('gen',gen,['--source',ROOT,'--arr-coverage','--observations',tmp/'obs.json','--output',tmp/'data'])]:
            p=tmp/(name+'.py');p.write_text(script,encoding='utf8');run([sys.executable,'-B','-X','utf8',p,*args],tmp)
        repo=tmp/'private';run(G+['clone','--quiet','--shared','--no-checkout',ROOT,repo],tmp)
        git=G+['-C',repo];run(git+['sparse-checkout','set','--no-cone','/src/','/data/original-client/duties/'],tmp);run(git+['checkout','--quiet','--detach',base],tmp)
        for pp in [CODEX/'arr-base/round2-duties/result-rule/result-rule.patch',exp/'definitions/definitions.patch']:
            run(git+['apply','--index',pp],tmp)
        target=f'data/original-client/proposals/{tag}-duties'
        package=[];pairs=[]
        for c in ids:
            candidate=read(tmp/f'data/cfc-{c}.json')
            refs=[r for r in obligations if r['cfc']==c];zone=candidate['duty']['territoryType']
            assert all(r['territory']==zone and r['instance']==candidate['duty']['instanceContentRow'] for r in refs)
            text=add(f'{target}/duties/cfc-{c}.json',json.dumps(candidate,ensure_ascii=False,indent=1))
            for n in sorted({r['quest'] for r in refs}):
                raw=read(ROOT/f'data/story/quests/quests/{n}.json')
                objectives=[]
                for t in raw['objectives']['todos']:
                    for a in t['targets']:
                        if a['role']=='content-result':
                            value=dict(seq=t['completesSeq'],result=a['id'],territories=sorted({l['territoryId'] for l in t['levelDetails'] if l}),text=t['text'])
                            if value not in objectives:objectives.append(value)
                valid=[r for r in objectives if r['result']==5010000 and r['territories']==[zone]]
                sequences=sorted({r['seq'] for r in valid if type(r['seq']) is int and 0<r['seq']<255})
                # Require exactly one declared instance for this territory, and complete, unambiguous native result evidence.
                sameZone={i['cfcId'] for i in raw['content']['instanceContent'] if i['territoryId']==zone}
                if sameZone!={c} or [r['seq'] for r in valid]!=sequences:sequences=[]
                contract=dict(cfc=c,territory=zone,quest=n,clearSequence=sequences,objectives=objectives,registered=False,
                              partySize=candidate['duty']['totalPlayers'],status='conditional-result' if sequences else 'OPEN')
                text+=add(f'{target}/contracts/{n}/{c}.json',json.dumps(contract,ensure_ascii=False,indent=1));pairs.append(contract)
            p=out/f'cfc-{c}.patch';p.write_text(text,encoding='utf8',newline='\n');run(git+['apply','--index',p],tmp)
            package.append(dict(cfc=c,territory=zone,name=candidate['duty']['tcName'],quests=[r['quest'] for r in refs],patch=p.name,counts=candidate['counts'],entrance=candidate.get('entrance'),gaps=candidate.get('gaps')))
        fixture=repo/'replay';fixture.mkdir()
        shutil=__import__('shutil');shutil.copyfile(Path(__file__).with_name('ExpansionDutyChecks.cs'),fixture/'Program.cs')
        cs=fixture/'Check.csproj';cs.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        cfg=fixture/'NuGet.Config';cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/'work/engine_route/dotnet/dotnet.exe';env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(fixture/'cli'),NUGET_PACKAGES=str(fixture/'nuget'),DOTNET_NOLOGO='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
        run([sdk,'restore',cs,'--configfile',cfg,'--disable-build-servers'],repo,env)
        result=run([sdk,'run','--project',cs,'--no-restore','--disable-build-servers','-p:UseSharedCompilation=false','--',repo/target,repo/f'data/original-client/quests/proposals/{tag}-definitions.json'],repo,env)
        assert 'verified result contracts' in result
        write(out/'verification.json',dict(base=run(git+['rev-parse','HEAD'],tmp).strip(),duties=package,bindings=[{k:r[k] for k in ('quest','cfc','clearSequence','status')} for r in pairs],test=result.splitlines()[-1]))
        (out/'README.md').write_text(f'# 副本資料與勝利條件提案\n\n{len(ids)} 場各自一份修補。沿用 ARR 產生器讀本機繁中資料與場地線索，每項任務獨立對 5010000 和 ToDo 區域、階段。若只是宣告其他場次的 ID，保留 OPEN。沒有正式註冊；模擬勝利只驗結果與重送拒絕，未證明尾王死亡。verification.json 含逐場出入口線索、組數、缺口與逐任務測試結果。實機需依序記錄進入點、權威尾王實例／Base／Name、勝利、離場與任務僅推進一次。\n',encoding='utf8')
        print(tag,len(package),len(pairs),result.splitlines()[-1])
if __name__=='__main__':main(*sys.argv[1:])
