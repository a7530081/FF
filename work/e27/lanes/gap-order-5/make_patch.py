"""make_patch.py --stage DIR --out FILE : unified new-file diff (LF, trailing newline) of every file under DIR/data/..., for plain 'git apply'."""
import sys, os, argparse
ap = argparse.ArgumentParser(); ap.add_argument('--stage', required=True); ap.add_argument('--out', required=True); a = ap.parse_args()
parts = []
for dp, dn, fn in os.walk(a.stage):
    dn.sort()
    for f in sorted(fn):
        full = os.path.join(dp, f); rel = os.path.relpath(full, a.stage).replace(os.sep, '/')
        txt = open(full, encoding='utf-8', newline='').read().replace('\r\n', '\n')
        if not txt.endswith('\n'): txt += '\n'
        lines = txt.split('\n')[:-1]
        parts.append('diff --git a/%s b/%s\nnew file mode 100644\nindex 0000000..1111111\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n%s\n' % (rel, rel, rel, len(lines), '\n'.join('+' + l for l in lines)))
parts.sort(key=lambda p: p.split('\n')[0])
open(a.out, 'w', encoding='utf-8', newline='\n').write(''.join(parts))
print(len(parts), 'files')
