# kit-DRG: writes a git-apply patch that creates every file under <stage> (new files only; LF; each file must end with a newline).
# Usage: python make_patch.py <stage dir> <out.patch>
import sys
from pathlib import Path

stage = Path(sys.argv[1]).resolve()
out = []
for p in sorted(x for x in stage.rglob('*') if x.is_file() and '__pycache__' not in x.parts):
    rel = p.relative_to(stage).as_posix()
    text = p.read_bytes().decode('utf-8')
    if '\r' in text:
        raise SystemExit(f'{rel}: CR found, stage files must be LF')
    if not text.endswith('\n'):
        raise SystemExit(f'{rel}: no final newline')
    lines = text.split('\n')[:-1]
    out.append(f'diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n')
    out.append(''.join('+' + l + '\n' for l in lines))
Path(sys.argv[2]).write_bytes(''.join(out).encode('utf-8'))
print('files', sum(1 for x in out if x.startswith('diff --git')))
