"""Replay the supplied patrol probes against current Runs in a disposable tree. No live registration."""
import json
import os
import sys
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[4]
WORK = ROOT / 'work/codex'
SOURCE = WORK / 'hw-base/patrol-search'
BOOK = Path('data/original-client/quests')
SDK = ROOT / 'work/engine_route/dotnet/dotnet.exe'


def read(path):
    return json.loads(path.read_bytes())


def require(value, label):
    if not value:
        raise ValueError(label)


def project():
    evidence = read(SOURCE / 'verified.json')
    plans = {p['Id']: p for p in evidence['plans']}
    rows = {}
    for qid in [*range(67118, 67134), 67770, 67771]:
        part = 1 if qid < 67770 else 4
        q = read(ROOT / BOOK / f'e28-xdef-hw-{part}/{qid}.json')
        raw = read(ROOT / f'data/story/msq/quests/{qid}.json')
        req = q['requirements']
        previous = [v['id'] for v in raw['requirements']['previousQuests']]
        require(qid == q['questId'] == raw['id'] and req['previous'] == previous and
                req['previousJoin'] == 'all' and raw['requirements']['previousQuestJoin'] == 1, qid)
        if qid <= 67133:
            expected = {67126: [67118], 67133: [67125, 67132]}.get(qid, [qid - 1])
            require(previous == expected and q['level'] == 50, ('fork', qid))
        reward = q['items']['rewards']
        for key in ('gil', 'expFactor', 'items', 'optionalItems'):
            require(reward[key] == raw['rewards'][key], ('reward', qid, key))
        q['rewards'] = reward
        # Other rows are prerequisite fixtures only. Never dispatch their intermediate stages.
        if qid not in plans:
            q['steps'] = [s for s in q['steps'] if s['seq'] in (0, 255)]
        else:
            plan = plans[qid]
            require((plan['Level'], plan['Prior'], plan['Gil'], plan['Factor']) ==
                    (q['level'], previous, reward['gil'], reward['expFactor']), qid)
            require([(r['itemId'], r['count'], r['hq']) for r in reward['optionalItems']] ==
                    [(r['Id'], r['Count'], r['Hq']) for r in plan['Options']], 'choices')
            require([s['seq'] for s in q['steps']] == sorted({s['Stage'] for s in plan['Steps']}), 'stages')
            for s in q['steps']:
                steps = [v for v in plan['Steps'] if v['Stage'] == s['seq']]
                actors = [v['Actor']['Npc'] for v in steps]
                require(actors == [v['enpcBaseId'] for v in s['targetEnpc']] +
                        [v['eobjId'] for v in s['targetEobj']], (qid, 'actors'))
                if s['targetEobj']:
                    listeners = [v for stage in raw['objectives']['sequences'] for v in stage['listeners']]
                    found = sorted((v['layoutInstanceId'], v['id'], slot)
                                   for slot,v in enumerate(listeners) if v['kind']=='BNpcBase')
                    projected = {(e['levelRow'], k['bnpcBaseId']) for k in s['kills']
                                 for e in k['placement']['levelRows']}
                    missing = {(level, base) for level,base,slot in found} - projected
                    require(missing == ({(6185519,5538),(6200475,5539)} if qid == 67771 else set())
                            and projected | missing == {(a,b) for a,b,_ in found}, ('placements',qid))
                    expected = sorted((e['Level'], e['Base'], e['Slot'])
                                      for v in steps for e in v['Group']['Enemies'])
                    require(found == expected and len(set(found)) == len(found), (qid, 'groups', found, expected))
                    groups = evidence['placements'][str(qid)]['groups']
                    for obj, v, site in zip(s['targetEobj'], steps, groups, strict=True):
                        actor, group = v['Actor'], v['Group']
                        require((site['actor'], site['slot'], site['instance'], site['area'], site['flag']) ==
                                (actor['Npc'], actor['Slot'], actor['Level'], actor['Area'], group['Bit']) and
                                listeners[actor['Slot']]['id'] == obj['eobjId'], (qid, 'site'))
                        require(group['Limit'] == len(group['Enemies']) and
                                [r[:5] for r in site['enemies']] ==
                                [[r['Level'], r['Base'], r['Slot'], 'GetQuestUI8'+group['Field'], group['Limit']]
                                 for r in group['Enemies']], (qid, 'counter'))
                        obj['levelRow'] = actor['Level']
                    # The old probe checks complete groups via host receipts, never ordinary kill credit.
                    s['kills'] = []
                s['type'] = steps[0]['Kind']
        rows[qid] = q
    return evidence, list(rows.values())


