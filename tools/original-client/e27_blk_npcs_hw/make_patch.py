"""Compose the lane patch (new files only) from a stage dir written by build_blk_npcs_hw.py.
Usage: make_patch.py <stage dir> <patch out>. LF line endings, UTF-8, every file ends with a newline."""
import sys
from pathlib import Path

stage = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2])
parts = []
roots = ["data/original-client/e27-blk-npcs-hw", "data/original-client/npcs", "tools/original-client/e27_blk_npcs_hw"]
files = []
for r in roots:
    for f in (stage / r).rglob("*"):
        if f.is_dir() or "__pycache__" in f.parts:
            continue
        files.append(f)
files.sort(key=lambda p: p.relative_to(stage).as_posix())
for f in files:
    rel = f.relative_to(stage).as_posix()
    text = f.read_bytes().decode("utf-8").replace("\r\n", "\n")
    if not text.endswith("\n"):
        text += "\n"
    lines = text.split("\n")[:-1]
    parts.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n"
                 + "".join("+" + ln + "\n" for ln in lines))
out.write_bytes("".join(parts).encode("utf-8"))
print(len(parts), "files", out)
