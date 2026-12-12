"""Builds the kit-WAR patch (NEW files only, LF, git-apply-able) from the generator output plus stage-src.
Usage: python -I -B -X utf8 make_patch.py <repo root> <scratch dir> <patch file>
Steps: run build_kit_war.py into <scratch>/pstage, add stage-src/**, add the generator as tools/job_audit/build_e28_kit_war.py, then diff-format."""
import os, shutil, subprocess, sys, hashlib
from pathlib import Path
root, scratch, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3])
here = Path(__file__).resolve().parent
st = scratch / 'pstage'
if st.exists(): shutil.rmtree(st)
subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(here / 'build_kit_war.py'), str(root), str(st)], check=True)
shutil.copytree(here / 'stage-src', st, dirs_exist_ok=True)
(st / 'tools/job_audit').mkdir(parents=True, exist_ok=True)
shutil.copy(here / 'build_kit_war.py', st / 'tools/job_audit/build_e28_kit_war.py')
parts = []
for dp, dn, fn in os.walk(st):
    dn[:] = sorted(d for d in dn if d not in ('__pycache__', 'bin', 'obj'))
    for f in sorted(fn):
        p = Path(dp) / f; rel = p.relative_to(st).as_posix(); b = p.read_bytes()
        assert b'\r' not in b and b.endswith(b'\n'), rel
        lines = b.decode('utf-8').split('\n')[:-1]
        h = hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()[:7]
        parts.append('diff --git a/%s b/%s\nnew file mode 100644\nindex 0000000..%s\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n%s\n' % (rel, rel, h, rel, len(lines), '\n'.join('+' + l for l in lines)))
parts.sort(key=lambda s: s.split('\n', 1)[0])
out.write_bytes(''.join(parts).encode('utf-8'))
print('files', len(parts), 'bytes', out.stat().st_size)
