"""Compose the lane patch (new files only) from a stage dir written by build_xdef_shb_4.py.
Usage: make_patch.py <stage dir> <patch out>. LF line endings, UTF-8, every file ends with a newline."""
import sys
from pathlib import Path

stage = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2])
REL = "data/original-client/quests/e28-xdef-shb-4"
parts = []
for f in sorted((stage / REL).rglob("*"), key=lambda p: (p.suffix != ".json", str(p))):
    if f.is_dir() or "__pycache__" in f.parts:
        continue
    rel = f.relative_to(stage).as_posix()
    text = f.read_text(encoding="utf-8").replace("\r\n", "\n")
    if not text.endswith("\n"):
        text += "\n"
    lines = text.split("\n")[:-1]
    parts.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n"
                 + "".join("+" + ln + "\n" for ln in lines))
out.write_bytes("".join(parts).encode("utf-8"))
print(len(parts), "files", out)
