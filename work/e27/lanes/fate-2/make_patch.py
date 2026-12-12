"""Builds fate-2-0001.patch (new files only) from stage/. Run from the repo root."""
import os
L = "work/e27/lanes/fate-2"
FILES = ["data/original-client/e27-fate-2/fates.json", "data/original-client/e27-fate-2/register.json", "data/original-client/e27-fate-2/check_fate2.py"]
out = []
for f in FILES:
    t = open(os.path.join(L, "stage", f), "rb").read().decode("utf8")
    assert "\r" not in t and t.endswith("\n")
    lines = t.split("\n")[:-1]
    out.append("diff --git a/%s b/%s\nnew file mode 100644\nindex 0000000..0000000\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n" % (f, f, f, len(lines)))
    out.append("".join("+" + x + "\n" for x in lines))
open(os.path.join(L, "fate-2-0001.patch"), "wb").write("".join(out).encode("utf8"))
print("ok", [os.path.getsize(os.path.join(L, "stage", f)) for f in FILES])
