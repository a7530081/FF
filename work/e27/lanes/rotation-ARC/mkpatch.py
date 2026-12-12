import os, sys
stage, out = sys.argv[1], sys.argv[2]
parts = []
for dirpath, _, files in os.walk(stage):
    for f in sorted(files):
        full = os.path.join(dirpath, f)
        rel = os.path.relpath(full, stage).replace(os.sep, "/")
        text = open(full, encoding="utf-8").read().replace("\r\n", "\n")
        lines = text.split("\n")
        if lines and lines[-1] == "": lines = lines[:-1]
        nl = text.endswith("\n")
        hunk = [f"diff --git a/{rel} b/{rel}", "new file mode 100644", "--- /dev/null", f"+++ b/{rel}", f"@@ -0,0 +1,{len(lines)} @@"]
        hunk += ["+" + l for l in lines]
        if not nl: hunk.append("\\ No newline at end of file")
        parts.append((rel, "\n".join(hunk) + "\n"))
parts.sort()
open(out, "w", encoding="utf-8", newline="\n").write("".join(p for _, p in parts))
print(out, [r for r, _ in parts])
