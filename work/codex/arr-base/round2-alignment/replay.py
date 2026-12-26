import ast,hashlib,json,os,re,runpy,subprocess,sys,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
arr=here.parent
repo=arr.parents[2]
replay=runpy.run_path(str(arr/'07-quest-battle/entry-supplement/prepare.py'))
git=replay['git']
base='c7c326c'
before=git(repo,'rev-parse',base+'^').decode().strip()
script=ast.parse(git(repo,'show',base+':work/e26/apply_stack.py'))
stack=next(ast.literal_eval(n.value) for n in script.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='STACK')
assert len(stack)==15
tree=Path(tempfile.mkdtemp(prefix='verify-',dir=here))
git(repo,'clone','--local','--shared','--no-checkout',repo,tree)
files=sorted({f for s in stack for f in replay['paths'](arr/s)})
git(tree,'sparse-checkout','set','--no-cone','--stdin',stdin=('\n'.join(['/'+f for f in files]+['/src/','/tests/','/config/','/data/','/work/original-client-run/','/work/e15/premerge-scenes/','/docs/MASTER-SPEC-V3.1.md'])+'\n').encode())
git(tree,'checkout','--detach',before)
layers=[]
for s in stack:
    paths=replay['paths'](arr/s)
    layers.append(replay['apply'](tree,arr/s,paths))
    git(tree,'add','--',*paths)
delta=git(tree,'diff','--cached','--name-only',base,'--',*files).decode().splitlines()
assert not delta,delta
git(tree,'checkout','--detach',base)
env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/'cli'),NUGET_PACKAGES=str(tree/'packages'),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',MSBUILDDISABLENODEREUSE='1',REIMAGINED_QUESTS_TMP=str(tree/'lane-events/quests'),REIMAGINED_DUTY_TMP=str(tree/'duty'))
cfg=tree/'NuGet.Config'
cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
sdk=repo/'work/engine_route/dotnet/dotnet.exe'
for rel in replay['FIXTURES']:
    src=repo/rel
    dst=tree/rel
    dst.parent.mkdir(parents=True,exist_ok=True)
    dst.write_bytes(src.read_bytes())
tests={}
def run(args):
    proc=subprocess.run(list(map(str,args)),env=env,cwd=tree,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    text=proc.stdout.decode('utf8','replace')
    if proc.returncode:raise RuntimeError(text[-2500:])
    return text.strip().splitlines()[-1]
for name in ('Duty','Quests'):
    proj=tree/f'tests/Reimagined.{name}.Checks'
    run([sdk,'restore',proj,'--configfile',cfg,'--disable-build-servers','-p:NuGetAudit=false'])
    tests[name]=run([sdk,'run','--project',proj,'--no-restore','--disable-build-servers','-p:UseSharedCompilation=false'])
for name in ('test_event_flow.py','test_duty_flow.py','test_quest_battle_result.py'):
    tests[name]=run([sys.executable,'-B','-X','utf8',tree/'work/original-client-run'/name])
result=dict(base=git(tree,'rev-parse','HEAD').decode().strip(),parent=before,layers=layers,identicalPaths=files,differences=delta,tests=tests)
(here/'verified.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(tests)
