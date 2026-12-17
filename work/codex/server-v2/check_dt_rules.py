"""Check DT proof dependencies against HEAD and compile just the rules in a disposable directory."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

root = Path(__file__).resolve().parents[3]
base = root / 'work/codex'
packs = ['lab-objects', 'escort-bridge', 'object-routes', 'multi-talk', 'fixed-meals', '70909-bindings']
parts = {k: json.loads((base / 'dt-base' / k / 'verified.json').read_bytes())['patches'] for k in packs}
stack = list(dict.fromkeys(p for group in parts.values() for p in group))
paths = set()
for part in stack:
    file = (base / part).resolve()
    if not file.is_relative_to(base) or file.suffix != '.patch':
        raise ValueError(part)
    targets = re.findall(r'^diff --git a/(\S+) b/(\S+)', file.read_text(encoding='utf-8-sig'), re.M)
    if not targets or any(a != b or not a.startswith('src/Reimagined.Runs/') for a, b in targets):
        raise ValueError('Unexpected patch scope ' + part)
    paths.update(b for a, b in targets)
for name, group in parts.items():
    if [p for p in stack if p in group] != group:
        raise ValueError('Patch order ' + name)

output=root/'work/e27/suite/results'
output.mkdir(exist_ok=True,parents=True)
ref=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
with tempfile.TemporaryDirectory(dir=output) as d:
    temp=Path(d)
    objects=temp/'objects'
    objects.mkdir()
    env=dict(os.environ,GIT_INDEX_FILE=str(temp/'staged'),GIT_OBJECT_DIRECTORY=str(objects),
             GIT_ALTERNATE_OBJECT_DIRECTORIES=str(root/'.git/objects'))
    def git(*cmd):
        return subprocess.run(['git',*cmd],cwd=root,env=env,capture_output=True)
    git('read-tree',ref).check_returncode()
    for i,part in enumerate(stack):
        args=['apply','--whitespace=nowarn','--cached']
        path=str(base/part)
        trial=git(*args,'--check',path)
        if trial.returncode:
            if git(*args,'--check','--reverse',path).returncode==0:
                print('present',part)
                continue
            raise SystemExit(f'{i+1}/{len(stack)} {part}: '+trial.stderr.decode(errors='replace')[:320])
        git(*args,path).check_returncode()
    print('Checked',len(stack),'patches',len(paths),'targets',ref,flush=True)
    project='src/Reimagined.Runs/'
    changed=set(git('diff','--cached','--name-only',ref).stdout.decode().splitlines())
    if not changed.issubset(paths):raise ValueError('Unexpected staged files')
    sources = git('ls-files', project)
    sources.check_returncode()
    git('checkout-index', '--prefix=' + temp.as_posix() + '/', *sources.stdout.decode().splitlines()).check_returncode()
    subprocess.run([root/'work/engine_route/dotnet/dotnet.exe','build',temp/project/'Reimagined.Runs.csproj',
                    '--source',root/'work/engine_route/nuget','--disable-build-servers','-p:NuGetAudit=false',
                    '-p:UseSharedCompilation=false','-v:q'],cwd=temp,check=True)
