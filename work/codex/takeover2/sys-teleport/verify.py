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
def show(path):return git("show","c8be4ac6:"+path)
def diff(path,before,after):
    a="a/"+path
    b="b/"+path
    header="diff --git "+a+" "+b+"\n"
    if not before:
        a="/dev/null"
        header+="new file mode 100644\n"
    return header+"".join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),a,b,n=2)).replace("\n \n","\n\n")
def verify(src,payload,extra):
    assert __debug__
    assert not re.search(r'(?im)^\+.*[a-z]:[\\/]',payload)
    targets=re.findall(r"(?m)^\+\+\+ b/(\S+)$",payload)
    assert len(targets)==len(set(targets)) and targets
    assert all(not p.startswith("/") and ".." not in p.split("/") and "\\" not in p for p in targets)
    raw=payload.encode()
    git("apply","--check","--whitespace=error","-",stdin=raw)
    out=dict(lane=N,live=False,integrated=False,base="c8be4ac6",sourceSha256LF=sha(src.encode()),patchSha256LF=sha(raw),targets=targets,checks=extra)
    for f,b in [("proposal.patch",raw),("verified.json",(json.dumps(out,indent=2)+"\n").encode())]:
        if sys.argv[1:]==["--emit"]:(H/f).write_bytes(b)
        else:assert (H/f).read_bytes().replace(b"\r\n",b"\n")==b
    print(N,len(targets),sha(raw))

src=(L/"sys-teleport-0001.patch").read_text(encoding="utf8")
assert 'OF_AETHERNET_VALIDATE_SOURCE' in src
assert git("apply","--check","-",stdin=src.encode())==""
raw=show("data/original-client/travel/aetherytes.json")
rows=json.loads(raw)["aetherytes"]
by={x["aetheryteId"]:x for x in rows}
assert len(by)==len(rows)==68 and sum(bool(r["teleportListed"]) for r in rows)==27
groups={g:sorted(i for i,r in by.items() if r["aethernetGroup"]==g) for g in range(1,6)}
assert [len(ids) for ids in groups.values()]==[10,11,14,1,9]
pairs=[]
for g,ids in groups.items():
    for a in ids:
        for b in ids:
            if a==b:continue
            x,y=by[a],by[b]
            assert x["territory"] and y["territory"]
            pairs.append([g,a,b,x["territory"],y["territory"],bool(y.get("arrival"))])
missing=sorted(i for ids in groups.values() for i in ids if not by[i].get("arrival"))
cross=sum(p[3]!=p[4] for p in pairs)
assert missing==list(range(62,70))+[89] and cross==302
data=dict(registered=False,live=False,tableSha256LF=sha(raw.encode()),columns=["group","from","to","sourceTerritory","destinationTerritory","hasDestinationArrival"],missingArrival=missing,pairs=pairs)
payload=diff("data/original-client/e27-sys-teleport/source-pairs.json","",json.dumps(data,separators=(",",":")).replace("],[","],\n[")+"\n")
verify(src,payload,dict(rows=68,listed=27,ordered=len(pairs),cross=cross,missing=missing,withoutArrival=sum(not p[-1] for p in pairs)))
