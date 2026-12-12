"""Write the new-files-only patch blk-npcs-shb.patch from stage/ (lane-local; no git writes). Run: python -I -B -X utf8 make_patch.py"""
from pathlib import Path
import sys, glob
HERE = Path(__file__).resolve().parent; stage = HERE / "stage"
files = sorted(p for p in stage.rglob("*") if p.is_file())
name = "blk-npcs-shb.patch"
if "--no-overlap" in sys.argv:   # drop every path another lane's stage/ also contains (same relative path)
    mine = {p.relative_to(stage).as_posix() for p in files}
    taken = {p.replace("\\", "/").split("/stage/", 1)[1] for p in glob.glob(str(HERE.parent / "*/stage/data/**/*.json"), recursive=True) if "/blk-npcs-shb/" not in p.replace("\\", "/")}
    drop = sorted(mine & taken); print("dropped", drop)
    files = [p for p in files if p.relative_to(stage).as_posix() not in drop]
    name = "blk-npcs-shb-no-overlap.patch"
out = []
for p in files:
    raw = p.read_bytes()
    assert b"\r" not in raw and raw.endswith(b"\n") and not raw.startswith(b"\xef\xbb\xbf"), p
    lines = raw.decode("utf-8").split("\n")[:-1]
    path = p.relative_to(stage).as_posix()
    out.append("diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n" % (path, path, path, len(lines)))
    out.append("".join("+" + l + "\n" for l in lines))
(HERE / name).write_bytes("".join(out).encode("utf-8"))
print(len(files), "files")
