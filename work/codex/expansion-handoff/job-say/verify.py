from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="395455d0"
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
 if (n,s['seq']) not in [(67594,1),(68757,7)]:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")


 seq=s["seq"]
 r=ops["IsAcceptSayEvent"]
 assert not k["enabled"] and len(r)==37
 assert [r[i][3] for i in (0,2,5,7,13,16,20)]==["GetQuestId","GetQuestSequence","GetBaseId",f"SEQ_{seq}","CompareString","COMPARE_STRING_INCLUDE","GetQuestBitFlag8"]
 assert r[8]==("EQ",0,5,7) and r[11]==("EQ",0,6,7) and r[18]==("EQ",0,7,True)
 assert r[22]==("LOADK",10,1,0) and r[24]==("EQ",0,7,False)
 assert [r[i][2] for i in (9,12,19,25)]==[33,33,30,30]
 assert r[26]==("LOADBOOL",7,1,0) and r[28]==("RETURN",7,3,0)
 assert r[30]==r[33]==("LOADBOOL",7,0,0)
 obj=tab[r[10][3]]
 assert r[27][3]==f"SAY_SEQ{seq}_{r[10][3]}_0" and obj==s["targetEobj"][0]["eobjId"]
 textpath=(short.m.ARCH/src['textSheet']).resolve()
 assert (short.m.ARCH/"tables/quest").resolve() in textpath.parents and textpath.suffix==".json"
 textid,word=next((i,v)for i,key,v in json.loads(textpath.read_bytes())["rows"]if key==r[15][3])
 todo,=s["todos"]
 assert word and "「說話」頻道" in todo["text"] and "含有「"+word+"」" in todo["text"]
 marker=t[f"TodoParams[{todo['index']}].ToDoLocation[0]"]
 place,=[i for i,o in lv.items() if o["Object"]==obj and o["Type"]==45]
 zone=lv[place]["Territory"]
 assert lv[marker]["Type"]==51 and lv[marker]["Territory"]==zone
 slots=[i for i in range(64) if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq and t[f"QuestListenerParams[{i}].Listener"]==obj]
 assert [t[f"QuestListenerParams[{i}].QuestUInt8A"]for i in slots]==[1,23]
 rows.append("        ("+",".join(json.dumps(x,ensure_ascii=False)for x in [n,seq,obj,zone,place,word,r[27][3]])+"),")
 proof.append(dict(identity=[n,seq],slots=slots,obj=obj,zone=zone,place=place,marker=marker,textid=textid,word=word,key=r[15][3],resultKey=r[27][3],hash=short.m.sha256(raw).hexdigest(),next=min(i["seq"]for i in k["steps"]if i["seq"]>seq)))
assert len(proof)==2
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"say.patch"
name="src/Reimagined.Runs/JobSay.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",HAND/"job-split-contacts/split.patch",HAND/"job-callback-contacts/contacts.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["routes"]==4
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
