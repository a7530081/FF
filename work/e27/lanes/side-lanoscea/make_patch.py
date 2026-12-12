"""Write a new-files-only unified diff of stage/<REL>/** (lane-local helper; no git writes). Normalises stage files to LF + trailing newline first."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
REL = 'data/original-client/quests/e27-side-lanoscea'
base = HERE / 'stage' / REL
out = []
for p in sorted(base.rglob('*')):
    if not p.is_file() or '__pycache__' in p.parts:
        continue
    raw = p.read_bytes()
    if raw.startswith(b'\xef\xbb\xbf'):
        raw = raw[3:]
    raw = raw.replace(b'\r\n', b'\n')
    if not raw.endswith(b'\n'):
        raw += b'\n'
    p.write_bytes(raw)
    assert b'\r' not in raw, p
    lines = raw.decode('utf-8').split('\n')[:-1]
    path = '%s/%s' % (REL, p.relative_to(base).as_posix())
    out.append('diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n' % (path, path, path, len(lines)))
    out.append(''.join('+' + l + '\n' for l in lines))
target = HERE / 'side-lanoscea.patch'
target.write_bytes(''.join(out).encode('utf-8'))
print(target, len(out) // 2, 'files')
