import json
from pathlib import Path
from repair import npc, personal, regular_slot

data=json.loads((Path(__file__).resolve().parents[1]/"out/catalog.json").read_text("utf-8"))
g=next(x for x in data["gear"].values() if x["slots"]>0)
stones={x["item"] for x in data["stones"]}
stone=data["stones"][0]["item"]
def reject(f):
    try:
        f()
    except ValueError:
        return
    raise AssertionError("Unexpected approval")
assert npc(0,10,10).condition==30000 and npc(1000,10,10).gil_cost==10
for cond,fee,gil in [(30000,0,0),(35000,10,10),(10,None,10),(10,11,10)]:
    reject(lambda:npc(cond,fee,gil))
stock={g["material"]:1}
jobs={g["job"]:20}
r=personal(20000,g,jobs,20,stock,50000)
assert (r.condition,r.material,r.gil_cost)==(50000,g["material"],0)
for levels,required,bag,target in [({},20,stock,50000),(jobs,None,stock,50000),(jobs,20,{},50000),(jobs,20,stock,None)]:
    reject(lambda:personal(20000,g,levels,required,bag,target))
assert stock[g["material"]]==1 and regular_slot(g,{},stone,stones)==0
reject(lambda:regular_slot(g,set(range(g["slots"])),stone,stones))
reject(lambda:regular_slot(g,set(),-1,stones))
print("PASS NPC full condition with verified fee, personal material/job/target guards, normal materia slot capacity")
