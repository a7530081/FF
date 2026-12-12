"""Builds leve-0001.patch (new files only) from stage/ as a git-apply-able unified diff. Run from anywhere."""
import difflib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REL = 'data/original-client/e27-leve'
out = []
for f in sorted((HERE / 'stage' / REL).iterdir()):
    if f.name.endswith('.pyc') or f.is_dir():
        continue
    data = f.read_bytes().decode('utf8')
    assert '\r' not in data and data.endswith('\n'), f.name
    lines = data.split('\n')[:-1]
    p = '%s/%s' % (REL, f.name)
    out.append('diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n' % (p, p, p, len(lines)))
    out.append(''.join('+' + l + '\n' for l in lines))
(HERE / 'leve-0001.patch').write_bytes(''.join(out).encode('utf8'))
print('ok')
