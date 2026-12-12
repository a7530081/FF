from pathlib import Path
import json,collections
import hashlib
if not __debug__:raise RuntimeError("assertions required")
here=Path(__file__).resolve().parent
work=here.parents[1]
def write(name,text): (here/name).write_bytes((text.rstrip()+"\n").encode())
def save(name,obj):write(name,json.dumps(obj,ensure_ascii=False,indent=1))
def read(path):return json.loads((work/path).read_bytes())
s=read('shb-base/terminal-69596/quest-status.json')
rows=read(s["parent"]+"/shb-quest-status.json")
d={v["id"]:v for v in s["delta"]}
for r in rows:r.update(d.get(r['id'],{}))

catalog=read("shb-base/quest-status.json")
orig=[x for x in catalog if x["group"]=="main"]
assert len(catalog)==749
assert len(rows)==len(orig)==len({r["id"] for r in rows})==157
duty=read("expansion-handoff/duty-service/scope.json")
stack=read("shb-base/terminal-69596/verified.json")["patches"]
assert len(stack)==len(set(stack))
def contains(o,n):
    if isinstance(o,dict):return str(n) in o or any(contains(x,n)for x in o.values())
    if isinstance(o,list):return any(contains(x,n)for x in o)
    return o==n or o==str(n)
def sha(path):
    return hashlib.sha256((work/path).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
hashes={p:sha(p) for p in stack}
suites={}
batches=[]
labels={"paid":"條件式領獎","pending":"待補證","full":"副本條件式整段","end":"副本末段","open":"副本缺證"}
for i,(r,meta) in enumerate(zip(rows,orig),1):
    n=r["id"]
    assert r["station"]==i
    assert (n,r["station"],r["name"],r["live"])==(meta["id"],meta["station"],meta["name"],False)
    r.update(previous=meta["previous"],join=meta["join"],version=meta["version"])
    r["cfc"]=[{"stage":x["seq"],"cfc":x["cfc"]}for x in duty if x["quest"]==n]
    assert bool(r["cfc"])==(r["status"] in ("full","open","end"))
    if n==69298:r["reference"]="expansion-handoff/short-final-service"
    if r["status"]=="paid":
        ref=r["reference"]
        path=ref+"/verified.json"
        v=read(path)
        assert v["synthetic"] and not v["registered"] and not v["live"] and v["result"]["paid"]>0
        assert (work/ref/"STATUS.md").is_file()
        if n==69298:assert "Test(69298," in (work/ref/"Probe.cs").read_text(encoding="utf8")
        else:assert contains(v,n)
        linked=all(p in hashes for p in v["patches"])
        r["stackSubset"]=linked
        suites[ref]=dict(evidence=sha(path),subset=linked,base=v.get("base"),patches=len(v["patches"]))
    if r["status"]=="pending":assert r["gap"]
    if r["status"] in ("pending","end","open"):
        gap=r["gap"] or ("缺入場至末段的連續回執" if r["status"]=="end" else "缺副本完成到下一段的連續回執")
        gap={68829:"核對使用物品時的目標識別碼",68852:"每次互動前後的數量變化",68872:"搬運起點、中斷後重置與終點物件",69151:"啟用中的位置列與實際目標",69185:"監聽列 2 或 3、5010000 的身分與第 4 段轉換"}.get(n,gap)
        ids="、".join(str(x["cfc"]) for x in r["cfc"])
        batches.append(f'|{i}|{n} {r["name"]}|{ids or "—"}|{gap}|')
counts=collections.Counter(r["status"]for r in rows)
assert counts==dict(paid=137,pending=7,full=10,end=1,open=2)
assert len(batches)==10
save("quest-status.json",rows)
save("verified.json",dict(base="729c7bb4",counts=counts,live=False,registered=False,suites=suites,patches=hashes))
write("live-batch.md","""# 漆黑優先量測站

由擁有者在場時交 Claude Code 量測。3 級到 4 級沿用 [66069 第三次擊殺紀錄](../../../e28/live3.md)，先確認實際等級與後續輔助生成。進入漆黑前另核角色前置。此處不啟動遊戲。

同一版本、角色與任務嘗試依序記下受理、目標物件、領域與階段、完成和獎勵。副本另記實例編號、進出與勝利順序。全部開關預設關閉。

|站|任務|CFC|缺口|
|---:|---|---|---|
"""+"\n".join(batches))
write("apply-order.md","""# 漆黑末批獨立副本順序

依 [末批驗證](../terminal-69596/STATUS.md) 的 patches 清單列出。包含跨版本依賴，僅供離線副本重播。較早的分包可能有不同基準，請分開按各自的 verify.py 核對。此清單沒有合併全部早期分包。各修補檔正規化換行後的 SHA-256 見 verified.json。

"""+"\n".join(f"{i}. [{p}](../../{p})"for i,p in enumerate(stack,1)))
subset=sum(r.get("stackSubset",False)for r in rows)
print(counts,len(suites),len(stack),subset)
