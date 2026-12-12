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
def show(path):return git("show","a071209f:"+path)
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

src=show("work/e27/lanes/duty2x-a/duty2x-a.patch")
prefix="data/original-client/duties/e27-2x-a/"
out=""
keys=[]
for section in re.split("(?m)^diff --git ",src)[1:]:
    p=section.splitlines()[0].split(" b/")[1]
    assert p.startswith(prefix)
    lines=section.split("\n@@ ",1)[1].split("\n",1)[1].splitlines(True)
    assert all(line.startswith("+") for line in lines)
    body="".join(x[1:]for x in lines)
    if p.endswith("/check_e27_2x_a.py"):
        body,count=re.subn('(?m)^TABLES = Path[(].+$','import os as _env',body)
        assert count==1 and body.count("def __init__(self, repo):")==1
        body=body.replace("def __init__(self, repo):",'''def __init__(self, repo):
        value = _env.environ.get("E27_EXD", "").strip()
        if not value or not Path(value).is_dir():
            raise ValueError("Set E27_EXD to the existing named_tables/exd directory")
        TABLES = Path(value)''')
    if p.endswith(".py"):ast.parse(body)
    else:
        d=json.loads(body)
        if p.endswith("/register.json"):
            assert d["enabled"] is False and [v["cfc"]for v in d["duties"] if v["state"]=="held"]==[21,23,25]
            for v in d["duties"]:
                if v["cfc"] in [20,24]:v["bossIdentity"]="candidate"
            d["patchSplit"]="INFERRED"
            body=json.dumps(d,indent=1,ensure_ascii=False)+"\n"
        else:keys.append(int(Path(p).stem.split("-")[-1]))
    out+=diff(p,"",body)
assert sorted(keys)==list(range(17,26))
verify(src,out,dict(ids=keys,held=[21,23,25],candidates=[20,24],tables="E27_EXD"))
