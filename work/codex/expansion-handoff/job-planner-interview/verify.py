from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="a2be7f22"
if not __debug__:raise RuntimeError()
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import driver
short=b.module(HAND/"short-main")
sys.path.insert(0,str(WORK/'systems/solo-round2'))
import native
lv=native.rows('Level',['Object','Territory','Type'])
w=WORK
h=HAND
proof=[]
rows=[]
ids=[67645,67232,67646,67589,67659,67548]
qs={q["questId"]:q for q in json.loads("\n".join(l[1:]for l in (h/"job-quests/job-quests.patch").read_text(encoding="utf8").splitlines()[5:] if l.startswith("+")))["quests"]}
cat=json.loads((HAND/"job-stage-catalog/catalog.json").read_bytes())
todo=[r for r in cat if r['type']=='unresolved' and not r['capabilities']]
pairs=[(r['quest'],next(s for s in qs[r["quest"]]["steps"]if s["seq"]==r["sequence"]))for r in todo]
gaps=[]
tc=short.u.native("Quest",set(qs))
seen=[]
for n,s in pairs:
 if (n,s['seq']) not in [(68099,1)]:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")


 seq=s["seq"]
 slots=[i for i in range(64) if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]
 audit=b.module(WORK/"sb-base/68060-intro")
 local=audit.local
 name,buf,lvb,sets,layers=audit.area_layout(132)
 num=local.u32
 table=20+num(lvb,40)
 names=[local.cstr(lvb,table+num(lvb,table+4*i)) for i in range(num(lvb,44))]

 import struct,math
 path,=[p for p in names if p.endswith("/planner.lgb")]
 d,_=local.archives.read(path)
 ls=local.parse(d,True)["groups"][0]["layers"]
 marker=6877322
 m=short.u.native("Level",{marker})[marker]
 assert not k["enabled"] and lv[marker]==dict(Object=0,Territory=132,Type=51)
 assert s["todos"][0]["qty"]==3 and slots==[0,1,2,3]
 assert ops["GetTodoArgs"][13][3]==ops["IsTodoChecked"][12][3]=="GetQuestUI8AH"
 assert ops["IsTodoChecked"][15]==("LE",1,261,5) and short.m.registered(raw)["IsTodoChecked"].consts[5]==3
 for j,a in enumerate(s["targetEnpc"]):
  npc=a["enpcBaseId"]
  assert t[f"QuestListenerParams[{j}].Listener"]==npc==tab[f"ACTOR{j+1}"]
  assert t[f"TodoParams[0].ToDoLocation[{j}]"]==marker
  (layer,o),=[(l["name"],o)for l in ls for o in l.get("objects",[])if num(d,o["at"])==8 and num(d,o["at"]+48)==npc]
  place=o["id"];xyz=struct.unpack_from("<fff",d,o["at"]+12)
  assert place==[1141124,1141175,2257767][j]
  if j!=1:assert lv[place]["Object"]==npc and lv[place]["Territory"]==132
  else:assert not any(x["Object"]==npc and x["Type"]==8 for x in lv.values())
  v=ops["IsAnnounce"];i=8+21*j
  assert v[i][3]==ops["IsAcceptEvent"][8+6*j][3]==f"ACTOR{j+1}"
  assert v[i+3][2]==1 and v[i+11][3]=="GetQuestBitFlag8" and v[i+13][2]==j+1
  field=v[i+4][3][8:]
  assert field==["UI8BL","UI8AL","UI8BH"][j]
  rows.append("        ("+",".join(map(json.dumps,[n,seq,j,npc,132,place,j+1,field,1]))+"),\n")
  seen.append(dict(npc=npc,name=a["name"],layer=layer,place=place,xyz=xyz,field=field,distance=round(math.hypot(xyz[0]-m["X"],xyz[2]-m["Z"]),3)))
 assert len(seen)==3 and t["QuestListenerParams[3].Listener"]==1021871
 proof.append(dict(identity=[n,seq],contacts=seen,archive=path,marker=marker,sha=short.m.sha256(raw).hexdigest(),layoutSha=short.m.sha256(d).hexdigest()))
assert len(proof)==1
def setup(tree):
 shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
import difflib
lines=(HAND/"job-interviews/contacts.patch").read_text(encoding="utf8").splitlines()
name=lines[3][6:]
before=[x[1:]+"\n" for x in lines[5:5+int(lines[4].split("+1,")[1].split()[0])]]
after=before.copy()
def insert(anchor,added):
 i,=[j for j,line in enumerate(after)if anchor in line]
 after[i+1:i+1]=added
insert("Contacts=[",rows)
insert("var seen=p.Credited",['            if(e.Quest==68099 && e.Stage==1 && p.Counters.GetValueOrDefault("UI8AH")!=seen.Count)return -1;\n'])
insert("p.Credited=seen;",['                if(e.Quest==68099 && e.Stage==1)p.Counters["UI8AH"]=seen.Count;\n'])
path=HERE/"interview.patch"
path.write_bytes((f"diff --git a/{name} b/{name}\n"+"".join(difflib.unified_diff(before,after,"a/"+name,"b/"+name,n=1))).encode())
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",HAND/"job-split-contacts/split.patch",HAND/"job-callback-contacts/contacts.patch",HAND/"job-say/say.patch",HAND/"job-lookout/look.patch",HAND/"job-single-look/single.patch",HAND/"job-item-counts/counts.patch",HAND/"job-listener-contacts/listeners.patch",HAND/"job-escort-info/escort.patch",HAND/"job-range-rescue/link.patch",HAND/"job-drop-report/drop.patch",HAND/"job-return-targets/targets.patch",HAND/"job-trade-battle/trade.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["routes"]==6
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
