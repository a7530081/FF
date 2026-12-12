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
    return header+"".join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),a,b,n=1)).replace("\n \n","\n\n")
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

src=(L/"sys-shops-0001.patch").read_text(encoding="utf8")
assert len(re.findall("^new file mode",src,re.M))==5 and 'if (!validateShop) return ShopBuyback(' in src
assert 'GetEnvironmentVariable(BuybackValidateVar) == "1"' in src
git("apply","--check","-",stdin=src.encode())
path="work/e14/run-suites.sh"
before=(R/path).read_text(encoding="utf8")
assert "ShopGuard" not in before
lines=before.splitlines(True)
out=[]
for line in lines:
    if line.startswith("unset OF_QUEST_INTRO "):out.append("unset OF_SHOP_BUYBACK_VALIDATE\n")
    if line.lstrip().startswith("for p in Items Quests Travel Duty "):
        line=line.replace("Travel Duty ","Travel Duty ShopGuard ")
    out.append(line)
    if line.startswith("[ -f $OUT/bin/Reimagined.Travel.Checks/"):
        out.append('[ -f "$OUT/bin/Reimagined.ShopGuard.Checks/release/Reimagined.ShopGuard.Checks.dll" ] && { REIMAGINED_SHOPGUARD_TMP="$OUT/tmp/shopguard" timeout 1200 "$D" "$OUT/bin/Reimagined.ShopGuard.Checks/release/Reimagined.ShopGuard.Checks.dll" > "$OUT/logs/run-ShopGuard.log" 2>&1; echo "ShopGuard exit $?" >> "$S"; }\n')
after="".join(out)
builds=after.count("Travel Duty ShopGuard ")
assert builds==after.count("ShopGuard exit")==2 and after.count("unset OF_SHOP_BUYBACK_VALIDATE")==1
verify(src,diff(path,before,after),dict(runnerWorkingTreeSha256LF=sha(before.encode()),runnerCommittedSha256LF=sha(show(path).encode()),buildLists=builds,hookIncluded=False))
