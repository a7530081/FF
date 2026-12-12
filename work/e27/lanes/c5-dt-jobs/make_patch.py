"""Write the new-files-only unified diff c5-dt-jobs.patch (lane-local helper; no git writes).
Usage: python -I -B -X utf8 make_patch.py --stage <dir holding data/original-client/...>   (checker + test come from src/ next to this file)"""
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument('--stage', required=True)
stage = Path(ap.parse_args().stage)
files = [(p, p.relative_to(stage).as_posix()) for p in sorted((stage / 'data').rglob('*.json'))]
files += [(HERE / 'src' / n, 'tools/original-client/quests/e27_dt_jobs/' + n) for n in ('check.py', 'test_check.py')]
out = []
for p, path in files:
    raw = p.read_bytes()
    assert b'\r' not in raw and raw.endswith(b'\n') and not raw.startswith(b'\xef\xbb\xbf'), p
    lines = raw.decode('utf-8').split('\n')[:-1]
    out.append('diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n' % (path, path, path, len(lines)))
    out.append(''.join('+' + l + '\n' for l in lines))
t = HERE / 'c5-dt-jobs.patch'
t.write_bytes(''.join(out).encode('utf-8'))
print(t, len(files), 'files')
