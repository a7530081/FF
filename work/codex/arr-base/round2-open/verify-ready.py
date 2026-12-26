"""Replay the 35 front-held event-enemy-only quests through the production QuestRules in a private checkout."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import os
import subprocess

HERE=Path(__file__).resolve().parent
ARR=HERE.parent
ROOT=ARR.parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('--base',required=True)
args=parser.parse_args()
G=['git','-c','safe.directory='+ROOT.as_posix()]
def run(cmd,wd,env=None):
    p=subprocess.run(list(map(str,cmd)),cwd=wd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if p.returncode: raise RuntimeError(p.stdout.decode(errors='replace')[-2400:])
    return p.stdout.decode('utf-8-sig',errors='replace')
def read(path):return json.loads(path.read_bytes())
with TemporaryDirectory(dir=HERE) as tmp:
    repo=Path(tmp)/'private'
    run(G+['clone','--quiet','--shared','--no-checkout',ROOT,repo],HERE)
    run(G+['sparse-checkout','set','--no-cone','/src/','/tests/Reimagined.Quests.Checks/','/data/original-client/quests/'],repo)
    run(G+['checkout','--quiet','--detach',args.base],repo)
    d=repo/'data/original-client/quests'
    ready={q['questId']:q for q in read(d/'data-ready-e25d.json')['quests']}
    blocked={q['questId'] for q in read(d/'playable-blocked-e25d.json')['blocked']}
    play={q['questId'] for q in read(d/'playable.json')['quests']}
    defs={q['questId']:q for q in read(d/'definitions-e25d.json')['quests']}
    status=read(ARR/'quest-status.json')
    ids=[q['id'] for q in status if q['id'] in ready and q.get('round2') and q['round2']['installed']==False and not q['round2']['definitionGates']]
    assert len(ids)==68 and not(set(ids)&(blocked|play))
    held=[n for n in ids if ready[n]['waitsForFront']==['event-enemies']]
    assert len(held)==35
    project=repo/'probe'
    project.mkdir()
    (project/'manifest.json').write_text(json.dumps({'quests':[defs[n] for n in held]},ensure_ascii=False),encoding='utf-8')
    text=(repo/'tests/Reimagined.Quests.Checks/Program.cs').read_text(encoding='utf-8-sig')
    suite=text.split('Check("e25d_rules_ready_event_enemy_quests_load_and_walk_to_report"',1)[1]
    commands=suite.split('            switch (st.Type)',1)[1].split('            var now',1)[0]
    prefix="""using Reimagined.Runs;
using System.Text.Json;
var catalog=QuestCatalog.Load(args[0]); var rules=new QuestRules(catalog);
foreach (var q in catalog.Quests.Values) {
    var log=new ClientQuestLog(); rules.Accept(log,q,7); var path=new List<int>();
    for(int attempt=0; attempt<40 && log.Active[q.Id].Seq!=255; attempt++){
        var st=q.Step(log.Active[q.Id].Seq)!; path.Add(st.Seq);
        var before=JsonSerializer.Serialize(log.Active[q.Id]);
        switch(st.Type)"""
    suffix="""
        if (before==JsonSerializer.Serialize(log.Active[q.Id])) break;
    }
    var seq=log.Active[q.Id].Seq;
    Console.WriteLine("READY "+JsonSerializer.Serialize(new { id=q.Id, path, stop=seq, type=q.Step(seq)?.Type, k1=q.Steps.Where(QuestRules.IsK1Step).Select(s=>s.Seq) }));
}
"""
    (project/'Program.cs').write_text(prefix+commands+suffix,encoding='utf-8')
    csproj=project/'Check.csproj'
    csproj.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
    config=project/'NuGet.Config'
    config.write_text('<configuration><packageSources><clear /></packageSources></configuration>')
    sdk=ROOT/'work/engine_route/dotnet/dotnet.exe'
    env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(project/'cli'),NUGET_PACKAGES=str(project/'nuget'),DOTNET_NOLOGO='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',MSBUILDDISABLENODEREUSE='1')
    run([sdk,'restore',csproj,'--configfile',config,'-p:NuGetAudit=false','--disable-build-servers'],repo,env)
    o=run([sdk,'run','--project',csproj,'--no-restore','--disable-build-servers','-p:UseSharedCompilation=false','--',project/'manifest.json'],repo,env)
    replay={r['id']:r for r in [json.loads(s[6:]) for s in o.splitlines() if s.startswith('READY ')]}
    assert set(replay)==set(held)
    reviewed=[]
    for q in status:
        n=q['id']
        if n not in ids: continue
        groups=ready[n].get('eventEnemyGroups',[])
        detail=dict(waitsForFront=ready[n]['waitsForFront'],generatedGateCount=len(defs[n]['gates']),
                    enemyGroups=[dict(seq=g['seq'],kind=g['kind'],nativeMembers=len(g['members']),
                         membersWithCoordinates=sum(isinstance(m.get('placement'),dict) or bool(m.get('position')) for m in g['members'])) for g in groups])
        if n in replay:
            detail['rulesReplay']=replay[n]
        reviewed.append(dict(id=n,**detail))
    out=dict(base=run(G+['rev-parse','HEAD'],repo).strip(),schema='ARR generated data-ready review',quests=reviewed)
    (HERE/'ready-evidence.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(len(ids),len(replay),sum(r['stop']==255 for r in replay.values()),[(n,r['stop'],r['type']) for n,r in replay.items() if r['stop']!=255])
