"""Lane c5-ew-jobs helper: regenerate the lane data into a scratch dir and write a new-files-only unified diff (no git writes).
Usage: python -I -B -X utf8 make_patch.py <repo root> <scratch dir>"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT, SCR = Path(sys.argv[1]), Path(sys.argv[2])
assert ROOT.resolve() not in [SCR.resolve(), *SCR.resolve().parents], 'scratch dir must be outside the repo'
if SCR.exists():
    shutil.rmtree(SCR)
subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'build_ew_jobs.py'), str(ROOT), str(SCR)], check=True)
q = SCR / 'data/original-client/quests/e27-ew-jobs'
for n in ('build_ew_jobs.py', 'check_ew_jobs.py'):
    shutil.copyfile(HERE / n, q / n)
out = []
for base in (q, SCR / 'data/original-client/e27-ew-abilities'):
    for p in sorted(base.iterdir()):
        raw = p.read_bytes()
        assert b'\r' not in raw and raw.endswith(b'\n') and not raw.startswith(b'\xef\xbb\xbf'), p
        lines = raw.decode('utf-8').split('\n')[:-1]
        path = p.relative_to(SCR).as_posix()
        out.append('diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n' % (path, path, path, len(lines)))
        out.append(''.join('+' + l + '\n' for l in lines))
target = HERE / 'c5-ew-jobs.patch'
target.write_bytes(''.join(out).encode('utf-8'))
print(target, len(out) // 2, 'files')
