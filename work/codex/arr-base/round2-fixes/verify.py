"""Generate portable tests from the reviewed inputs and replay the two stacks only in disposable copies."""
from pathlib import Path
import os,sys,json,tempfile,hashlib,subprocess,zipfile,io
if not __debug__:raise RuntimeError("assertions required")
F=Path(__file__).resolve().parent
A=F.parent
W=A.parent
ROOT=W.parents[1]
D=A/'round2-duties'
BASE='2e94889'
def read(p):return p.read_text(encoding="utf8")
def obj(p):return json.loads(read(p))
def sha(p):return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def pack(name,s):
    target="tests/ArrRound2/"+name
    lines=s.rstrip().splitlines()
    return f"diff --git a/{target} b/{target}\nnew file mode 100644\n--- /dev/null\n+++ b/{target}\n@@ -0,0 +1,{len(lines)} @@\n"+''.join("+"+x.rstrip()+"\n" for x in lines)
def run(cwd,*args):
    res=subprocess.run(args,cwd=cwd,env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(F)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if res.returncode:raise RuntimeError(res.stdout.decode('utf8','replace')[-1600:])
    return res.stdout
def apply(tree,p):
    for flags in (['--check'],[]):
        run(tree,'git','apply','--no-index',*flags,p)
def replay(tree,legacy):
    base=obj(A/'round2-handoff/verified.json')
    patches=[W/x['path'] for x in base['patches']]
    assert len(patches)==25
    if not legacy:patches[18:21]=[F/'bindings'/k for k in ('modern-6.patch','modern-8.patch','final-binding.patch')]
    preserve=['data/original-client/duties/index.json','data/original-client/spawns/encounters/1040.json','data/original-client/spawns/encounters/1041.json','data/original-client/quests/definitions-e25d.json']
    with zipfile.ZipFile(io.BytesIO(run(ROOT,'git','archive','--format=zip',BASE,'src/Reimagined.Runs','data/original-client/duties',*preserve[1:]))) as z:z.extractall(tree)
    (tree/'work/codex').mkdir(parents=True)
    before={k:sha(tree/k) for k in preserve}
    files=set(before)
    for p in patches:
        targets=[x[6:] for x in read(p).splitlines() if x.startswith("+++ b/")]
        assert targets and (legacy or not set(targets)&set(preserve))
        files.update(targets)
        apply(tree,p)
    if not legacy:assert all(sha(tree/k)==v for k,v in before.items())
    else:assert all(sha(tree/k)!=before[k] for k in preserve[1:3])
    contracts={}
    for p in sorted((tree/'data/original-client/duties/result-contracts').glob('*.json')):
        row=obj(p)
        assert row==obj(D/f'cfc-{p.stem}/result.json')
        contracts[p.stem]=row
    meta=dict(files={k:sha(tree/k) for k in sorted(files)},live=base['installedDutyIds'],contracts=contracts,legacy=legacy)
    cases=read(A/'round2-trials/verify.py').split('def cases(',1)[1].split('def test(',1)[0]
    code=read(F/'runner.py.in')+'\n'+read(D/'fixture.py').split('if __name__')[0]+'\ndef cases('+cases+'\nif __name__=="__main__":main()\n'
    patch=pack('check.py',code)+pack('expected.json',json.dumps(meta,indent=2))
    for name,p in [('replay',D/'replay/Program.cs'),('result-rule',D/'result-rule/Program.cs'),('definitions',W/'hw-base/01-definitions/LoadChecks.cs'),('bindings',D/'final-binding/Checks.cs' if legacy else F/'BindingChecks.cs.in')]:
        patch+=pack(name+'.cs.txt',read(p))
    test=tree/'checks.patch'
    test.write_bytes(patch.encode())
    if not legacy and (F/'offline-tests.patch').exists():assert read(F/'offline-tests.patch')==patch
    apply(tree,test)
    if '--static' in sys.argv:return
    result=json.loads(run(tree,sys.executable,'-B','-X','utf8',tree/'tests/ArrRound2/check.py',ROOT/'work/engine_route/dotnet/dotnet.exe'))
    if not legacy:(F/'offline-tests.patch').write_bytes(patch.encode())
    return dict(checks=result,patches=[dict(path=p.relative_to(W).as_posix(),sha256=sha(p)) for p in patches],protected=before if not legacy else [],files=len(files),testSha=sha(test))
if __name__=='__main__':
    report=dict(base=BASE,registered=False,live=False)
    for key in ('revised','historical'):
        with tempfile.TemporaryDirectory(dir=F) as tmp:
            report[key]=replay(Path(tmp),key=='historical')
            print(key,report[key] and report[key]['checks'],flush=True)
    if '--static' not in sys.argv:(F/'verified.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
