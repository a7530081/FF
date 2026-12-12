"""Writes kit-AST.patch: a git unified diff that only creates the files under stage/ (repo-relative paths)."""
import os, subprocess, sys
LANE = os.path.dirname(os.path.abspath(__file__))
STAGE = os.path.join(LANE, "stage")
out = []
files = []
for d, _, fs in os.walk(STAGE):
    for f in fs: files.append(os.path.relpath(os.path.join(d, f), STAGE).replace(os.sep, "/"))
for rel in sorted(files):
    data = open(os.path.join(STAGE, rel), "rb").read()
    assert b"\r" not in data, rel + " has CR"
    text = data.decode("utf-8")
    lines = text.split("\n")
    if lines and lines[-1] == "": lines = lines[:-1]; eof_nl = True
    else: eof_nl = False
    blob = subprocess.run(["git", "hash-object", "--stdin"], input=data, capture_output=True, check=True).stdout.decode().strip()
    out.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\nindex 0000000..{blob[:7]}\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n")
    out.append("".join("+" + l + "\n" for l in lines))
    if not eof_nl: out.append("\\ No newline at end of file\n")
with open(os.path.join(LANE, "kit-AST.patch"), "w", encoding="utf-8", newline="\n") as f: f.write("".join(out))
print(len(files), "files")
for r in sorted(files): print(" ", r)
