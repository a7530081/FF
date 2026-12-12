"""Builds blk-exp-route.patch (new files only) from stage/. Run from anywhere."""
from pathlib import Path
L = Path(__file__).resolve().parent
FILES = ["data/original-client/progression/e27-blk-exp-route/exp-route.json",
         "tools/e27-blk-exp-route/check_exp_route.py"]
out = []
for f in FILES:
    t = (L / "stage" / f).read_bytes().decode("utf8")
    assert "\r" not in t and t.endswith("\n"), f
    lines = t.split("\n")[:-1]
    out.append("diff --git a/%s b/%s\nnew file mode 100644\nindex 0000000..0000000\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n" % (f, f, f, len(lines)))
    out.append("".join("+" + x + "\n" for x in lines))
(L / "blk-exp-route.patch").write_bytes("".join(out).encode("utf8"))
print("ok", [(L / "stage" / f).stat().st_size for f in FILES])
