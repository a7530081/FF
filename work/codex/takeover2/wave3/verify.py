"""Static verification only. Never execute lane code or write to the main tree."""
import ast,difflib,hashlib,json,re,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent
R=H.parents[3]
N=H.name
L=R/"work/e27/lanes"/N
def git(*args,stdin=None):
    return subprocess.run(["git",*args],cwd=R,input=stdin,stdout=subprocess.PIPE,check=True).stdout.decode("utf8").replace("\r\n","\n")
def sha(b):return hashlib.sha256(b).hexdigest()
def show(path):return git("show","6b6b0b52:"+path)

from collections import Counter
v2=json.loads(show("work/e27/lanes/arr-quest-status-v2.json"))
snap=json.loads((H.parent/"missing-34/snapshot.json").read_bytes())
a={r["id"]:r["state"] for r in v2["quests"]}
assert len(a)==521 and a=={r["id"]:r["state"] for r in snap["rows"]}
assert Counter(s.split(":")[0] for s in a.values())==snap["counts"]==v2["countsByState"]
assert sorted(n for n,s in a.items()if s=="playable-live-verified")==[66104,66105,66130]
names="gap-data-3 gap-data-6 gap-order-4 gap-order-6 gap-cap-4 gap-unlock-2 gap-definitions missing-34 70127-return".split()
defs={};targets=set();hashes={};stack=[]
for name in names:
    p,=(H.parent/name).glob("*.patch")
    data=p.read_text(encoding="utf8")
    hashes[name]=sha(data.encode())
    assert data.startswith("diff --git ") and not re.search(r"(?im)^\+.*[a-z]:[\\/]",data)
    for part in re.split(r"(?m)^diff --git ",data)[1:]:
        path=part.splitlines()[0].split(" b/")[1]
        assert path not in targets and path.startswith(("data/original-client/quests/","data/original-client/proposals/takeover2/gap-order-")) and ".." not in path.split("/")
        assert "\n--- /dev/null\n+++ b/"+path+"\n" in part
        targets.add(path)
        if not path.endswith(".json"):continue
        obj=json.loads("".join(x[1:] for x in part.splitlines(True) if x.startswith("+") and not x.startswith("+++ ")))
        assert obj.get("enabled",False) is False and not obj.get("register"),path
        if re.fullmatch(r"\d+\.json",Path(path).name):
            n=int(Path(path).stem)
            assert n in a and n not in defs and n not in (65888,66060,66211,66572,66672,66718)
            defs[n]=name
    stack.append(data)
git("apply","--check","--whitespace=error-all","-",stdin="".join(stack).encode())
assert len(defs)==30
record=dict(base="6b6b0b52",live=False,integrated=False,counts=snap["counts"],patchesSha256LF=hashes,targets=len(targets),definitions=defs)
b=(json.dumps(record,indent=1)+"\n").encode()
if sys.argv[1:]==["--emit"]:(H/"verified.json").write_bytes(b)
else:assert (H/"verified.json").read_bytes().replace(b"\r\n",b"\n")==b
print(len(hashes),len(targets),len(defs))
