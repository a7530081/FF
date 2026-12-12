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
def show(path):return git("show","71cdfea5:"+path)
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

src=(L/"gap-unlock-2.patch").read_text(encoding="utf8")
folder="data/original-client/quests/e27-gap-unlock-2/"
files={}
for section in re.split("(?m)^diff --git ",src)[1:]:
    path=section.splitlines()[0].split(" b/")[1]
    assert path.startswith(folder)
    if not path.endswith(".json"):continue
    block=section.split("\n@@ ",1)[1].split("\n",1)[1].splitlines(True)
    assert all(line.startswith("+") for line in block)
    files[path[len(folder):]]="".join(line[1:] for line in block)
assert len(files)==6
reg=json.loads(files["register.json"])
assert reg["enabled"] is False and reg["register"]==[]
claims=json.loads(files["unlock-facts.json"])
assert claims["enabled"] is False
facts={x["questId"]:x for x in claims["facts"]}
baseline=json.loads(show("work/codex/arr-base/quest-status.json"))
ids=sorted(x["id"] for x in baseline if "not an MSQ or class/job quest" in x["reason"])[1::2]
assert sorted(facts)==ids and len(ids)==20
links={66406:10,66515:13,66925:22,66947:20}
for n,content in links.items():
    d=json.loads(files[f"{n}.json"])
    assert d.get("enabled",False) is False
    d["enabled"]=False
    files[f"{n}.json"]=json.dumps(d,indent=1,ensure_ascii=False)+"\n"
    assert d["questId"]==n and d["enabled"] is False and facts[n]["instanceContentUnlock"]==content
    assert d["name"]==facts[n]["name"] and d["level"]==facts[n]["level"]
    sc=show(f"data/story/scenes/{n}.json")
    assert "ScreenImage" in sc and "LogMessage" in sc and "3702" in sc
out="".join(diff(folder+name,"",data) for name,data in sorted(files.items()))
verify(src,out,dict(entries=len(ids),links=links,registered=0))
