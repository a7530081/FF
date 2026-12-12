"""Exercise any one package or all activities in new isolated trees."""
import argparse,json,subprocess,sys,tempfile,os
from pathlib import Path
here=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument("package",nargs="?")
args=parser.parse_args()
out=here/"local"
out.mkdir(exist_ok=True)
for pack in sorted(here.iterdir()):
    if args.package and pack.name!=args.package:continue
    patch=pack/"rules.patch"
    if not patch.is_file():continue
    folder=Path(tempfile.mkdtemp(prefix=pack.name+"-",dir=out))
    for cmd in (["git","init","-q"],["git","apply","--check",str(patch)],["git","apply",str(patch)]):
        subprocess.run(cmd,cwd=folder,check=True)
    env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(folder),str(here)]),PYTHONDONTWRITEBYTECODE="1",PYTHONUTF8="1")
    subprocess.run([sys.executable,"-B","-X","utf8",str(pack/"check.py")],cwd=folder,env=env,check=True)
