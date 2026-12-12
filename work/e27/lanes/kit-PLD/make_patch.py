"""Turns a stage tree (built by build_hwjobs.py + the stage-src checkers) into one 'git apply'-able patch of NEW files only.
Usage: python -I -B -X utf8 make_patch.py <stage dir> <patch file>"""
import hashlib
import os
import sys
from pathlib import Path

stage, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
parts = []
for dp, dn, fn in os.walk(stage):
    dn[:] = sorted(d for d in dn if d != '__pycache__')
    for f in sorted(fn):
        p = Path(dp) / f
        rel = p.relative_to(stage).as_posix()
        b = p.read_bytes()
        assert b'\r' not in b and b.endswith(b'\n'), rel
        text = b.decode('utf-8')
        lines = text.split('\n')[:-1]
        h = hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()[:7]
        parts.append('diff --git a/%s b/%s\nnew file mode 100644\nindex 0000000..%s\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n%s\n' % (
            rel, rel, h, rel, len(lines), '\n'.join('+' + l for l in lines)))
parts.sort(key=lambda s: s.split('\n', 1)[0])
out.write_bytes(''.join(parts).encode('utf-8'))
print('files', len(parts), 'bytes', out.stat().st_size)
