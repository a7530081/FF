"""Run after applying all 25 proposals. Copy source before compiling; no package sources."""
import hashlib, json, os, re, runpy, shutil, subprocess, sys, tempfile
from pathlib import Path
if not __debug__:raise RuntimeError("assertions required")
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def verify_pairs(name,lines,expected):
    stage=r'\d+ steps' if name=='replay' else r'raw stages \d+'
    matches=[re.fullmatch(r'(\d+) Q(\d+) '+stage+r' PASS',line) for line in lines]
    if not all(matches) or sorted((int(m[1]),int(m[2])) for m in matches)!=expected:
        raise ValueError((name,lines,expected))
    return len(matches)

def check(tree,sdk):
    meta=read(HERE/'expected.json')
    for name,digest in meta["files"].items():
        assert sha(ROOT/name)==digest,name
    for folder in ['src/Reimagined.Runs','data/original-client/duties','tools/quest-trials']:
        shutil.copytree(ROOT/folder,tree/folder,ignore=shutil.ignore_patterns("obj","bin","__pycache__"))
    base=tree/'data/original-client'
    q=base/'quests'
    q.mkdir()
    for name in ('definitions-e25d.json','proposals/hw-300-definitions.json'):
        p=q/name
        p.parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT/p.relative_to(tree),p)
    duties=base/'duties'
    index=read(duties/'index.json')
    live=[r['cfc'] for r in index['duties']]
    assert sorted(live)==meta['live']
    for n,expected in meta['contracts'].items():
        data=read(duties/f'cfc-{n}.json')
        row=read(duties/f'result-contracts/{n}.json')
        assert row==expected and row['registered'] is False and row['finalDeathBinding'] is None
        assert int(n)==data['duty']['cfc']==row['cfc'] and row['territory']==data['duty']['territoryType']
        assert int(n) not in live and bool(row['clearSequence'])==(int(n) not in (59,60,61))
        if int(n) in (27,32,72,77,79,84):
            assert data['layout']['source'].startswith("scenes/lgb/") and ".." not in data["layout"]["source"]
    # The 17 deferred duties plus the subsequently reviewed CFC 66 return contract.
    assert len(meta["contracts"])==17
    assert {p.stem for p in (duties/'result-contracts').glob('*.json')}==set(meta['contracts'])|{'66'}
    assert 66 in live and read(duties/'result-contracts/66.json')['quest']==66726
    fixture(tree)
    checks={}
    trials=tree/'tools/quest-trials'
    for k,total in [('k2',2),('emote',13),('event_npc',3)]:
        rows=read(trials/(k+'.json'))
        assert len(rows)==total and all(r['enabled'] is False for r in rows)
        f=runpy.run_path(str(trials/(k+'.py')))['evaluate']
        for row in rows:cases(k,row,f)
        checks[k]=len(rows)
    if not meta['legacy']:
        for n in (6,8,57):
            row=read(trials/f'duty-candidates/{n}.json')
            assert row['enabled'] is False and row['registered'] is False
            assert all(x['status']=='OPEN' for x in row['candidates'])
            if n==57:assert sorted(x['base'] for x in row['candidates'])==[246,434] and not read(duties/'cfc-57.json')['bosses']
    cfg=tree/'offline.config'
    cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
    env={k:v for k,v in os.environ.items() if not k.startswith('OF_') and k.upper() not in ('RESTORESOURCES','RESTOREADDITIONALPROJECTSOURCES')}
    env.update(DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true',MSBuildEnableWorkloadResolver='false',DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/'cli'),NUGET_PACKAGES=str(tree/'nuget'),DOTNET_NOLOGO='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',DOTNET_CLI_TELEMETRY_OPTOUT='1')
    def probe(name,arg):
        sub=tree/name
        sub.mkdir()
        (sub/'Probe.csproj').write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        # Report failed offline probes as exit codes, without an unhandled .NET exception dialog.
        source=(HERE/(name+'.cs.txt')).read_text(encoding='utf-8-sig')
        imports,body=source.split('\n\n',1)
        assert all(line.startswith('using ') for line in imports.splitlines())
        (sub/'Program.cs').write_text(imports+'\ntry {\n'+body+
            '\n} catch (Exception ex) { Console.Error.WriteLine(ex); Environment.ExitCode=1; }\n',encoding='utf8')
        def invoke(*args, expected=0):
            r=subprocess.run([sdk,*args],cwd=sub,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            if r.returncode!=expected:
                raise RuntimeError((name,r.returncode,r.stdout.decode('utf8','replace')[-1400:]))
            return r.stdout.decode('utf8','replace').splitlines()
        invoke('restore','--configfile',cfg,'--disable-build-servers','-p:NuGetAudit=false')
        invoke('build','-c','Release','--no-restore','--disable-build-servers','-p:UseSharedCompilation=false')
        dll=sub/'bin/Release/net8.0/Probe.dll'
        lines=invoke(dll,arg)
        # A deliberately absent input must be contained by the wrapper, not swallowed or reported as a pass.
        bad=invoke(dll,sub/'missing-input',expected=1)
        assert bad and re.match(r'^System\.IO\.(?:FileNotFound|DirectoryNotFound)Exception:',bad[0]),bad
        assert any('Program.cs:line ' in line for line in bad),bad
        checks['handledFailures']=checks.get('handledFailures',0)+1
        return lines
    expected_pairs=sorted([(int(n),row['quest']) for n,row in meta['contracts'].items()]+[(66,66726)])
    for name in ('replay','result-rule'):
        lines=probe(name,tree)
        checks[name]=verify_pairs(name,lines,expected_pairs)
        # Guard against counting a duplicate as coverage for a missing pair.
        try:
            verify_pairs(name,lines[:-1]+lines[:1],expected_pairs)
        except ValueError:
            checks['duplicatesRejected']=checks.get('duplicatesRejected',0)+1
        else:
            raise AssertionError(name+' accepted a duplicate')
    definitions=probe('definitions',q/'proposals/hw-300-definitions.json')
    assert len(definitions)==1 and re.fullmatch(r'HW DEFINITIONS 94/94, [1-9]\d* steps',definitions[0]),definitions
    checks['definitions']=94
    tmp=tree/'synthetic'
    new=tmp/'data/original-client/duties'
    shutil.copytree(duties,new)
    encounter=Path("spawns/encounters/1042.json")
    (new.parent/encounter).parent.mkdir(parents=True)
    shutil.copyfile(ROOT/"data/original-client"/encounter,new.parent/encounter)
    for n in (6,8,11,57):index['duties'].append(dict(cfc=n,file=f'cfc-{n}.json'))
    (new/'index.json').write_text(json.dumps(index),encoding='utf8')
    shutil.copyfile(tree/'fixture-native.json',tmp/'selected-native.json')
    lines=probe('bindings',tmp)
    if meta['legacy']:assert sum('exactly once' in x for x in lines)==4
    else:assert lines[-1]=='6/8/57 blocked, 11 synthetic once PASS'
    checks['bindings']='legacy-only' if meta['legacy'] else lines[-1]
    return checks
def main():
    sdk=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'work/engine_route/dotnet/dotnet.exe'
    assert sdk.is_file()
    scratch=ROOT/"work/codex"
    if len(sys.argv)>2:
        scratch=Path(sys.argv[2]).resolve()
        if scratch.name!="tmp" or scratch.parent.parent!=(ROOT/"work/e27/suite/results").resolve():
            raise ValueError("Expected per-run suite scratch path")
    scratch.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        print(json.dumps(check(Path(tmp),sdk)))

"""Project per-duty native result contracts into a private QuestCatalog input."""
import json
from pathlib import Path
def fixture(root):
    records = [json.loads(p.read_bytes()) for p in (root/"data/original-client/duties/result-contracts").glob("*.json")]
    qids = {r["quest"] for r in records}
    defs = json.loads((root/"data/original-client/quests/definitions-e25d.json").read_bytes())
    selected = [q for q in defs["quests"] if q["questId"] in qids]
    assert {q["questId"] for q in selected} == qids
    (root/"fixture-native.json").write_text(json.dumps({"quests":selected,"aliases":{}},ensure_ascii=False),encoding="utf8")
    for q in selected:
        for s in q["steps"]:

            matched = [r["cfc"] for r in records if r["quest"]==q["questId"] and s["seq"] in r["clearSequence"]]
            if matched: s["type"] = "instance-entry"
            if s["type"] != "instance-entry": continue
            if len(matched)>1: raise ValueError("ambiguous result")
            s["dutyClearCfcId"] = matched[0] if matched else 0
    out=root/"fixture.json"
    out.write_text(json.dumps({"quests":selected,"aliases":{}},ensure_ascii=False),encoding="utf8")

def cases(key, r, f):
    event={'quest':r['quest'],'seq':r['seq']}
    if key=='k2':
        for t in r['targets']:
            event.update(actor=t['actor'],bits={},variables={})
            assert f(r,event) is None
            event['variables'][t['counter']]=t['minimum']
            assert f(r,event) is None
            r['enabled']=True
            assert f(r,event) is False
            event['variables'][t['counter']]-=1
            assert f(r,event) is None
            for bit in (False,True):
                event['bits'][str(t['belowRequiresBitFalse'])]=bit
                assert f(r,event) is (not bit)
            assert f(r,dict(event,seq=-2)) is None
            r['enabled']=False
        return
    a = r['actor'] if key=='event_npc' else r['targets'][0]
    t = r.get('territory',140)
    entity=dict(base=a,instance=141,kind='ENpc',territory=t,level=r.get('level',0))
    event.update(territory=t,targetInstance=141,visibleInstances=[entity])
    if key=='emote':
        event['emote']=r['emotes'][0]
    def invoke(e):
        return f(r,e,set()) if key=='emote' else f(r,e)
    assert invoke(event) is None
    r['enabled']=True
    assert invoke(event)==a
    for changed in (dict(seq=-1),dict(quest=0),dict(territory=t+1),dict(targetInstance=142),
                    dict(visibleInstances=[]),dict(visibleInstances=[entity,entity]),dict(visibleInstances=[dict(entity,kind='BNpc')])):
        assert invoke(dict(event,**changed)) is None
    if key=='emote':
        assert invoke(dict(event,emote=0)) is None and f(r,event,{a}) is None
    else:
        assert invoke(dict(event,visibleInstances=[dict(entity,level=0)])) is None
    r['enabled']=False



if __name__=="__main__":main()
