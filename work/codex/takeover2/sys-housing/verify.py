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

src=(L/"housing.patch").read_text(encoding="utf8")
parts=re.split(r"(?m)(?=^diff --git )",src.strip()+"\n")
assert len(parts)==6 and parts[1].startswith("diff --git a/patch.diff b/patch.diff\n")
names=["ENTRY-SPEC.md","housing_rules.py","register.json","test_housing_rules.py"]
patch=""
for name,part in zip(names,parts[2:]):
    p="tools/systems_pack/housing/"+name
    assert part.startswith(f"diff --git a/{p} b/{p}\nnew file mode 100644\n")
    body=part.split("\n@@ ",1)[1].split("\n",1)[1].splitlines(True)
    assert all(x.startswith("+") for x in body)
    content="".join(x[1:] for x in body)
    if name.endswith(".py"):ast.parse(content)
    if name=="housing_rules.py":assert 'SWITCH = "OF_HOUSING"' in content and '.get(SWITCH) == "1"' in content
    if name.endswith(".json"):assert json.loads(content)["switch"]=="OF_HOUSING"
    patch+=diff(p,"",content)
assert "patch.diff" not in patch
verify(src,patch,dict(pythonSyntax=2,rootFiles=0,gate="OF_HOUSING"))
