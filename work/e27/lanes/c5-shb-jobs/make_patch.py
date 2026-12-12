"""Build the lane patch: python -I -B -X utf8 make_patch.py <repo root> <scratch dir>
Runs build_c5_shb_jobs.py into <scratch>/stage, copies the two checkers, turns the stage into a unified diff of NEW files (LF) through a scratch git repo,
writes work/e27/lanes/c5-shb-jobs/c5-shb-jobs-0001.patch and runs `git apply --check` at the repo root (writes nothing)."""
import os
import shutil
import subprocess
import sys

root, scratch = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
lane = os.path.join(root, 'work', 'e27', 'lanes', 'c5-shb-jobs')
stage = os.path.join(scratch, 'stage')
shutil.rmtree(stage, ignore_errors=True)
subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', os.path.join(lane, 'build_c5_shb_jobs.py'), root, stage], check=True)
for src, dst in (('check_shb_jobs.py', 'data/original-client/quests/e27-shb-jobs'), ('check_shb_abilities.py', 'data/original-client/e27-shb-abilities')):
    with open(os.path.join(lane, src), 'rb') as f:
        b = f.read().replace(b'\r\n', b'\n')
    with open(os.path.join(stage, dst, src), 'wb') as f:
        f.write(b)
repo = os.path.join(scratch, 'gitrepo')
import stat
shutil.rmtree(repo, onerror=lambda f, p, e: (os.chmod(p, stat.S_IWRITE), f(p)) if os.path.exists(p) else None)
os.makedirs(repo)
g = lambda *a: subprocess.run(['git', '-C', repo, '-c', 'core.autocrlf=false', '-c', 'core.safecrlf=false'] + list(a), check=True, capture_output=True, encoding='utf-8')
g('init', '-q')
subprocess.run(['git', '-C', repo, '-c', 'user.name=x', '-c', 'user.email=x@x', 'commit', '-q', '--allow-empty', '-m', 'empty'], check=True)
for top in ('data',):
    shutil.copytree(os.path.join(stage, top), os.path.join(repo, top))
g('add', '-A')
out = g('diff', '--cached', '--binary', '--full-index').stdout
pp = os.path.join(lane, 'c5-shb-jobs-0001.patch')
with open(pp, 'w', encoding='utf-8', newline='\n') as f:
    f.write(out)
print('patch bytes', len(out.encode('utf-8')), 'files', out.count('\ndiff --git') + 1)
r = subprocess.run(['git', '-C', root, 'apply', '--check', pp], capture_output=True, encoding='utf-8')
print('git apply --check rc', r.returncode, r.stderr.strip()[:500])
print('HEAD', subprocess.run(['git', '-C', root, 'rev-parse', 'HEAD'], capture_output=True, encoding='utf-8').stdout.strip())
