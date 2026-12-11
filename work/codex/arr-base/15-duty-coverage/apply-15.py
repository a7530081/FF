"""Apply only the 15 layer to a clean private clone with the validated rules stack staged."""
import argparse, hashlib, json, subprocess
from pathlib import Path

here=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root',type=Path,required=True)
args=parser.parse_args()
r=args.root.resolve()
if not r.is_relative_to(here.parents[1]) or not (r/'.git').is_dir():
    parser.error('pass an independent clone inside work/codex')
def git(*cmd,check=True):
    return subprocess.run(['git','-C',str(r),*cmd],capture_output=True,check=check)
if git('diff','--quiet',check=False).returncode:
    parser.error('stage prerequisite changes first in the private clone')
patch=here/'15-duty-coverage.patch'
paths=[s.split(' b/',1)[1] for s in patch.read_text(encoding='utf8').splitlines() if s.startswith('diff --git a/')]
def only_crlf(b):
    return b'\r\n' in b and b.count(b'\r\n')==b.count(b'\n') and b'\r' not in b.replace(b'\r\n',b'')
prior={p:(r/p).read_bytes() if (r/p).is_file() else None for p in paths}
if prior['data/original-client/duties/cfc-1.json'] is not None:
    parser.error('CFC1 data already exists in the target')
flags=['--whitespace=error']
if git('apply','--check',*flags,str(patch),check=False).returncode:
    flags.append('--ignore-whitespace')
git('apply','--check',*flags,str(patch))
git('apply',*flags,str(patch))
for p,old in prior.items():
    f=r/p;data=f.read_bytes()
    if old is not None and old.startswith(b'\xef\xbb\xbf')!=data.startswith(b'\xef\xbb\xbf'):
        raise ValueError('BOM changed: '+p)
    if only_crlf(old or (r/'data/original-client/duties/cfc-4.json').read_bytes()):
        fixed=data.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
        if fixed!=data:f.write_bytes(fixed)
print(json.dumps({'patch':hashlib.sha256(patch.read_bytes()).hexdigest(),'paths':paths,'flags':flags}))
