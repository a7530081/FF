"""Write a new-files-only unified diff (git apply format) from a scratch tree. Usage: make_patch.py <scratch root> <patch out> <relpath>..."""
import sys
from pathlib import Path
root, out, rels = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
files = []
for rel in rels:
    p = root / rel
    files += sorted(x for x in p.rglob("*") if x.is_file()) if p.is_dir() else [p]
chunks = []
for f in files:
    rel = f.relative_to(root).as_posix()
    text = f.read_bytes().decode("utf-8").replace("\r\n", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
        tail = ""
    else:
        tail = "\n\\ No newline at end of file"
    body = "\n".join("+" + l for l in lines)
    chunks.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n{body}{tail}\n")
out.write_bytes("".join(chunks).encode("utf-8"))
print(len(files), "files ->", out)
