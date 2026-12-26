"""Derive unregistered solo duty inputs from native TC sheets, then load the actual patch."""
from pathlib import Path
from collections import Counter
from tempfile import TemporaryDirectory
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
CODEX=HERE.parents[1]
ROOT=CODEX.parents[1]
sys.path.insert(0,str(ROOT/'tools/store'))
from exdio import EXD,Exh,load_page,read_col

def read(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def textjson(data):return json.dumps(data,ensure_ascii=False,indent=1)+'\n'
def run(root,*args,env=None):
    p=subprocess.run(list(map(str,args)),cwd=root,env=env,capture_output=True)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr).decode('utf8','replace')[-2200:])
    return p.stdout.decode('utf8').strip()
def git(root,*args):return run(root,'git','-c','safe.directory='+root.as_posix(),*args)
def gather(sheet,columns,ids,pages):
    schema=ROOT.parent/'FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema'/(sheet+'.json')
    hints=read(schema);h=Exh(sheet)
    assert h.variant==1 and digest(EXD/(sheet+'.exh'))==hints['header_sha256']
    index={r['name']:r['original_index'] for r in hints['fields']}
    assert {k:index[k] for k in columns}==columns
    found={}
    for offset,_ in h.pages:
        _,p,raw,rows=load_page(sheet,offset)
        for n,_,_,_,body in rows:
            if n in ids:
                found[n]={k:read_col(h,body,col) for k,col in columns.items()}
                pages[p.name]=hashlib.sha256(raw).hexdigest()
    assert set(found)==set(ids)
    return found

def main():
    base=git(ROOT,'rev-parse',(sys.argv[1] if len(sys.argv)>1 else 'origin/main')+'^{commit}')
    links=read(HERE.parent/'director-families/bindings.json')
    prior=read(HERE.parent/'verification.json')
    existing=set()
    for entry in prior['order']:
        found=re.search(r'/cfc-(\d+)\.patch$',entry)
        if found:existing.add(int(found.group(1)))
    arr={int(p.name[4:]) for p in (CODEX/'arr-base/round2-duties').glob('cfc-*') if p.is_dir() and p.name[4:].isdigit()}
    official={r['cfc'] for r in json.loads(git(ROOT,'show',base+':data/original-client/duties/index.json'))['duties']}
    existing|=arr|official
    deferred=[b for b in links if b['quest']==70058 and b['cfc']==867]
    accepted=[b for b in links if b not in deferred and b['cfc'] not in existing]
    assert len(links)==33 and len(deferred)==1 and len(accepted)==len({b['cfc'] for b in accepted})==32
    relevant={(r['quest'],r['content']):r['version'] for r in read(HERE.parent/'director-families/evidence.json') if r['disposition']=='InstanceContent-result-hook'}
    if not relevant:
        evidence=read(HERE.parent/'director-families/evidence.json')
        relevant={(r['quest'],r['content']):r['version'] for r in evidence}
    pages={};cfcCols=dict(TerritoryType=1,ContentLinkType=2,Content=3,ContentMemberType=10,UnlockQuest=14,ClassJobLevelRequired=17,ClassJobLevelSync=18,Name=43)
    icCols=dict(TimeLimitmin=2,ContentFinderCondition=8,InstanceClearGil=47)
    memCols=dict(MembersPerParty=7,PartyCount=8)
    zoneCols=dict(Name=0,ContentFinderCondition=10)
    cfc=gather('ContentFinderCondition',cfcCols,{b['cfc'] for b in accepted},pages)
    ic=gather('InstanceContent',icCols,{b['content'] for b in accepted},pages)
    member=gather('ContentMemberType',memCols,{r['ContentMemberType'] for r in cfc.values()},pages)
    zone=gather('TerritoryType',zoneCols,{r['TerritoryType'] for r in cfc.values()},pages)
    rows=[];patch=[]
    for b in accepted:
        n=b['cfc'];k=b['content'];c=cfc[n];i=ic[k];m=member[c['ContentMemberType']];z=zone[c['TerritoryType']]
        assert c['ContentLinkType']==1 and c['Content']==k and i['ContentFinderCondition']==z['ContentFinderCondition']==n
        assert m=={'MembersPerParty':1,'PartyCount':1} and c['Name'] and z['Name'] and c['UnlockQuest']==i['InstanceClearGil']==0
        duty=dict(cfc=n,tcName=c['Name'],territoryType=c['TerritoryType'],totalPlayers=1,levelRequired=c['ClassJobLevelRequired'],levelSync=c['ClassJobLevelSync'],timeLimitMin=i['TimeLimitmin'])
        tag=relevant[b['quest'],k]
        rel=f'data/original-client/proposals/solo-instances/{tag}/cfc-{n}.json'
        doc=dict(registered=False,duty=duty,instanceContent=k,memberType=c['ContentMemberType'],nativeTerritoryName=z['Name'],sourceBinding=b,rewards=dict(exp_gil=dict(InstanceClearGil=0)))
        lines=textjson(doc).splitlines()
        patch.extend([f'diff --git a/{rel} b/{rel}','new file mode 100644','--- /dev/null','+++ b/'+rel,f'@@ -0,0 +1,{len(lines)} @@',*['+'+line for line in lines]])
        rows.append(dict(version=tag,path=rel,**b,duty=duty,zoneName=z['Name'],nativeUnlockQuest=0,nativeClearGil=0))
    pp=HERE/'solo-instances.patch'
    pp.write_bytes(('\n'.join(patch)+'\n').encode('utf8'))
    with TemporaryDirectory(dir=HERE) as d:
        tree=Path(d)/'private'
        git(ROOT,'clone','--local','--shared','--no-checkout',ROOT,tree)
        git(tree,'sparse-checkout','set','--no-cone','/src/','/data/original-client/duties/')
        git(tree,'checkout','--quiet','--detach',base)
        for args in [('--check','--index'),('--index',)]:git(tree,'apply',*args,pp)
        changed=set(git(tree,'diff','--cached','--name-only',base).splitlines())
        assert changed=={r['path'] for r in rows}
        project=tree/'smoke';project.mkdir()
        (tree/'rows.json').write_text(textjson(rows),encoding='utf8')
        shutil.copyfile(HERE/'Check.cs',project/'Program.cs')
        proj=project/'Test.csproj';proj.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        cfg=project/'offline.config';cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/'work/engine_route/dotnet/dotnet.exe'
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(project/'cli'),NUGET_PACKAGES=str(project/'packages'),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',MSBUILDDISABLENODEREUSE='1')
        run(tree,sdk,'restore',proj,'--configfile',cfg,'--disable-build-servers','-p:NuGetAudit=false',env=env)
        run(tree,sdk,'run','--project',proj,'--no-restore','--disable-build-servers','-p:UseSharedCompilation=false','--',tree,env=env)
        results=read(tree/'loaded.json')
        assert len(results)==32
    (HERE/'verification.json').write_text(textjson(dict(base=base,nativePages=pages,nativeColumns=dict(ContentFinderCondition=cfcCols,InstanceContent=icCols,ContentMemberType=memCols,TerritoryType=zoneCols),comparedDutyIds=sorted(existing),excluded=deferred,perVersion=dict(Counter(r['version'] for r in rows)),loaded=results,source=rows)),encoding='utf8')
    print(base,len(rows),Counter(r['version'] for r in rows))
if __name__=='__main__':main()
