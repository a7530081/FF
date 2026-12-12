"""Write side-north.patch: new-file diffs (plain `git apply`) for every file of a staged lane tree.
Usage: python -I -B -X utf8 make_patch.py <stage root containing data/original-client/quests/e27-side-north> <out patch>
Only new files under data/original-client/quests/e27-side-north/ are allowed; anything else aborts."""
import sys
from pathlib import Path
root, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
base = root / "data/original-client/quests/e27-side-north"
chunks = []
for f in sorted(p for p in base.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"):
    rel = f.relative_to(root).as_posix()
    assert rel.startswith("data/original-client/quests/e27-side-north/"), rel
    text = f.read_bytes().decode("utf8")
    assert "\r" not in text, rel
    assert text.endswith("\n"), rel
    lines = text.split("\n")[:-1]
    chunks.append("diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n%s\n" % (rel, rel, rel, len(lines), "\n".join("+" + l for l in lines)))
out.write_bytes("".join(chunks).encode("utf8"))
print(len(chunks), "files", out)
