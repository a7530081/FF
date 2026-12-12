"""Read-only aggregate check. Never load code from the lanes."""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[3]
names="duty2x-a wire-gathering wire-teleport x-hw-2 x-hw-4 x-shb-1 x-shb-4 side-north fate-1 leve c5-sys-chocobo-companion c5-sys-market c5-sys-loot-coffers c5-sys-weather-time c5-hw-optional c5-sys-treasure-hunt".split()
def git(*args,**kwargs):
    return subprocess.check_output(["git",*args],cwd=root,**kwargs)
def sha(data):
    return hashlib.sha256(data.replace(b"\r\n",b"\n")).hexdigest()
def check():
    base="3f535ad8:work/e27/lanes/"
    table={}
    for i,n in enumerate(names):
        wave=4 if i<10 else 5
        folder=here.parent/n
        summary=git("show",base+f"WAVE{wave}-SUMMARY.md")
        assert n.encode() in summary,n
        review=git("show",base+n+"/REVIEW.md")
        files={p.name:sha(p.read_bytes()) for p in sorted(folder.iterdir()) if p.is_file()}
        assert {"STATUS.md","verify.py"}<=files.keys()
        counts={}
        for p in sorted(folder.glob("*.patch")):
            raw=p.read_bytes().replace(b"\r\n",b"\n")
            git("apply","--check","--no-index","--whitespace=error-all","-",input=raw)
            counts[p.name]=len(git("apply","--numstat","-",input=raw).splitlines())
        table[n]=dict(wave=wave,summary=sha(summary),review=sha(review),files=files,targets=counts)
    out=json.dumps(table,indent=1)+"\n"
    dest=here/"verified.json"
    if sys.argv[1:]==["--emit"]:
        dest.write_text(out,encoding="utf8",newline="\n")
    assert dest.read_text(encoding="utf8")==out
    print(len(table),sum(len(t["targets"]) for t in table.values()),sum(sum(t["targets"].values()) for t in table.values()))
if __name__=="__main__":
    if not __debug__:raise ValueError("assertions required")
    check()
