"""Write a new-files-only unified diff of <stage>/data/original-client/quests/e27-side-thanalan/** (lane-local helper; no git writes).
Usage: python -I -B -X utf8 make_patch.py <stage> <out.patch>"""
import sys
from pathlib import Path
stage, target = Path(sys.argv[1]), Path(sys.argv[2])
REL = "data/original-client/quests/e27-side-thanalan"
out = []
files = sorted(p for p in (stage / REL).rglob("*") if p.is_file())
for p in files:
    raw = p.read_bytes()
    assert b"\r" not in raw and raw.endswith(b"\n") and not raw.startswith(b"\xef\xbb\xbf"), p
    lines = raw.decode("utf-8").split("\n")[:-1]
    path = "%s/%s" % (REL, p.relative_to(stage / REL).as_posix())
    out.append("diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n" % (path, path, path, len(lines)))
    out.append("".join("+" + l + "\n" for l in lines))
target.write_bytes("".join(out).encode("utf-8"))
print(target, len(files), "files")
