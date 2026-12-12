"""Apply one data layer in a separate Git checkout; reject application to the shared main folder."""
import argparse
from pathlib import Path
import subprocess
here=Path(__file__).resolve().parent
cli=argparse.ArgumentParser()
cli.add_argument("checkout",type=Path)
cli.add_argument("cfc",type=int)
args=cli.parse_args()
root=args.checkout.resolve()
if not root.is_relative_to(here.parents[1]) or not (root/".git").is_dir():
    cli.error("use a private Git checkout in work/codex")
patch=here/f"cfc-{args.cfc}"/f"cfc-{args.cfc}.patch"
for extra in (["--check"],[]):
    subprocess.run(["git","-C",str(root),"apply",*extra,"--ignore-space-change","--whitespace=nowarn",str(patch)],check=True)
