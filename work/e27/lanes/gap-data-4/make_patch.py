"""Write a new-files-only unified diff of stage2/<REL>/* (lane-local helper; no git writes)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REL = 'data/original-client/quests/e27-gap-data-4'
out = []
for p in sorted((HERE / 'stage2' / REL).iterdir()):
    if not p.is_file():
        continue
    raw = p.read_bytes()
    assert b'\r' not in raw and raw.endswith(b'\n') and not raw.startswith(b'\xef\xbb\xbf'), p
    lines = raw.decode('utf-8').split('\n')[:-1]
    path = '%s/%s' % (REL, p.name)
    out.append('diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n' % (path, path, path, len(lines)))
    out.append(''.join('+' + l + '\n' for l in lines))
target = HERE / 'gap-data-4.patch'
target.write_bytes(''.join(out).encode('utf-8'))
print(target, len(out) // 2, 'files')
