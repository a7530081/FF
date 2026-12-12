"""Read Git objects only. No imported lane code, patch application or hooks."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

BASE="d1e77a40"
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
P="work/e27/lanes/"

def git(*args):
    return subprocess.check_output(["git","-C",str(ROOT),*args]).decode("utf8")

def collect():
    checksums={}
    def read(path):
        data=git("show",BASE+":"+path)
        checksums[path]=hashlib.sha256(data.encode("utf8")).hexdigest()
        return data
    def ls(path):
        return set(git("ls-tree","-r","--name-only",BASE+":"+path).splitlines())

    summary=read(P+"WAVE5-SUMMARY.md")
    assert all(s in summary for s in ("c5-sys-market","superseded","adapt-market","adapt-mail","NPC"))
    assert ls(P+"c5-sys-market")=={"REVIEW.md","STATUS.md"}
    assert "Verdict: hold" in read(P+"c5-sys-market/REVIEW.md")
    rows=[s.split("|")[1].strip() for s in read(P+"c5-sys-market/STATUS.md").splitlines()
          if s.startswith("| ") and ("先留" in s or "not written" in s)]
    assert len(rows)==5
    assert ls("work/codex/systems/solo-round3/market")=={
        "market.py","README.md","sample.json","checks.py","market.patch"}
    refs={"features":{147:"stub only",231:"362/381/493/923",233:"693 empty"},
          "protocol":{107:"544"},"inventory-packets":{246:"0x170"}}
    for name,tokens in refs.items():
        lines=read(f"docs/original-client-{name}.md").splitlines()
        for n,token in tokens.items():assert token in lines[n-1],(name,n)

    patches={"adapt-market":{"e27-adapt-market-1-core.patch":7,"e27-adapt-market-2-glue.patch":4},
             "adapt-mail":{"adapt-mail.patch":9}}
    switches={"adapt-market":["OF_E27_MARKET","OF_E27_MARKET_VIRTUAL_RETAINER"],
              "adapt-mail":["OF_ADAPT_MAIL"+k for k in ("","_352","_COMPANION","_STATUS_REF","_STORE")]}
    destinations=set()
    for lane,parts in patches.items():
        folder=P+lane
        assert "REVIEW.md" not in ls(folder)
        status=read(folder+"/STATUS.md")
        assert "OPEN" in status and all(s in status for s in switches[lane])
        assert ("the search request, the buy request and the purchase answer are OPEN" if lane=="adapt-market"
                else "the list packets are OPEN") in status
        for part,count in parts.items():
            text=read(folder+"/"+part)
            found=re.findall(r"(?m)^diff --git a/(\S+) b/\1$",text)
            assert len(found)==count==text.count("--- /dev/null\n")
            assert len(set(found))==count and not set(found)&destinations
            destinations.update(found)
            assert all(not Path(p).is_absolute() and ".." not in Path(p).parts for p in found)
            assert sorted(set(re.findall(r"OF_(?:E27_MARKET|ADAPT_MAIL)[A-Z_0-9]*",text)))==switches[lane]
    assert not git("ls-tree","-r","--name-only",BASE,"--",*sorted(destinations)).strip()
    report=dict(base=BASE,lane="c5-sys-market",decision="superseded",legacyItems=rows,
                adoptedFromLegacy=0,patchCounts=patches,switches=switches,
                reviewMissing=sorted(patches),registered=False,live=False,staticOnly=True)
    return {"verified.json":json.dumps(report,ensure_ascii=False,indent=2)+"\n",
            "SHA256SUMS":"".join(f"{checksums[p]}  {p}\n" for p in sorted(checksums))}

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    parser=argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true")
    for file,content in collect().items():
        path=HERE/file
        if parser.parse_args().write:path.write_text(content,encoding="utf8",newline="\n")
        assert path.read_text(encoding="utf8")==content
        print(file,hashlib.sha256(content.encode()).hexdigest())
