"""Builds 0001-e28-xdef-hw-2.patch (NEW files only, LF) in a private scratch git repo; the project repo is never touched.
--tools <dir holding tools/original-client/e28_xdef_hw_2>  --data <dir holding data/original-client/quests/e28-xdef-hw-2>  --work <scratch dir>  --out <patch>"""
import argparse
import shutil
import subprocess
from pathlib import Path

ap = argparse.ArgumentParser()
for k in ('tools', 'data', 'work', 'out'):
    ap.add_argument('--' + k, required=True)
a = ap.parse_args()
w = Path(a.work)
if w.exists():
    shutil.rmtree(w)
w.mkdir(parents=True)
for src, rel in ((Path(a.tools) / 'tools/original-client/e28_xdef_hw_2', 'tools/original-client/e28_xdef_hw_2'),
                 (Path(a.data) / 'data/original-client/quests/e28-xdef-hw-2', 'data/original-client/quests/e28-xdef-hw-2')):
    shutil.copytree(src, w / rel, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
for f in w.rglob('*'):
    if f.is_file():
        b = f.read_bytes()
        if b'\r\n' in b:
            f.write_bytes(b.replace(b'\r\n', b'\n'))
cfg = ['-c', 'core.autocrlf=false', '-c', 'core.safecrlf=false']
subprocess.run(['git', *cfg, 'init', '-q'], cwd=w, check=True)
subprocess.run(['git', *cfg, 'add', '-A'], cwd=w, check=True)
out = subprocess.run(['git', *cfg, 'diff', '--cached', '--binary', '--no-color'], cwd=w, check=True, capture_output=True).stdout
Path(a.out).write_bytes(out)
print('patch bytes', len(out), 'files', out.count(b'\ndiff --git') + 1)
