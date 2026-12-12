"""Write xter-shb.patch (new files only, LF) from stage/. Run: python -I -B -X utf8 make_patch.py"""
from pathlib import Path
HERE = Path(__file__).resolve().parent
stage = HERE / "stage"
files = sorted(p for p in stage.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
out = []
for p in files:
    raw = p.read_bytes()
    assert b"\r" not in raw and raw.endswith(b"\n") and not raw.startswith(b"\xef\xbb\xbf"), p
    lines = raw.decode("utf-8").split("\n")[:-1]
    path = p.relative_to(stage).as_posix()
    out.append("diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n" % (path, path, path, len(lines)))
    out.append("".join("+" + l + "\n" for l in lines))
(HERE / "xter-shb.patch").write_bytes("".join(out).encode("utf-8"))
print(len(files), "files")
