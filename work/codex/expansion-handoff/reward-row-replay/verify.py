"""Propose missing item rows from supplied local tables, only inside a disposable copy."""
from pathlib import Path
import sys,json,hashlib,subprocess
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
ROOT=WORK.parents[1]
BASE="5e744f74"

ids=set(range(14388,14402))|{20418,20419}|set(range(38076,38081))
quests=[67773,67774,67775,67776,70282]
def raw(name):
    return json.loads(subprocess.check_output(["git","show",BASE+":"+name],cwd=ROOT))
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def proposal():
    sys.path.insert(0,str(WORK/"hw-base/ordinary-trades"))
    import inspect_tc as tc
    tc.BASE=BASE
    _,rows=tc.inventory(ids)
    catalog=raw("data/original-client/items/items.json")
    assert len(rows)==21 and {x["id"] for x in rows}==ids
    data=[]
    for n in quests:
        rewards=raw(f"data/story/msq/quests/{n}.json")["rewards"]
        assert not rewards["items"]
        for pos,v in enumerate(rewards["optionalItems"]):
            i=v["itemId"]
            if i==5825:continue
            row,=[r for r in rows if r["id"]==i]
            assert v["name"]==row["name"] and v["count"]==row["stack"]==1 and not v.get("hq") and not row.get("canHq")
            assert bool(row.get("unique"))==(i<38076) and row["untradable"] and row["slots"] and row["params"] and int(row["mainModel"])>0
            assert catalog["classJobCategories"][str(row["cjc"])]["jobs"]
            data.append(dict(id=n,item=i,pick=pos,gil=rewards["gil"],rowHash=digest(row)))
    assert sorted(x["item"] for x in data)==sorted(ids)
    return rows,data
def run():
    # Isolate the two older helpers' imports in separate interpreters.
    bundle=json.loads(subprocess.check_output([sys.executable,"-B","-X","utf8",str(HERE/"verify.py"),"--project"],cwd=ROOT))
    rows,data=bundle
    sys.path.insert(0,str(HAND/"duty-batch"))
    import verify as b
    from verify import scope,driver,read
    scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        catalog=read(tree/"data/original-client/items/items.json")
        assert not ids.intersection(r["id"] for r in catalog["rows"])
        catalog["rows"].extend(rows)
        catalog.pop("source",None)
        (tree/"supplemented.json").write_bytes(json.dumps(catalog,ensure_ascii=False).encode())
        (tree/"cases.json").write_bytes(json.dumps(data).encode())
        (tree/"src/Reimagined.Runs/Fixture.cs").write_bytes((HERE/"Fixture.cs.in").read_bytes())
    patch=WORK/"hw-base/late-endpoints/require-row.patch"
    result=driver.replay(HERE,BASE,[patch],setup,b.module(HAND/"contact-settlement").extra())
    assert result["saved"]==42 and result["full"]==21 and result["duplicate"]==16 and result["second"]==5
    evidence=dict(base=BASE,live=False,registered=False,enabled=False,forcedReport=True,result=result,cases=data,
        guard=hashlib.sha256(patch.read_text(encoding="utf8").encode()).hexdigest())
    (HERE/"verified.json").write_bytes((json.dumps(evidence,indent=1)+"\n").encode())
    print(result)
if __name__=="__main__":
    if not __debug__:raise ValueError()
    if sys.argv[1:]==["--project"]:print(json.dumps(proposal()))
    elif len(sys.argv)==1:run()
    else:raise ValueError()
