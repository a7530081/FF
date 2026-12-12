"""Prepare geometry evidence for a fresh isolated checkout; only copy fixed, bounded data inputs."""
import json,shutil
from pathlib import Path
def copy_geometry(root,checkout):
    directory=root/"work/codex/arr-base/round2-duties"
    assert checkout.is_relative_to(directory/"local")
    names=set()
    for path in directory.glob("cfc-*/result.json"):
        r=json.loads(path.read_bytes())
        d=json.loads((directory/"local/rebuilt"/("cfc-%s.json"%r["cfc"])).read_bytes())["duty"]
        bg=d["bg"]
        names.update([f"state/conversion-cache/territories/{bg}/collision/collision.rcol",f"state/conversion-cache/territories/{bg}/scene/markers.json",f"data/original-client/spawns/encounters/{d['territoryType']}.json"])
    for name in sorted(names):
        src=root/name
        dst=checkout/name
        if src.is_file() and not dst.exists():
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,dst)
if __name__=="__main__":
    import sys
    copy_geometry(Path(__file__).resolve().parents[5],Path(sys.argv[1]).resolve())
