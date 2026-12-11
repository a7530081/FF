"""Independently replay all eight patch targets in fresh checkouts for both Git EOL settings."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
from tempfile import mkdtemp
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source',type=Path,required=True)
args=parser.parse_args()
p=Path(__file__).resolve().parent;s=args.source.resolve()
if not s.is_relative_to(p) or not (s/'.git').is_dir():parser.error('expected prepared private source clone')
patch=p/'15-duty-coverage.patch'
paths=[x.split(' b/',1)[1] for x in patch.read_text(encoding='utf8').splitlines() if x.startswith('diff --git a/')]
def run(*x):return subprocess.check_output(list(map(str,x)),stderr=subprocess.PIPE)
def lf(b):return b.replace(b'\r\n',b'\n')
out={}
for mode in ('false','true'):
 r=Path(mkdtemp(prefix='local-replay-'+mode+'-',dir=p))
 run('git','-C',r,'init','--quiet');run('git','-C',r,'config','core.autocrlf',mode)
 for name in [x for x in paths if not x.endswith('/cfc-1.json')]+['data/original-client/duties/cfc-4.json']:
  f=r/name;f.parent.mkdir(parents=True,exist_ok=True)
  f.write_bytes(run('git','-C',s,'show',':'+name))
 run('git','-C',r,'add','--','.');run('git','-C',r,'checkout-index','--force','--all')
 log=json.loads(run(sys.executable,'-X','utf8','-B',p/'apply-15.py','--root',r))
 assert all(lf((r/name).read_bytes())==lf((s/name).read_bytes()) for name in paths)
 out[mode]=dict(paths=len(paths),contentMatches=True,patch=log['patch'])
print(json.dumps(out,indent=2))
