"""Write a new-files-only unified diff for data/original-client/duties/e27-shb (lane-local helper; no git writes).
Run: python -I -B -X utf8 make_patch.py --stage <dir holding the built cfc-*.json + register.json>
The checker and test are taken from src/ next to this file.
"""
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
REL = "data/original-client/duties/e27-shb"
ap = argparse.ArgumentParser()
ap.add_argument("--stage", required=True)
a = ap.parse_args()
files = sorted(p for p in Path(a.stage).iterdir() if p.is_file() and p.suffix == ".json")
files += sorted((HERE / "src").glob("*.py"))
out = []
for p in files:
    raw = p.read_bytes()
    assert b"\r" not in raw and raw.endswith(b"\n") and not raw.startswith(b"\xef\xbb\xbf"), p
    lines = raw.decode("utf-8").split("\n")[:-1]
    path = "%s/%s" % (REL, p.name)
    out.append("diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n" % (path, path, path, len(lines)))
    out.append("".join("+" + l + "\n" for l in lines))
target = HERE / "c5-shb-duties.patch"
target.write_bytes("".join(out).encode("utf-8"))
print(target, len(files), "files")
