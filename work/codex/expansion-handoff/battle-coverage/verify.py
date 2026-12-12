from pathlib import Path
from collections import Counter
import sys,json,hashlib
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
BASE="9e230bfa"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import read,driver,scope

def digest(p):return hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
def write(name,obj):
    (HERE/name).write_bytes((json.dumps(obj,indent=1,ensure_ascii=False)+"\n").encode())
def run():
    state=read(WORK/"dt-base/sun-receipts/quest-status.json")
    origin=WORK/state["parent"]
    rows=[r for era in "hw sb shb ew dt".split() for r in read(origin/(era+"-quest-status.json"))]
    ids={r["id"]:r for r in rows}
    assert len(ids)==len(rows)==737
    plans=read(HAND/"battle-transitions/verified.json")["plans"]
    expected={p["Quest"] for p in plans}
    assert len(expected)==len(plans)==45
    for d in state["delta"]:
        assert d["id"] in expected and ids[d["id"]]["status"]=="queued"
        ids[d["id"]].update(d)
    assert Counter(r["status"] for r in rows)==state["counts"]
    battles=[r for r in rows if r["id"] in expected]
    assert all(not r["live"] for r in battles)
    assert Counter(r["status"] for r in battles)==dict(paid=38,pending=7)
    old=read(origin/"verified.json")
    stack=list(old["patches"])
    assert all(digest(WORK/f)==old["sha256"][f] for f in stack)
    for d in "hw-base/late-returns hw-base/closing-returns sb-base/battle-receipts sb-base/group-receipts sb-base/east-receipts sb-base/tail-receipts shb-base/dark-receipts shb-base/trade-68841 shb-base/dusk-receipts ew-base/moon-receipts dt-base/sun-receipts".split():
        v=read(WORK/d/"verified.json")
        assert not v["registered"] and not v["live"]
        for f in v["patches"]:
            if f not in stack:stack.append(f)
    stack.append("hw-base/emote-proof/derived.patch")
    assert len(stack)==len(set(stack))==213
    import difflib
    src=(WORK/"shb-base/dusk-receipts/receipts.patch").read_text(encoding="utf8")
    oldlines=[s[1:] for s in src.splitlines(True)[5:]]
    fixed=[line.replace(" DuskReturn."," global::Reimagined.Runs.DuskReturn.") for line in oldlines]
    assert sum(x!=y for x,y in zip(oldlines,fixed))==3
    path="src/Reimagined.Runs/DuskReceipts.cs"
    patch="diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(oldlines,fixed,"a/"+path,"b/"+path,n=2))
    (HERE/"qualify.patch").write_bytes(patch.encode())
    stack.append("expansion-handoff/battle-coverage/qualify.patch")
    scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"plans.json").write_bytes(json.dumps(plans).encode())
    result=driver.replay(HERE,BASE,[WORK/f for f in stack],setup,b.module(HAND/"contact-settlement").extra())
    assert result["quests"]==5239 and result["unsafeDefaults"]==0 and result["matched"]==45
    write("verified.json",dict(base=BASE,registered=False,live=False,counts=state["counts"],result=result,patches=stack,sha256={f:digest(WORK/f) for f in stack}))
    write("quest-status.json",battles)
    write("queue.json",[r["id"] for r in rows if r["status"]=="queued"])
    (HERE/"apply-order.md").write_bytes(("# 獨立副本合編順序\n\n僅驗證提案相容性，未含正式註冊。\n\n"+"".join(f"{i}. [{f}](../../{f})\n" for i,f in enumerate(stack,1))).encode())
    (HERE/"live-batch.md").write_bytes(("# 戰鬥實機待驗\n\n每筆記錄同一角色的觸發段、戰區、勝利、返程、後續互動與領獎。paid 只代表過去離線測試有條件領獎。\n\n|任務|段|CFC|戰區|離線|缺口或證據|\n|---|---|---|---|---|---|\n"+"".join(f'|{p["Quest"]}|{p["Stage"]}|{p["Cfc"]}|{p["Area"]}|{r["status"]}|{r["gap"] or r["reference"]}|\n' for p in plans for r in [ids[p["Quest"]]])).encode())
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError()
    run()
