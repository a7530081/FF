import sys
from pathlib import Path
stage = Path(__file__).resolve().parent / "stage"
out = []
for f in sorted(p for p in stage.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
    rel = f.relative_to(stage).as_posix()
    data = f.read_bytes()
    assert b"\r" not in data and data.endswith(b"\n"), rel
    lines = data.decode("utf-8").split("\n")[:-1]
    out.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n")
    out.append("".join("+" + l + "\n" for l in lines))
(Path(__file__).resolve().parent / "enc-arr-d1.patch").write_bytes("".join(out).encode("utf-8"))
