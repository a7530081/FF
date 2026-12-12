"""Check all top-level era C# deliveries together, in a throwaway copy."""
from pathlib import Path
import sys,json,subprocess,re,hashlib
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
ROOT=WORK.parents[1]
BASE="63e94e35"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import read,driver,scope
eras=["hw","sb","shb","ew","dt"]
replacement={
    "ew-base/69945-service/sky.patch":"ew-base/sky-compat/ew-sky.patch",
    "ew-base/two-objects/lunarobject.patch":"ew-base/lunar-compat/lunarpair.patch",
    "sb-base/hospitality/hospitality.patch":"expansion-handoff/e27-service-order/hospitality-compat.patch",
    "sb-base/67989-battle/fortroute.patch":"sb-base/67989-receipt/fortproofroute.patch"
}
def content(f):
    path=(WORK/f).resolve()
    assert path.is_relative_to(WORK) and path.suffix==".patch"
    return path.read_bytes().replace(b"\r\n",b"\n")
def csharp(f):
    return re.findall(rb"(?m)^\+\+\+ b/(src/Reimagined\.Runs/[^\n]+\.cs)$",content(f))
def collect():
    names=subprocess.check_output(["git","ls-tree","-r","--name-only",BASE,"--",*[f"work/codex/{e}-base" for e in eras]],cwd=ROOT).decode().splitlines()
    files=[p[11:] for p in names if p.endswith(".patch") and p.count("/")==4 and csharp(p[11:])]
    assert len(files)==150 and set(replacement)<=set(files)
    old=content("sb-base/hospitality/hospitality.patch")
    assert old.count(b"fixedProof")==3 and b"hospitalityFixedProof" not in old
    fixed=old.replace(b"fixedProof",b"hospitalityFixedProof")
    assert fixed.replace(b"hospitalityFixedProof",b"fixedProof")==old
    (HERE/"hospitality-compat.patch").write_bytes(fixed)
    order=[];groups={};hashes={}
    def add(p):
        p=replacement.get(p,p)
        if p not in order:order.append(p)
    for file in files:
        v=read(WORK/Path(file).parent/"verified.json")
        raw=next((v[k] for k in ("patches","order","stack") if isinstance(v.get(k),list)),[])
        chain=[p for p in raw if isinstance(p,str) and p.endswith(".patch") and csharp(p)]
        for p in chain:add(p)
        add(file)
        groups[file]=dict(effective=replacement.get(file,file),sourceChain=chain)
    for p in read(HAND/"arrival-coverage/verified.json")["patches"]:
        if p.startswith("expansion-handoff/") and not p.endswith("only-69971.patch"):add(p)
    # Keep only one copy of each service file. Hunk-only patches follow the files they edit.
    for patch in ["ew-base/69971-sync/search-sync.patch","expansion-handoff/receipt-coverage/field-trail.patch"]:
        order.remove(patch)
        order.append(patch)
    add("sb-base/68089-off-guard/off-guard.patch")
    assert len(order)==172
    for f in order:
        data=content(f)
        assert all(p.startswith(("src/Reimagined.Runs/","data/original-client/")) for p in re.findall(r"(?m)^\+\+\+ b/(.*)$",data.decode()))
        hashes[f]=hashlib.sha256(data).hexdigest()
    assert all(item["effective"] in order for item in groups.values())
    return groups,order,hashes
def run():
    groups,order,hashes=collect()
    scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        for patch in order:
            assert all((tree/p.decode()).is_file() for p in csharp(patch))
    result=driver.replay(HERE,BASE,[WORK/f for f in order],setup,b.module(HAND/"contact-settlement").extra())
    assert result["unsafeDefaults"]==0 and result["gates"]>100 and result["quests"]==5239
    (HERE/"apply-order.md").write_text("# 五版服務修補合驗順序\n\n基準 "+BASE+"。僅供獨立副本。列 C# 服務及依賴，含第 10、93 項隨附的 seals.json 與 relic-first-step.json。未含 74 份副本資料包與主程式註冊。\n\n"+
        "\n".join(f"{i}. [{p}](../../{p})" for i,p in enumerate(order,1))+"\n",encoding="utf8",newline="\n")
    (HERE/"verified.json").write_text(json.dumps(dict(base=BASE,registered=False,live=False,original=groups,patches=order,sha256=hashes,result=result),indent=1)+"\n",encoding="utf8",newline="\n")
    print(len(groups),len(order),result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
