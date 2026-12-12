from pathlib import Path
import json,sys
here=Path(__file__).resolve().parent
if not __debug__:raise RuntimeError()
sys.path.insert(0,str(here.parents[1]/"systems/solo-round2"))
import native
cols=['Name','Id','IssuerStart','IssuerLocation','JournalGenre','ClassJobLevel[0]','Expansion','SystemReward[0]','SystemReward[1]']+[f'PreviousQuest[{i}]' for i in range(3)]
table=native.rows('Quest',cols)
raw=native.rows("MountFlyingCondition",["Quest"],{2})[2]["Quest"]
assert raw==66060
old,new=table[raw],table[70058]
assert old["Name"]==new["Name"] and old["ClassJobLevel[0]"]==new["ClassJobLevel[0]"]==50
assert old["PreviousQuest[0]"]==new["PreviousQuest[0]"]==69409
assert old["IssuerLocation"]==old["JournalGenre"]==0 and new["IssuerLocation"]==4270118
assert native.rows("Level",["Type","Object"],{4270118})[4270118]==dict(Type=8,Object=new["IssuerStart"])
chain=json.loads((here.parents[3]/"data/story/msq/chain.json").read_bytes())
route={}
for city in ["uldah","gridania","limsa"]:
    path=chain["routes"][city]
    assert path.count(70058)==1 and raw not in path
    j=path.index(70058)
    route[city]=dict(index=j,neighbors=path[j-1:j+2])
assert [q["id"]for q in chain["quests"] if q["id"] in {raw,70058}]==[70058]
rows={}
for q in [66060,70058]:
    links=sorted(i for i,x in table.items() if q in [x[c]for c in cols[-3:]])
    rows[q]=dict(native=table[q],references=links)
assert 66711 in rows[70058]["references"] and 66711 not in rows[66060]["references"]
report=dict(base="b7304c6e",registered=False,live=False,mountRow2=raw,candidate=70058,routes=route,quests=rows)
(here/"verified.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=1)+"\n").encode())
print(route,[len(x["references"])for x in rows.values()])
