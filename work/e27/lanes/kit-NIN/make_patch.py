"""Write kit-NIN.patch (new files only) from stage/. Usage: python make_patch.py"""
import pathlib, subprocess
lane = pathlib.Path(__file__).resolve().parent
stage = lane / "stage"
out = []
for f in sorted(p for p in stage.rglob("*") if p.is_file()):
    rel = f.relative_to(stage).as_posix()
    data = f.read_bytes().replace(b"\r\n", b"\n")
    text = data.decode("utf-8")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]; eof = True
    else:
        eof = False
    out.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n")
    out.append("".join("+" + l + "\n" for l in lines))
    if not eof:
        out.append("\\ No newline at end of file\n")
(lane / "kit-NIN.patch").write_bytes("".join(out).encode("utf-8"))
print("files", sum(1 for p in stage.rglob('*') if p.is_file()))
