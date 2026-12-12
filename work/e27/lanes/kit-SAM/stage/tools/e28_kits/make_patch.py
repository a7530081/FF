"""Builds kit-SAM.patch (NEW files only) from the lane stage tree. usage: make_patch.py <stage dir> <patch out>"""
import os, sys
stage, out = sys.argv[1], sys.argv[2]
skip = {'scratch_build.sh', 'scratch_cycle.sh', 'make_patch.py'}
files = []
for d, _, fs in os.walk(stage):
    for f in fs:
        if f in skip or f.endswith('.pyc'): continue
        files.append(os.path.relpath(os.path.join(d, f), stage).replace('\\', '/'))
files.sort()
buf = []
for rel in files:
    data = open(os.path.join(stage, rel), 'rb').read().decode('utf8').replace('\r\n', '\n')
    lines = data.split('\n')
    if lines and lines[-1] == '': lines.pop(); eof = True
    else: eof = False
    buf.append('diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n' % (rel, rel, rel, len(lines)))
    for l in lines: buf.append('+' + l + '\n')
    if not eof: buf.append('\\ No newline at end of file\n')
open(out, 'w', encoding='utf8', newline='\n').write(''.join(buf))
print(len(files), 'files')
