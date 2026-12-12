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
def show(path):return git("show","68cb00d4:"+path)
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

base="work/e27/lanes/"+N+"/"
src=show(base+"STATUS.md")
machine=re.compile(r"(?i)[a-z]:[\\/]")
lines=src.splitlines(True)
count=sum(bool(machine.search(line)) for line in lines)
assert count>0
clean="".join("Session scratchpad (outside the repository).\n" if machine.search(x) else x for x in lines)
assert not machine.search(clean)
# The original path must not appear even as a deleted diff line.
git("apply","--check","-",stdin=diff(base+"STATUS.md",src,clean).encode())
out=(H/"STATUS.redacted.md")
if sys.argv[1:]==["--emit"]:out.write_bytes(clean.encode())
else:assert out.read_text(encoding="utf8")==clean
check=dict(redactedLines=count,correctedSha256LF=sha(clean.encode()))
if N=="wire-gathering":
    source=show(base+"wire-gathering.patch")
    assert source.count("FSH (釣魚)")==1
    payload=source.replace("FSH (釣魚)","FSH (漁師)")
    payload=re.sub(r"(?m)^index [0-9a-f]+\.\.[0-9a-f]+( 100644)?\n","",payload)
    assert "sys-gathering" in src
else:
    assert N=="c5-sys-chocobo-companion"
    source=show(base+"HOOKS.md")
    old='() => runs.GetQuestSnapshot(Op("e27-chocobo-unlock")).Completed'
    assert source.count(old)==1
    new='''() =>
                {
                    try { return runs.GetQuestSnapshot(Op("e27-chocobo-unlock")).Completed; }
                    catch (RuleException) { return System.Array.Empty<int>(); }
                }'''
    amended=source.replace(old,new)
    assert "catch (RuleException" in show("src/Reimagined.OriginalFront/Program.cs")
    assert "Func<IReadOnlyCollection<int>> completedQuests" in show(base+N+"-0001.patch")
    payload=diff(base+"HOOKS.md",source,amended)
verify(src+source,payload,check)
