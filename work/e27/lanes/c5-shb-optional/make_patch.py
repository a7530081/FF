"""Write a create-only unified diff for every file under <stage>/data/original-client/quests/e27-shb-optional.
Usage: python -I -B -X utf8 make_patch.py <stage root> <patch file>"""
import sys
from pathlib import Path

stage, dst = Path(sys.argv[1]), Path(sys.argv[2])
base = stage / "data/original-client/quests/e27-shb-optional"
parts = []
for p in sorted(x for x in base.rglob("*") if x.is_file() and x.suffix in (".json", ".py")):
    rel = p.relative_to(stage).as_posix()
    text = p.read_bytes().decode("utf8").replace("\r\n", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    parts.append("diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n" % (rel, rel, rel, len(lines)))
    parts.append("".join("+" + l + "\n" for l in lines))
    if not text.endswith("\n"):
        parts.append("\\ No newline at end of file\n")
dst.write_bytes("".join(parts).encode("utf8"))
print(dst, len(parts) // 2, "files")
