import shutil
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
local = here / "isolated"
local.mkdir(exist_ok=True)
subprocess.run([sys.executable, "-X", "utf8", "-B", str(here/"extract.py")], check=True)
# git apply outside a working tree uses the current directory as patch root.
import tempfile
with tempfile.TemporaryDirectory(dir=local) as tmp:
    subprocess.run(["git","-c","core.autocrlf=false","init","-q"],cwd=tmp,check=True)
    subprocess.run(["git","apply",str(here/"rules.patch")],cwd=tmp,check=True)
    shutil.copyfile(Path(tmp)/"saucer.py",local/"saucer.py")
shutil.copyfile(here/"check.py",local/"check.py")
subprocess.run([sys.executable,"-B",str(local/"check.py")],cwd=local,check=True)
