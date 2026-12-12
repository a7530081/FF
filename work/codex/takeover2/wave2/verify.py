"""Read-only Wave 2 cross-check. No lane code is imported or run."""
from pathlib import Path
from collections import Counter
import hashlib, json, re, subprocess
H=Path(__file__).resolve().parent
R=H.parents[3]
L=R/"work/e27/lanes"
def read(p):return p.read_text(encoding="utf-8-sig")
def sha(p):return hashlib.sha256(read(p).encode()).hexdigest()
def main():
    table=read(L/"WAVE2-SUMMARY.md").split("## 1. 判定表")[1].split("## 2.")[0]
    rows=re.findall(r"(?m)^\| ([\w-]+) \| (integrate-after-fix|integrate|hold|inventory-only)",table)
    tally=Counter(v for n,v in rows)
    assert len(dict(rows))==55 and sorted(tally.values())==[1,10,10,34],tally
    reviewMissing=[n for n,v in rows if not any((L/n/f).exists() for f in ["REVIEW.md","REVIEW-FOR-CODEX.md"])]
    arr=Counter(x["status"] for x in json.loads(read(H.parents[1]/"arr-base/quest-status.json")))
    assert sum(arr.values())==521
    report=dict(summarySha256LF=sha(L/"WAVE2-SUMMARY.md"),counts=tally,missingReview=reviewMissing,legacyArr=arr,proposals={})
    seen=set()
    for n,v in rows:
        if v not in ["integrate-after-fix","hold"]:continue
        p,=(H.parent/n).glob("*.patch")
        data=read(p)
        paths=re.findall(r"(?m)^\+\+\+ b/([^\n]+)$",data)
        assert len(paths)>0 and len(set(paths))==len(paths) and not seen.intersection(paths)
        assert not re.search(r"(?im)^\+.*[a-z]:[\\/]",data),n
        assert all(not x.startswith("/") and ".." not in x.split("/") for x in paths)
        if n!="sys-shops":
            assert all(x.startswith(("tools/","data/","tests/")) for x in paths),paths
            assert len(paths)==data.count("\n--- /dev/null\n")
            subprocess.run(["git","apply","--check","--whitespace=error-all","-"],cwd=R,input=data.encode(),check=True)
        else:assert paths==["work/e14/run-suites.sh"]
        seen.update(paths)
        report["proposals"][n]=dict(file=p.name,sha256LF=sha(p),targets=len(paths),hold=v=="hold")
    report["distinctTargets"]=len(seen)
    assert report==json.loads(read(H/"verified.json"))
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    main()
