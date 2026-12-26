"""Replay through B4 in a fresh, local-only private checkout, then run the two offline suites."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ARR=HERE.parent
ROOT=ARR.parents[2]
B2=ARR/'quest-battle-coverage'
B3=ARR/'15-duty-coverage'


def run(args, cwd, env=None):
    p=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True)
    if p.returncode:
        raise RuntimeError((p.stdout+p.stderr).decode('utf8',errors='replace')[-1800:])
    return p.stdout.decode('utf8',errors='replace')


def paths(patch):
    return [line.split(' b/',1)[1] for line in patch.read_text(encoding='utf8').splitlines() if line.startswith('diff --git')]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',required=True)
    parser.add_argument('--label',required=True)
    args=parser.parse_args()
    if not re.fullmatch('[a-zA-Z0-9_-]+',args.label):
        parser.error('invalid private clone label')
    py=[sys.executable,'-B','-X','utf8']
    run(py+[B2/'prepare.py',args.label,'--base',args.base],HERE)
    tree=B2/('verify-'+args.label)
    # Include the unchanged source of the duty generator before the B3 patch.
    run(['git','sparse-checkout','add','/work/lane-duty/tools/build_duties.py'],tree)
    patches=[(B2/'apply-07e.py',B2/'07e-battle-results.patch'),(B3/'apply-15.py',B3/'15-duty-coverage.patch'),
             (HERE/'apply-16.py',HERE/'16-eobj-placement.patch')]
    hashes={}
    for apply,patch in patches:
        run(py+[apply,'--root',tree],tree)
        run(['git','add','--',*paths(patch)],tree)
        hashes[patch.name]=hashlib.sha256(patch.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    if not (tree/'docs/MASTER-SPEC-V3.1.md').is_file():
        raise ValueError('missing test root marker')
    out=tree/'checks-b4'
    out.mkdir()
    cfg=out/'NuGet.Config'
    cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
    env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(out/'cli'),NUGET_PACKAGES=str(out/'packages'),PYTHONUTF8='1',
             REIMAGINED_QUESTS_TMP=str(out/'lane-events/quests'),DOTNET_CLI_TELEMETRY_OPTOUT='1',
             DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',MSBUILDDISABLENODEREUSE='1')
    sdk=ROOT/'work/engine_route/dotnet/dotnet.exe'
    run([sdk,'build','tests/Reimagined.Quests.Checks','--configfile',cfg,'--artifacts-path',out/'art',
         '-c','Release','-m:1','--disable-build-servers','-p:UseSharedCompilation=false'],tree,env)
    quest=run([sdk,out/'art/bin/Reimagined.Quests.Checks/release/Reimagined.Quests.Checks.dll'],tree,env).strip().splitlines()[-1]
    event=run(py+[tree/'work/original-client-run/test_event_flow.py'],tree,env).strip().splitlines()[-1]
    route=json.loads(run(py+[ARR/'08-eobj/recount.py',tree],tree,env))['after']
    matrix=json.loads(run(py+[HERE/'audit.py',tree],tree,env))
    if matrix!=json.loads((HERE/'quests.json').read_bytes()):
        raise ValueError('changed objective inputs require review')
    expected=json.loads((ARR/'11-instance-duty/route.json').read_bytes())['after']
    if route!=expected or quest!='QUEST CHECKS 55/55' or event!='67 passed, 0 failed':
        raise ValueError((quest,event,route))
    result=dict(base=run(['git','rev-parse','HEAD'],tree).strip(),patches=hashes,
                quests=quest,event_flow=event,objectQuests=len(matrix),route=route)
    (HERE/'verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    main()
