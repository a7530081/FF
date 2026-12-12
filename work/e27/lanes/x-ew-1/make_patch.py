"""Lane x-ew-1 helper: regenerate the lane data into a scratch dir and write a new-files-only unified diff (no git writes).
Usage: python -I -B -X utf8 make_patch.py <repo root> <scratch dir>"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT, SCR = Path(sys.argv[1]), Path(sys.argv[2])
REL = 'data/original-client/quests/e27-x-ew-1'
assert ROOT.resolve() not in [SCR.resolve(), *SCR.resolve().parents], 'scratch dir must be outside the repo'
if SCR.exists():
    shutil.rmtree(SCR)
subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'build_xew1.py'), str(ROOT), str(SCR)], check=True)
dst = SCR / REL
for n in ('build_xew1.py', 'check_xew1.py'):
    shutil.copyfile(HERE / n, dst / n)
for n in ('inventory.md', 'territories.md'):
    shutil.move(str(SCR / n), str(dst / n))
out = []
for p in sorted(dst.iterdir()):
    raw = p.read_bytes()
    assert b'\r' not in raw and raw.endswith(b'\n') and not raw.startswith(b'\xef\xbb\xbf'), p
    lines = raw.decode('utf-8').split('\n')[:-1]
    path = '%s/%s' % (REL, p.name)
    out.append('diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n' % (path, path, path, len(lines)))
    out.append(''.join('+' + l + '\n' for l in lines))
target = HERE / 'x-ew-1.patch'
target.write_bytes(''.join(out).encode('utf-8'))
print(target, len(out) // 2, 'files')
