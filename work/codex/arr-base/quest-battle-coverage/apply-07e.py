"""Replay a verified B2 patch against the private prepared checkout."""
from pathlib import Path
import argparse
import subprocess
import tempfile
HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--root", type=Path, required=True)
tree = parser.parse_args().root.resolve(strict=True)
if not tree.is_relative_to(HERE.parents[1]) or not (tree/"b2-base.json").exists():
    parser.error("Use a prepared standalone B2 checkout")
patch = (HERE/"07e-battle-results.patch").read_bytes().replace(b"\r\n", b"\n")
paths = [x[6:].decode() for x in patch.splitlines() if x.startswith(b"+++ b/")]
assert len(paths) == 5 and all((tree/p).resolve().is_relative_to(tree) for p in paths)
with tempfile.TemporaryDirectory(dir=tree) as scratch:
    temp = Path(scratch)
    before = {}
    for rel in paths:
        before[rel] = (tree/rel).read_bytes()
        f = temp/rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(before[rel].replace(b"\r\n", b"\n"))
    for flags in (["--check"], []):
        subprocess.run(["git","-c","core.autocrlf=false","--git-dir="+str(tree/".git"),"--work-tree="+str(temp),"apply",*flags,"-"],cwd=temp,input=patch,check=True)
    for rel in paths:
        logical = (temp/rel).read_bytes()
        original = before[rel]
        crlf = b"\r\n" in original and original == original.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        (tree/rel).write_bytes(logical.replace(b"\n",b"\r\n") if crlf else logical)
