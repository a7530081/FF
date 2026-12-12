"""Lane helper: write a new-files-only unified diff of <stage>/ (data/... and tools/...) to 0001-e27-x-ew-3.patch. Usage: make_patch.py <stage dir>"""
import sys
from pathlib import Path
stage = Path(sys.argv[1])
out = []
for p in sorted(x for x in stage.rglob('*') if x.is_file()):
    raw = p.read_bytes()
    assert b'\r' not in raw and raw.endswith(b'\n') and not raw.startswith(b'\xef\xbb\xbf'), p
    lines = raw.decode('utf-8').split('\n')[:-1]
    path = p.relative_to(stage).as_posix()
    out.append('diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n' % (path, path, path, len(lines)))
    out.append(''.join('+' + l + '\n' for l in lines))
t = Path(__file__).resolve().parent / '0001-e27-x-ew-3.patch'
t.write_bytes(''.join(out).encode('utf-8'))
print(t, len(out) // 2, 'files')