def run():
    evidence, rows = project()
    with tempfile.TemporaryDirectory(prefix='patrol-') as tmp:
        tree = Path(tmp)
        env = {k:v for k,v in os.environ.items() if not k.startswith('OF_')}
        env.update(DOTNET_CLI_HOME=tmp, DOTNET_NOLOGO='1', DOTNET_CLI_TELEMETRY_OPTOUT='1',
                   DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='1', MSBuildEnableWorkloadResolver='false',
                   NuGetAudit='false', GIT_CEILING_DIRECTORIES=tmp)
        def invoke(*args):
            result = subprocess.run(args, cwd=tree, env=env, capture_output=True, timeout=300)
            if result.returncode:
                raise RuntimeError((result.stdout + result.stderr).decode('utf8', 'replace')[-2400:])
            return result.stdout
        runs = tree / 'src/Reimagined.Runs'
        for d in ['src/Reimagined.Runs', 'data/jobs', 'data/original-client/items']:
            shutil.copytree(ROOT / d, tree / d, ignore=shutil.ignore_patterns('obj','bin','.git','__pycache__'))
        (tree / BOOK).mkdir(exist_ok=True)
        for p in [BOOK / 'quest-exp.json', Path('data/original-client/charamake-tc.json')]:
            shutil.copyfile(ROOT / p, tree / p)
        (tree / BOOK / 'complete.json').write_text(json.dumps(dict(quests=rows)), encoding='utf8')
        (tree / 'scoutroute.json').write_text(json.dumps(evidence['plans']), encoding='utf8')
        for ref in evidence['patches']:
            patch = (WORK / ref).resolve()
            require(patch.is_relative_to(WORK) and patch.suffix == '.patch', ref)
            invoke('git','apply','--no-index','--check',patch)
            invoke('git','apply','--no-index',patch)
        patrol = runs / 'ScoutRouteJourney.cs'
        text = patrol.read_text(encoding='utf8')
        require(text.count(' ScoutRoute(') == 2, 'lookup drift')
        patrol.write_text(text.replace(' ScoutRoute(', ' LookupPatrolRoute('), encoding='utf8')
        fixture = (WORK / 'ew-base/70284-service/BeforeChain.cs.in').read_text(encoding='utf8')
        fixture = fixture.replace('int prior,int level','int[] prior,int level').replace(
            'QRules().Catalog.Find(prior)==null','prior.Any(x=>QRules().Catalog.Find(x)==null)').replace(
            'log.Completed.Add(prior);','foreach(var id in prior)log.Completed.Add(id);')
        (runs / 'BeforeChain.cs').write_text(fixture, encoding='utf8')
        probe = tree / 'probe'
        probe.mkdir()
        text = (SOURCE / 'Probe.cs').read_text(encoding='utf8')
        require(text.count('var book=QuestCatalog.Load') == 1, 'missing error boundary')
        text = text.replace('var book=QuestCatalog.Load', 'try {\nvar book=QuestCatalog.Load', 1)
        branch = Path(__file__).with_name('PatrolBranches.cs.inc').read_text(encoding='utf8')
        anchor = 'foreach(var p in paths){'
        require(text.count(anchor) == 1, 'probe loop')
        text = text.replace('int n=0,checks=0,denied=0,paid=0;', 'int handoffs=0,n=0,checks=0,denied=0,paid=0;')
        text = text.replace('var before=(checks,denied,paid);','var before=(checks,denied,paid,handoffs);')
        text = text.replace('(checks,denied,paid)=before;', '(checks,denied,paid,handoffs)=before;')
        text = text.replace('new{checks,denied,paid,retries,routes=', 'new{checks,denied,paid,retries,handoffs,routes=')
        text = text.replace(anchor, branch + '\n' + anchor)
        anchor = '            Check(inv.Gil==balance+(end?path.Gil:0),"gil");'
        require(text.count(anchor) == 1, 'settlement')
        text = text.replace(anchor, anchor + """
            if(path.Id==67120){
                var next=svc.QuestAccept(Op(),67121,book.Find(67121)!.IssuerNpc);
                if(next.Accepted!=end || (!end && next.Reason!="prerequisite"))
                    throw new InvalidDataException($"67121 after {stage}: {next.Reason}");
                if(end)handoffs++;
            }""")
        text += '\n} catch(Exception e) { Console.Error.WriteLine(e); Environment.ExitCode=1; }\n'
        (probe / 'Program.cs').write_text(text, encoding='utf8')
        (probe / 'probe.csproj').write_text("""<Project Sdk="Microsoft.NET.Sdk">
          <PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup>
          <ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup>
        </Project>""", encoding='utf8')
        (tree / 'offline.config').write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        invoke(SDK, 'restore','probe','--configfile','offline.config','--disable-build-servers')
        invoke(SDK, 'build','probe','--disable-build-servers','--no-restore','-p:UseSharedCompilation=false')
        result = json.loads(invoke(SDK,probe/'bin/Debug/net8.0/probe.dll').splitlines()[-1])
        for k in ('checks','denied','paid','routes'):
            require(result[k] == evidence['result'][k], result)
        require(result['handoffs'] == 30, result)
        print('PASS both branch orders with synthetic tails, 30 patrol handoffs to 67121')
        print('PASS isolated patrol, synthetic prerequisites and receipts', result)


if __name__ == '__main__':
    if sys.argv[1:] == ['--check']:
        project()
        print('PASS 16 HW fork prerequisites, 2 patrol plans and 12 listener placements')
    elif not sys.argv[1:]:
        run()
    else:
        raise SystemExit('expected --check or no arguments')
