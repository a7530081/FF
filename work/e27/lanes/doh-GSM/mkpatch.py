"""Build one 'git apply'-able patch of NEW files from stage/ (LF, trailing newline). Usage: mkpatch.py <stage> <out.patch>"""
import sys
from pathlib import Path
st = Path(sys.argv[1]); out = []
for f in sorted(p for p in st.rglob("*") if p.is_file()):
    rel = f.relative_to(st).as_posix()
    data = f.read_bytes().decode("utf8")
    assert "\r" not in data and data.endswith("\n"), rel
    lines = data.split("\n")[:-1]
    out.append("diff --git a/%s b/%s\nnew file mode 100644\nindex 0000000..0000000\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n" % (rel, rel, rel, len(lines)) + "".join("+" + l + "\n" for l in lines))
Path(sys.argv[2]).write_bytes("".join(out).encode("utf8"))
print(len(out), "files")
