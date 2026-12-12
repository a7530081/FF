"""Builds kit-MCH.patch (NEW files only) from work/e27/lanes/kit-MCH/stage + the generated data. Usage: make_patch.py <repo-root>
The patch is plain `git apply` input: every file is `new file mode 100644`, LF line endings, trailing newline."""
import subprocess, sys, tempfile, shutil
from pathlib import Path

root = Path(sys.argv[1]).resolve()
lane = root / "work/e27/lanes/kit-MCH"
work = Path(tempfile.mkdtemp(prefix="kit-mch-stage-"))
subprocess.check_call([sys.executable, "-I", "-B", "-X", "utf8", str(lane / "build_mch_kit.py"), str(root), str(work)])
for src in (lane / "stage").rglob("*"):
    if src.is_file():
        dst = work / src.relative_to(lane / "stage"); dst.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(src, dst)
shutil.copyfile(lane / "build_mch_kit.py", work / "tools/e28/build_mch_kit.py") if (work / "tools/e28").exists() else None
out = []
for f in sorted(p for p in work.rglob("*") if p.is_file()):
    rel = f.relative_to(work).as_posix()
    data = f.read_bytes()
    assert b"\r" not in data and data.endswith(b"\n"), rel
    lines = data.decode("utf-8").split("\n")[:-1]
    out.append("diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n" % (rel, rel, rel, len(lines)) +
               "".join("+" + l + "\n" for l in lines))
(lane / "kit-MCH.patch").write_bytes("".join(out).encode("utf-8"))
print("files", len(out), "->", lane / "kit-MCH.patch")
shutil.rmtree(work, ignore_errors=True)
