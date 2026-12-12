"""Builds doh-LTW.patch (new files only, LF) from work/e27/lanes/doh-LTW/stage. Run: venv python -I -B -X utf8 make_patch.py"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE = HERE / "stage"
out = []
for f in sorted(p for p in STAGE.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
    rel = f.relative_to(STAGE).as_posix()
    text = f.read_bytes().decode("utf-8")
    assert "\r" not in text, rel
    if not text.endswith("\n"):
        text += "\n"
    lines = text.split("\n")[:-1]
    out.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\nindex 0000000..0000000\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n")
    out.append("".join("+" + l + "\n" for l in lines))
(HERE / "doh-LTW.patch").write_bytes("".join(out).encode("utf-8"))
print("files", len([1 for f in STAGE.rglob('*') if f.is_file()]))
