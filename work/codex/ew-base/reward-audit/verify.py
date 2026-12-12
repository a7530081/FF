from pathlib import Path
import sys,json
WORK=Path("work/codex").resolve()
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
short=b.module(HAND/"short-main")
sys.path.insert(0,str(WORK/'systems/solo-round2'))
import native

from itertools import product
from copy import deepcopy
if not __debug__:
    raise RuntimeError("assertions required")
here=Path(__file__).resolve().parent
assert here==WORK/"ew-base/reward-audit"
ids=set(range(38076,38081))
local={x["id"] for x in json.loads(Path("data/original-client/items/items.json").read_bytes())["rows"]}
assert ids.isdisjoint(local), "catalog changed; review overrides"
fields=["Name","StackSize","ItemUICategory","IsUntradable","CanBeHq","IsUnique"]
source=native.rows("Item",fields,ids)
assert set(source)==ids
n,t,k,line,_,_,_,_,digest=next(short.sources([70282]))
assert n==70282 and not k["enabled"]
options=k["rewards"]["optionalItems"]
assert len(options)==5
assert {v for f,v in t.items() if f.startswith("OptionalItemReward[") and v}==ids

def reconcile(rows,items):
    if len(rows)!=5 or set(items)!=ids:
        raise ValueError("incomplete")
    result=[]
    for pos,row in enumerate(rows):
        key=t[f"OptionalItemReward[{pos}]"]
        count=t[f"OptionalItemCountReward[{pos}]"]
        item=items[key]
        if (type(row["itemId"]) is not int or row["itemId"]!=key or
            type(row["count"]) is not int or row["count"]!=count or count!=1 or
            row["hq"] is not False or item["CanBeHq"] or
            row["name"]!=item["Name"] or not item["Name"] or
            item["StackSize"]!=1 or item["ItemUICategory"]!=43 or
            not item["IsUntradable"] or item["IsUnique"]):
            raise ValueError("source mismatch")
        result.append(dict(index=pos,itemId=key,count=count,hq=False))
    return result

def check(proposal,selection):
    if proposal.get("enabled") is not True or type(selection) is not dict:
        return False
    if set(selection)!={"index","itemId","count","hq"}:
        return False
    if any(type(selection[field]) is not int for field in ("index","itemId","count")):
        return False
    i=selection["index"]
    return (0<=i<5 and selection["hq"] is False and
            selection==proposal["choices"][i])

expected=reconcile(options,source)
spec={"enabled":False,"quest":n,"routeLine":line,"sourceHash":digest,"choices":expected}
if sys.argv[1:]==["--export"]:
    (here/"proposal.json").write_bytes((json.dumps(spec,indent=2)+"\n").encode())
elif sys.argv[1:]:
    raise ValueError("usage: verify.py [--export]")
p=json.loads((here/"proposal.json").read_bytes())
assert p==spec
on=dict(p,enabled=True)
accepted=denied=0
for i,key,count,hq in product([*range(-1,7),True,None], [*range(38075,38082),None], [0,1,2,True], [False,True,0]):
    s=dict(index=i,itemId=key,count=count,hq=hq)
    assert not check(p,s)
    ok=check(on,s)
    assert ok==(type(i) is int and i in range(5) and key==38076+i and type(count) is int and count==1 and hq is False)
    accepted+=ok
    denied+=not ok
for s in [None,[],{},dict(expected[0],extra=True),expected]:
    assert not check(on,s)
for pos,key in enumerate(sorted(ids)):
    for field,value in [("itemId",38081),("count",2),("hq",True),("name",""),("count",True),("itemId",38076+(pos+1)%5)]:
        rows=deepcopy(options)
        rows[pos][field]=value
        try: reconcile(rows,source)
        except ValueError: pass
        else: raise AssertionError(field)
    try: reconcile(options,{i:v for i,v in source.items() if i!=key})
    except ValueError: pass
    else: raise AssertionError("missing item accepted")
assert (accepted,denied)==(5,955)
print("70282 source reconciliation OK: 960 disabled, 5 valid, 955 rejected, 5 malformed, 35 drift cases")
