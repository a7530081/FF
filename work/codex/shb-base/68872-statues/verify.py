from pathlib import Path
import runpy,json
import math,functools
here=Path(__file__).resolve().parent
m=runpy.run_path(str(here.parents[1]/"hw-base/67201-travel/verify.py"))
if not __debug__:raise RuntimeError("assertions required")
short=m['b'].module(m['HAND']/'short-main')
(n,t,k,line,ref,ops,tab,seqs,digest),=short.sources([68872])

assert not k["enabled"] and tab["STATUS0"]==404 and tab["CARRY0"]==20
assert k["steps"][3]["areaRows"][0]["rows"]==[7952905,7952908]
ranges=[]; objects=[]
for i in range(12):
    name=f"EVENTRANGE{i}"
    assert ops["IsAcceptEvent"][185+19*i][3]==name
    ranges.append(tab[name])
    gate=ops["OnScene%05d"%(19+2*i)]
    assert gate==ops["OnScene00019"]
    assert [gate[j][3] for j in (0,1,6,7,9,12)]==["IsStatus","STATUS0","GetStatusSystemParam","STATUS0","CARRY0","CancelEventScene"]
    reaction=ops["OnScene%05d"%(20+2*i)]
    assert [reaction[j][3] for j in (0,3,6,9)]==["BindObject","PlayQuestGimmickReaction","Wait","SystemTalk"]
    objects.append(tab[reaction[1][3]])
assert len(set(ranges+objects))==24
levels=short.u.native('Level',set(ranges+objects+[7952905,7952908]))
for r in ranges:
    assert (levels[r]["EventId"],levels[r]["Territory"],levels[r]["Type"])==(68872,817,49)
for r in objects+[7952905,7952908]:
    assert (levels[r]["Territory"],levels[r]["Type"])==(817,45)
assert [levels[x]["Object"] for x in [7952905,7952908]]==[2010217,2010218]
cost=[[math.hypot(*(levels[r][k]-levels[s][k] for k in "XZ")) for s in objects] for r in ranges]
# Retain two cheapest distinct completions per subset, with no prior on scene order.
@functools.lru_cache(None)
def match(mask):
    i=mask.bit_count()
    if i==len(objects):return [(0,())]
    return sorted((cost[i][j]+tail,(j,)+path) for j in range(12) if not mask&(1<<j)
                  for tail,path in match(mask|(1<<j)))[:2]
best,second=match(0)
assert best[0]<second[0] and best[1]==tuple(range(12))
rows=[]
for i,row in enumerate(cost):
    near=sorted(range(12),key=row.__getitem__)
    rows.append(dict(rangeId=ranges[i],candidateGate=19+2*i,reaction=20+2*i,binding=objects[i],
        nearest=objects[near[0]],distanceXZ=round(row[i],6),nearestMargin=round(row[near[1]]-row[near[0]],6),
        dispatch="OPEN",reset="OPEN"))
record=dict(quest=n,source=digest,registered=False,live=False,method="INFERRED XZ bijection",
    best=best,second=second,rows=rows)
print(best,second,[(i,r["nearestMargin"]) for i,r in enumerate(rows) if r["nearest"]!=r["binding"] or r["nearestMargin"]<.01])
(here/"verified.json").write_bytes((json.dumps(record,indent=2)+"\n").encode())
