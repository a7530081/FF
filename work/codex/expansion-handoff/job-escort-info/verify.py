from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="59c876ea"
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
import struct,math
audit=b.module(WORK/"sb-base/68060-intro")
_,buf,_,_,layers=audit.area_layout(130)
layout=[(l["name"],o["id"],audit.local.u32(buf,o["at"]+48),struct.unpack_from("<fff",buf,o["at"]+12))for l in layers for o in l.get("objects",[])if audit.local.u32(buf,o["at"])==8]
loc=short.u.native("Level",{10208150,10208290,10208291})
for n,s in pairs:
 if (n,s['seq']) not in [(70385,6),(70385,7),(70385,8)]:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")


 seq=s["seq"]
 slots=[i for i in range(64) if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]

 actor=f"ACTOR{seq+1}"
 obj=tab[actor]
 slot,=[i for i in slots if t[f"QuestListenerParams[{i}].Listener"]==obj]
 (layer,place,_,xyz),=[x for x in layout if x[2]==obj]
 marker=t[f"TodoParams[{seq-1}].ToDoLocation[0]"]
 m=loc[marker]
 dist=math.hypot(xyz[0]-m["X"],xyz[2]-m["Z"])
 assert not k["enabled"] and lv[marker]["Territory"]==130 and t[f"QuestListenerParams[{slot}]."+("AcceptBool" if seq==6 else "ItemBool")]
 assert s["todos"][0]["qty"]==1 and tab["ACTOR7"]==1046345
 assert ops["IsTodoChecked"][12+(seq-1)*11][3]=="GetQuestUI8AL"
 if seq==7:
  assert layer=="QST_ENPC_TEST" and place==4191868 and not any(o["Object"]==obj for o in lv.values())
 else:assert lv[place]["Object"]==obj and lv[place]["Type"]==8
 if seq==6:
  assert "同行" in s["todos"][0]["text"] and marker==place and slots==[16]
 else:
  assert lv[marker]["Type"]==51 and obj!=tab["ACTOR7"]
  for f in ("IsAcceptEvent","IsAnnounce"):
   v=ops[f]
   i,=[i for i,x in enumerate(v)if x[3]==f"SEQ_{seq}"]
   assert v[i+3][3]==actor and v[i+7][3]=="GetQuestUI8AL" and v[i+14][3]=="GetQuestBitFlag8"
   assert v[i+6][2]==v[i+16][2]==1 and v[i+18][3] is False and v[i+24][3]=="ACTOR7"
  v=ops["IsQualified"]
  i=33 if seq==7 else 50
  assert [v[i+j][3]for j in (0,3,6,7,14)]==[f"SEQ_{seq}",actor,"IsQuestEffect","EFFECT0","QUALIFICATION_STATUS"]
  assert v[i+13][0]=="LOADBOOL" and v[i+13][2]==0
 row=[n,seq,slot,obj,place,marker]
 rows.append("        ("+",".join(map(str,row))+"),")
 proof.append(dict(identity=row,layer=layer,xyz=xyz,distance=round(dist,3),hash=short.m.sha256(raw).hexdigest(),next=min(i["seq"]for i in k["steps"]if i["seq"]>seq)))
assert len(proof)==3
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"escort.patch"
name="src/Reimagined.Runs/JobEscortInfo.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",HAND/"job-split-contacts/split.patch",HAND/"job-callback-contacts/contacts.patch",HAND/"job-say/say.patch",HAND/"job-lookout/look.patch",HAND/"job-single-look/single.patch",HAND/"job-item-counts/counts.patch",HAND/"job-listener-contacts/listeners.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["routes"]==1
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
