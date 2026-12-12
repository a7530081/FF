"""Writes kit-VPR.patch (new files only, LF, no git writes). Usage: python -I -B -X utf8 make_patch.py <stage-with-generated-data>"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
stage = Path(sys.argv[1])
files = [(p, p.relative_to(stage).as_posix()) for p in sorted((stage / 'data/jobs/e28-kits/VPR').rglob('*')) if p.is_file()]
files += [(HERE / 'src/Reimagined.Combat/ViperRules.cs', 'src/Reimagined.Combat/ViperRules.cs'),
          (HERE / 'tests/Reimagined.VprKit.Checks/Program.cs', 'tests/Reimagined.VprKit.Checks/Program.cs'),
          (HERE / 'tests/Reimagined.VprKit.Checks/Reimagined.VprKit.Checks.csproj', 'tests/Reimagined.VprKit.Checks/Reimagined.VprKit.Checks.csproj'),
          (HERE / 'build_vpr.py', 'tools/e28-kits/vpr/build_vpr.py'), (HERE / 'apply_hooks.py', 'tools/e28-kits/vpr/apply_hooks.py')]
out = []
for p, path in files:
    raw = p.read_bytes()
    if raw.startswith(b'\xef\xbb\xbf'): raw = raw[3:]
    raw = raw.replace(b'\r\n', b'\n')
    if not raw.endswith(b'\n'): raw += b'\n'
    lines = raw.decode('utf-8').split('\n')[:-1]
    out.append('diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n' % (path, path, path, len(lines)))
    out.append(''.join('+' + l + '\n' for l in lines))
t = HERE / 'kit-VPR.patch'
t.write_bytes(''.join(out).encode('utf-8'))
print(t, len(files), 'files')
