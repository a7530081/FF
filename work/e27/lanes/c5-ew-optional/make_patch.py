"""Build 0001-e27-ew-optional.patch (new files only) from <scratch>/data/... . Usage: make_patch.py <scratch dir> <out patch>"""
import os, sys
S, OUT = sys.argv[1], sys.argv[2]
base = os.path.join(S, 'data', 'original-client', 'quests', 'e27-ew-optional')
parts = []
for name in sorted(os.listdir(base)):
    rel = 'data/original-client/quests/e27-ew-optional/' + name
    data = open(os.path.join(base, name), 'rb').read().replace(b'\r\n', b'\n')
    assert data.endswith(b'\n')
    lines = data.split(b'\n')[:-1]
    hdr = ('diff --git a/%s b/%s\nnew file mode 100644\nindex 0000000..1111111\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n' % (rel, rel, rel, len(lines))).encode()
    parts.append(hdr + b''.join(b'+' + l + b'\n' for l in lines))
open(OUT, 'wb').write(b''.join(parts))
print(len(parts), 'files')
