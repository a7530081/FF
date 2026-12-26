"""Replay all five independently authored stacks against one clean local checkout."""
from pathlib import Path
from collections import Counter, defaultdict
from tempfile import TemporaryDirectory
import json
import os
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CODEX = HERE.parent
ROOT = CODEX.parents[1]
TAGS = ('hw', 'sb', 'shb', 'ew', 'dt')

def command(cwd, args, env=None):
    result = subprocess.run(list(map(str,args)), cwd=cwd, env=env, capture_output=True)
    if result.returncode:
        raise RuntimeError((result.stdout+result.stderr).decode('utf8','replace')[-4500:])
    return result.stdout.decode('utf8').strip()

def git(cwd,*args):
    return command(cwd,['git','-c','safe.directory='+cwd.as_posix(),*args])

def read(path):
    return json.loads(path.read_bytes())

def write(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=1)+'\n',encoding='utf8')

def canonical(row):
    return json.dumps(row,sort_keys=True,ensure_ascii=False)

def main():
    base=git(ROOT,'rev-parse',(sys.argv[1] if len(sys.argv)>1 else 'origin/main')+'^{commit}')
    order=[('arr',CODEX/'arr-base/round2-duties/result-rule/result-rule.patch')]
    for tag in TAGS:
        directory=CODEX/(tag+'-base')
        for rel in re.findall(r'\]\(([^()]+\.patch)\)',(directory/'apply-order.md').read_text(encoding='utf8')):
            path=(directory/rel).resolve()
            assert directory in path.parents and path.exists()
            order.append((tag,path))
        extra=directory/'system-round2/system.patch'
        if extra.exists() and (tag,extra) not in order:order.append((tag,extra))
    counts=Counter(tag for tag,_ in order)
    assert list(counts.values())==[1,27,26,28,31,27]
    assert len(set(order))==len(order)
    with TemporaryDirectory(dir=HERE) as tmp:
        repo=Path(tmp)/'copy'
        git(ROOT,'clone','--quiet','--shared','--no-checkout',ROOT,repo)
        git(repo,'sparse-checkout','set','--no-cone','/src/','/data/original-client/quests/','/data/original-client/duties/')
        git(repo,'checkout','--detach',base)
        data=repo/'data/original-client'
        protected=[data/'duties/index.json',data/'quests/playable.json']
        before=[p.read_bytes() for p in protected]
        owners={}
        for tag,path in order:
            # Apply to the actual isolated tree; repeated names in different paths remain distinct.
            git(repo,'apply','--check','--index','--ignore-space-change',path)
            git(repo,'apply','--index','--ignore-space-change',path)
            for dest in re.findall(r'^\+\+\+ b/(.+)$',path.read_text(encoding='utf8'),re.M):
                assert dest not in owners,(dest,tag)
                owners[dest]=tag
        assert set(git(repo,'diff','--cached','--name-only',base).splitlines())==set(owners)
        assert before==[p.read_bytes() for p in protected]
        stage=repo/'replay'
        stage.mkdir()
        routes = []
        for tag in TAGS:
            for row in read(CODEX / f"{tag}-base/quest-status.json"):
                if row["group"] == "main":
                    routes.append(dict(tag=tag, id=row["id"], previous=row["previous"], join=row["join"]))
        write(stage / "routes.json", routes)
        post_ids = {row["id"] for row in read(CODEX / "arr-post/scope.json")["quests"]}
        fixture = read(data / "quests/playable.json")
        shipped_ids = {row["questId"] for row in fixture["quests"]}
        additions = [row for row in read(data / "quests/definitions-e25d.json")["quests"]
                     if row["questId"] in post_ids - shipped_ids]
        assert len(additions) == len(post_ids - shipped_ids) == 43
        for row in additions:
            write(stage / f"post-{row['questId']}.json", dict(quests=[row], aliases={}))
        fixture["quests"].extend(additions)
        fixture["count"] = len(fixture["quests"])
        write(stage / "post-registration-probe.json", fixture)
        write(stage / "post-ids.json", sorted(post_ids))
        versions=[]
        merged=[]
        native={}
        normalized=defaultdict(list)
        reused=defaultdict(list)
        for tag in TAGS:
            paths=[repo/p for p,owner in owners.items() if owner==tag and p.endswith('.json')]
            defs=[p for p in paths if p.parent==data/'quests/proposals']
            quests=[q for p in defs for q in read(p)['quests']]
            merged.extend(quests)
            index=[]
            contracts=[]
            for p in paths:
                if '-duties/' not in p.as_posix():continue
                obj=read(p)
                if 'duty' in obj:
                    cfc=obj['duty']['cfc']
                    output=p
                    if 'marker' in (obj.get('entrance') or {}) and obj['entrance']['marker'] is None:
                        # The production parser handles an absent marker as null. Preserve the raw evidence.
                        adapter=read(p)
                        del adapter['entrance']['marker']
                        output=stage/'duty-input'/tag/p.name
                        output.parent.mkdir(parents=True,exist_ok=True)
                        write(output,adapter)
                        normalized[tag].append(cfc)
                    index.append({'file':output.as_posix(),'original':p.as_posix(),'cfc':cfc})
                    reused[cfc].append(tag)
                    native.setdefault(cfc,[]).append((tag,canonical(obj)))
                elif 'clearSequence' in obj:
                    assert obj['registered'] is False
                    dest=stage/'contracts'/tag/str(obj['quest'])/str(obj['cfc'])
                    dest.mkdir(parents=True)
                    shutil.copyfile(p,dest/'contract.json')
                    contracts.append(dict(quest=obj['quest'],cfc=obj['cfc'],zone=obj['territory'],steps=obj['clearSequence'],dir=dest.relative_to(repo).as_posix()))
                else:raise ValueError(p)
            envelope=stage/tag
            envelope.mkdir()
            write(envelope/'index.json',{'duties':index})
            versions.append(dict(tag=tag,definitions=[p.relative_to(repo).as_posix() for p in defs],quests=len(quests),duties=len(index),contracts=contracts))
        assert len(merged)==len({r['questId'] for r in merged})==737
        write(stage/'merged.json',dict(quests=merged,aliases={}))
        write(stage/'versions.json',versions)
        ultima = stage / "ultima"
        (ultima / "contracts").mkdir(parents=True)
        original = read(data / "quests/definitions-e25d.json")["quests"]
        write(ultima / "quest.json", {"quests": [q for q in original if q["questId"] == 70058], "aliases": {}})
        folder = CODEX / "arr-base/round2-duties"
        patches = [folder / f"cfc-{n}/cfc-{n}.patch" for n in (16, 830)]
        patches.append(CODEX / "arr-post/duty-867/cfc-867.patch")
        index = []
        for n, patch in zip((16, 830, 867), patches):
            git(repo, "apply", "--check", "--index", "--ignore-space-change", patch)
            git(repo, "apply", "--index", "--ignore-space-change", patch)
            if n == 867:
                doc = read(repo / "work/codex/arr-post/duty-867/proposal/cfc-867.json")
            else:
                doc = read(data / f"duties/cfc-{n}.json")
                shutil.copyfile(data / f"duties/result-contracts/{n}.json", ultima / f"contracts/{n}.json")
            if isinstance(doc.get("entrance"), dict) and doc["entrance"].get("marker") is None:
                doc["entrance"].pop("marker", None)
            write(ultima / f"{n}.json", doc)
            index.append({"file": f"{n}.json"})
        write(ultima / "index.json", {"duties": index})
        shutil.copyfile(CODEX / "arr-post/three-instances/UltimaStages.cs", stage / "UltimaStages.cs")
        arrProbes=[]
        for cfc in sorted(reused):
            folder=CODEX/f'arr-base/round2-duties/cfc-{cfc}'
            patch=folder/f'cfc-{cfc}.patch'
            if not patch.is_file():continue
            git(repo,'apply','--check','--index','--ignore-space-change',patch)
            git(repo,'apply','--index','--ignore-space-change',patch)
            arrFile=data/f'duties/result-contracts/{cfc}.json'
            contract=read(arrFile)
            source=data/f'duties/cfc-{cfc}.json'
            d=read(source)['duty']
            assert d['territoryType']==contract['territory'] and not contract['clearSequence']
            scope=stage/'arr-probe'/str(cfc)
            scope.mkdir(parents=True)
            shutil.copyfile(arrFile,scope/'contract.json')
            arrProbes.append(dict(cfc=cfc,quest=contract['quest'],zone=contract['territory'],steps=contract['clearSequence'],dir=scope.relative_to(repo).as_posix()))
        write(stage/'arr-probes.json',arrProbes)
        shutil.copyfile(HERE/'Checks.cs',stage/'Program.cs')
        proj=stage/'Check.csproj'
        proj.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><Nullable>enable</Nullable><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        cfg=stage/'offline.config'
        cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/'work/engine_route/dotnet/dotnet.exe'
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(stage/'cli'),NUGET_PACKAGES=str(stage/'nuget'),DOTNET_NOLOGO='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',MSBUILDDISABLENODEREUSE='1')
        command(repo,[sdk,'restore',proj,'--configfile',cfg,'--disable-build-servers','-p:NuGetAudit=false'],env)
        command(repo,[sdk,'run','--project',proj,'--no-restore','--disable-build-servers','-p:UseSharedCompilation=false','--',repo],env)
        results=read(stage/'results.json')
        results.update(arrComparisons=arrProbes,removedExplicitNullEntranceMarkers=normalized,base=base,patchCounts=counts,totalPatches=len(order),distinctTargets=len(owners),crossExpansionDutyFiles={k:dict(versions=v,nativeFilesIdentical=len({blob for tag,blob in native[k]})==1) for k,v in reused.items() if len(v)>1},order=[p.relative_to(CODEX).as_posix() for tag,p in order],protectedCatalogsUnchanged=True)
        assert before==[p.read_bytes() for p in protected]
        write(HERE/'verification.json',results)
        print(base,len(order),len(owners),results['crossExpansionDutyFiles'])
if __name__=='__main__':main()
