"""Rebuild and apply each independent patch outside the project tree, using native fixture rows."""
import importlib.util,json,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError("operation was accepted")
if len(sys.argv)>1:
    selected=(ROOT.parent/sys.argv[1]).resolve()
    if selected.parent!=ROOT.parent or not selected.name.startswith("solo-round"):
        raise ValueError("unknown package directory")
    ROOT=selected
for path in sorted(ROOT.glob("*/sample.json")):
    directory=path.parent
    name=directory.name
    source=(directory/(name+".py")).read_text("utf8").splitlines()
    target=f"proposals/systems/{name}.py"
    patch=directory/(name+".patch")
    patch.write_text(f"diff --git a/{target} b/{target}\nnew file mode 100644\n--- /dev/null\n+++ b/{target}\n@@ -0,0 +1,{len(source)} @@\n"+"".join("+"+s+"\n" for s in source),encoding="utf8",newline="\n")
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        subprocess.run(["git","apply","--no-index",patch],cwd=tmp,env=os.environ|{"GIT_CEILING_DIRECTORIES":str(ROOT)},check=True)
        spec=importlib.util.spec_from_file_location(name,Path(tmp)/target)
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        rows=json.loads(path.read_bytes())["examples"]
        scope=dict(mod=module,r=rows[0],rows=rows,reject=reject,directory=directory)
        exec(compile((directory/"checks.py").read_bytes(),str(directory/"checks.py"),"exec"),scope)
        print(name,"PASS")
