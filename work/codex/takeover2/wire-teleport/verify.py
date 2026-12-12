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
    assert not re.search(r'(?im)^\+.*(?<![a-z])[a-z]:[\\/]',payload)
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

base="work/e27/lanes/wire-teleport/"
docs=show(base+"HOOKS.md")
helper=show(base+"harness/apply_hooks.py")
def hooks(text):
    node,=[x for x in ast.parse(text).body if isinstance(x,ast.Assign) and x.targets[0].id=="HOOKS"]
    return ast.literal_eval(node.value)
old=hooks(helper)
assert len(old)==7
optional="try:\n    import e27_teleport_wire as e27tp\nexcept ImportError:\n    e27tp = None"
updated=docs
gen=helper
for path,anchor,where,line in old:
    if not path.endswith(".py"):continue
    replacement=optional if line.startswith("import e27_teleport_wire") else line.replace("e27tp.on()","e27tp is not None and e27tp.on()")
    assert line!=replacement and docs.count(line)==helper.count(line)==1
    updated=updated.replace(line,replacement)
    if replacement==optional:gen=gen.replace(line,replacement.replace("\n",r"\n"))
    else:gen=gen.replace(line,replacement)
gen=gen.replace("text[:j] + line + nl","text[:j] + line.replace('\\n', nl) + nl")
assert gen!=helper and "line.replace('\\n', nl)" in gen
new=hooks(gen)
assert new[:3]==old[:3] and len(new)==7
for path in {p for p,_,_,_ in new if p.endswith(".py")}:
    for sep in ["\n","\r\n"]:
        text=show(path).replace("\n",sep)
        for p,anchor,where,line in new:
            if path!=p:continue
            a=anchor.replace("\n",sep)
            assert text.count(a)==1
            pos=text.index(a)
            j=text.index(sep,pos+len(a))+len(sep) if where=="after" else text.rfind(sep,0,pos)+len(sep)
            text=text[:j]+line.replace("\n",sep)+sep+text[j:]
        ast.parse(text)
        assert text.count("e27tp is not None and e27tp.on()")==1
        assert text.count(optional.replace("\n",sep))==1
        if sep=="\r\n":assert "\n" not in text.replace(sep,"")
patch=diff(base+"HOOKS.md",docs,updated)+diff(base+"harness/apply_hooks.py",helper,gen)
verify(docs+helper,patch,dict(hooks=7,guardedImports=2,nullChecks=2,formats=["LF","CRLF"],hostChanged=False))
