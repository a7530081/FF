"""Writes kit-SCH.patch (new files only) from stage/. Run from anywhere: python -I -B -X utf8 make_patch.py"""
import hashlib, json
from pathlib import Path
lane = Path(__file__).resolve().parent
stage = lane / "stage"
out, manifest = [], {}
for p in sorted(x for x in stage.rglob("*") if x.is_file()):
    rel = p.relative_to(stage).as_posix()
    if "/bin/" in rel or "/obj/" in rel or "__pycache__" in rel: continue
    data = p.read_bytes().decode("utf-8").replace("\r\n", "\n")
    lines = data.split("\n")
    if lines and lines[-1] == "": lines = lines[:-1]; eof = True
    else: eof = False
    out.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n")
    out.append("".join("+" + l + "\n" for l in lines))
    if not eof: out.append("\\ No newline at end of file\n")
    manifest[rel] = hashlib.sha256(data.encode()).hexdigest()
(lane / "kit-SCH.patch").write_bytes("".join(out).encode("utf-8"))
(lane / "patch-manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
print(len(manifest), "files")
