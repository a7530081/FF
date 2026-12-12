"""Builds kit-RDM.patch (new files only) from the lane's stage/ tree after regenerating the kit data. Run from anywhere:
python -I -B -X utf8 make_patch.py <repo-root>"""
import os, sys, subprocess, shutil, hashlib
root = os.path.abspath(sys.argv[1]); lane = os.path.join(root, "work/e27/lanes/kit-RDM"); stage = os.path.join(lane, "stage")
kit = os.path.join(stage, "data/jobs/e28-kits/RDM")
shutil.rmtree(kit, ignore_errors=True)
subprocess.check_call([sys.executable, "-I", "-B", "-X", "utf8", os.path.join(lane, "build_rdm_kit.py"), root, kit])
shutil.copyfile(os.path.join(lane, "build_rdm_kit.py"), os.path.join(kit, "build_rdm_kit.py"))
files = []
for d, _, fs in os.walk(stage):
    for f in fs:
        p = os.path.join(d, f); files.append(os.path.relpath(p, stage).replace(os.sep, "/"))
files.sort()
out = []
for rel in files:
    data = open(os.path.join(stage, rel), "rb").read().replace(b"\r\n", b"\n")
    if os.path.exists(os.path.join(root, rel)): sys.exit("exists in the main tree: " + rel)
    text = data.decode("utf-8"); lines = text.split("\n")
    if lines[-1] == "": lines.pop()
    else: sys.exit("no final newline: " + rel)
    h = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    out.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\nindex 0000000..{h[:7]}\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n" + "\n".join("+" + l for l in lines) + "\n")
open(os.path.join(lane, "kit-RDM.patch"), "wb").write("".join(out).encode("utf-8"))
print(len(files), "files", [f for f in files])
