"""Add the omitted zero-count array to exactly one known converted S1FA marker set."""
from pathlib import Path
import argparse,hashlib,json
import os,tempfile
SOURCE_SHA="7ea6fd4e58f7318977ff87c270d85c5699d967e5793bb69537e41ffc69d76d46"
REL=Path("state/conversion-cache/territories/s1fa/scene/markers.json")

def normalized(data):
    z=json.loads(data)
    if z.get("bg")!="bg/ffxiv/sea_s1/fld/s1fa" or 1046 not in z.get("territoryTypes",[]):
        raise ValueError("wrong map")
    if "popRanges" in z["markers"]:
        if z["markers"]["popRanges"]==[] and z.get("counts",{}).get("popRanges",0)==0:
            return data
        raise ValueError("present or contradictory PopRange data")
    if hashlib.sha256(data).hexdigest()!=SOURCE_SHA or z.get("counts",{}).get("popRanges",0)!=0:
        raise ValueError("unrecognized marker source; re-audit required")
    z["markers"]["popRanges"]=[]
    return (json.dumps(z,ensure_ascii=False,indent=1)+"\n").encode("utf8")

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("checkout",type=Path)
    args=cli.parse_args()
    root=args.checkout.resolve()
    local=Path(__file__).resolve().parents[1]/"local"
    if not root.is_relative_to(local) or not (root/".git").is_dir():
        cli.error("private checkouts only")
    path=(root/REL).resolve()
    if not path.is_relative_to(root): cli.error("path outside private checkout")
    data=path.read_bytes()
    fixed=normalized(data)
    if fixed!=data:
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
            tmp.write(fixed)
        os.replace(tmp.name,path)
