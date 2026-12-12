"""Builds a git-apply patch of NEW files: python mkpatch.py <tree root> <out.patch> <relpath>..."""
import sys, os
root, out, rels = sys.argv[1], sys.argv[2], sys.argv[3:]
parts = []
for rel in rels:
    data = open(os.path.join(root, rel), encoding="utf-8").read()
    lines = data.split("\n")
    noeol = not data.endswith("\n")
    if not noeol: lines = lines[:-1]
    parts.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n")
    parts.append("".join("+" + l + "\n" for l in lines))
    if noeol: parts.append("\\ No newline at end of file\n")
open(out, "w", encoding="utf-8", newline="\n").write("".join(parts))
print(out, len(rels))
