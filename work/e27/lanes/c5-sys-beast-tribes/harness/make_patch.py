"""Lane tool (not in the patch): stage/ -> c5-sys-beast-tribes-0001.patch (new files only, plain `git apply`)."""
from pathlib import Path

LANE = Path(__file__).resolve().parents[1]
STAGE = LANE / "stage"
FILES = ["data/original-client/e27-sys-beast-tribes/build_beast_tribes.py",
         "data/original-client/e27-sys-beast-tribes/beast-tribes.json",
         "data/original-client/e27-sys-beast-tribes/check_beast_tribes.py",
         "data/original-client/e27-sys-beast-tribes/register.json",
         "src/Reimagined.OriginalFront/E27/BeastTribeHost.cs",
         "work/original-client-run/e27_beast_tribes_front.py",
         "work/original-client-run/e27_beast_tribes_replay.json",
         "work/original-client-run/e27_beast_tribes_test.py"]
out = []
for rel in FILES:
    text = (STAGE / rel).read_bytes().decode("utf-8")
    lines = text.split("\n")
    tail_nl = text.endswith("\n")
    if tail_nl:
        lines = lines[:-1]
    out.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n")
    out.append("".join("+" + l + "\n" for l in lines))
    if not tail_nl:
        out.append("\\ No newline at end of file\n")
patch = LANE / "c5-sys-beast-tribes-0001.patch"
patch.write_bytes("".join(out).encode("utf-8"))
print("wrote", patch, len(FILES), "files")
