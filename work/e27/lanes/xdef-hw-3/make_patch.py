"""Compose the lane patch (new files only, LF, UTF-8) from two stage roots.
Usage: make_patch.py <patch out> <root> [<root> ...]   (every file under data/original-client/quests/e28-xdef-hw-3 and tools/original-client/quests/e28_xdef_hw_3)"""
import sys
from pathlib import Path

out = Path(sys.argv[1])
roots = [Path(a).resolve() for a in sys.argv[2:]]
subs = ["data/original-client/quests/e28-xdef-hw-3", "tools/original-client/quests/e28_xdef_hw_3"]
files = {}
for r in roots:
    for sdir in subs:
        for f in (r / sdir).rglob("*"):
            if f.is_dir() or "__pycache__" in f.parts or f.suffix == ".pyc":
                continue
            files[f.relative_to(r).as_posix()] = f
parts = []
for rel in sorted(files):
    text = files[rel].read_bytes().decode("utf-8").replace("\r\n", "\n")
    if not text.endswith("\n"):
        text += "\n"
    lines = text.split("\n")[:-1]
    parts.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n" + "".join("+" + ln + "\n" for ln in lines))
out.write_bytes("".join(parts).encode("utf-8"))
print(len(parts), "files", out)
