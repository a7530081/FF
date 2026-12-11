"""Replay the eight patch targets with both Git line-ending settings on the staged prerequisites."""
from pathlib import Path
from tempfile import mkdtemp
import hashlib, json, subprocess, sys

layer=Path(__file__).resolve().parent
source=Path(sys.argv[1]).resolve()
if not source.is_relative_to(layer) or not (source/'.git').is_dir():
    raise ValueError('pass the private prepared clone with prerequisites staged and 10c in the worktree')
patch=layer/'10c-legacy-names.patch'
paths=[s.split(' b/',1)[1] for s in patch.read_text(encoding='utf8').splitlines() if s.startswith('diff --git a/')]
def git(root,*args):
    return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.PIPE)
def lf(data):return data.replace(b'\r\n',b'\n')
results={}
for mode in ('false','true'):
    clone=Path(mkdtemp(prefix='local-eol-'+mode+'-',dir=layer))
    git(clone,'init','--quiet')
    git(clone,'config','core.autocrlf',mode)
    for rel in paths:
        dest=clone/rel
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_bytes(git(source,'show',':'+rel))
    git(clone,'add','--',*paths)
    git(clone,'checkout-index','--force','--',*paths)
    log=subprocess.check_output([sys.executable,'-B',str(layer/'apply-10c.py'),'--root',str(clone)])
    expected={p:lf((source/p).read_bytes()) for p in paths}
    assert all(lf((clone/p).read_bytes())==b for p,b in expected.items())
    results[mode]={'paths':len(paths),'normalized_target_match':True,'replay':json.loads(log)}
(layer/'eol-replay.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
print('two settings,',len(paths),'expected targets each')
