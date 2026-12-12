"""E26-fix helper: write argv[1] to argv[2] with CRLF line endings (optionally applying 'old=>new' replacements given after)."""
import sys
t = open(sys.argv[1], 'rb').read().decode('utf-8').replace('\r\n', '\n')
for r in sys.argv[3:]:
    old, new = r.split('=>', 1)
    assert t.count(old) == 1, r
    t = t.replace(old, new)
open(sys.argv[2], 'wb').write(t.replace('\n', '\r\n').encode('utf-8'))
