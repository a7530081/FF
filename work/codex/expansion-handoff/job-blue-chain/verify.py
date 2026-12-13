from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="982ebfe1"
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
qs={q["questId"]:q for q in json.loads("\n".join(l[1:]for l in (h/"job-quests/job-quests.patch").read_text(encoding="utf8").splitlines()[5:] if l.startswith("+")))["quests"]}
gaps=[]
tc=short.u.native("Quest",set(qs))
allst=json.loads((h/"job-coverage/stages.json").read_bytes())["stages"]
by={(x["quest"],x["sequence"]):x for x in allst}
battles={x["quest"]:x for x in json.loads((h/"job-battle-steps/evidence.json").read_bytes())["stages"]}

import runpy
folder=h/"job-emote-locations"

def evidence(name):return json.loads((h/name/"verified.json").read_bytes())["proof"]




import difflib

import hashlib,subprocess
identity=native.rows("ClassJob",["StartingLevel","Abbreviation","UnlockQuest"],{36})[36]
assert identity==dict(StartingLevel=1,Abbreviation="BLU",UnlockQuest=68728)
assert qs[68728]["requirements"]["previous"]==[70058] and qs[68728]["level"]==50
assert qs[68729]["requirements"]["previous"]==[68728] and qs[68729]["requirements"]["classJobRequired"]==36
job=json.loads((WORK.parents[1]/"data/jobs/generated/blu/actions.json").read_bytes())
assert job["job"]["isLimitedJob"] and job["job"]["unlockQuestId"]==68728
spells=json.loads((WORK.parents[1]/"data/jobs/reference/blu-spells.json").read_bytes())["spells"]
ex=native.Exh("AozAction")
actionByRow={i:native.read_col(ex,b,0) for p,_ in ex.pages for i,_,_,_,b in native.load_page("AozAction",p)[3] if i}
assert len(spells)==len(actionByRow)==124
assert all(actionByRow[x["aozRow"]]==x["actionId"] for x in spells)
spell,=[x for x in spells if x["actionId"]==11385]
assert spell["spellNumber"]==1 and spell["aozRow"]==3 and actionByRow[1]==11383
act=native.rows("Action",["Name","ClassJobLevel","UnlockLink","ClassJob"],{11385})[11385]
assert act==dict(Name=spell["tcName"],ClassJobLevel=1,UnlockLink=104,ClassJob=36)
assert lv[7780599]==dict(Object=1026934,Type=8,Territory=135)
action,=[x for x in json.loads((h/"job-return-complete/verified.json").read_bytes())["actions"] if x["q"]==68729]
assert action["targets"]==[[1026934,1,135,7780599]] and action["action"]==11385
assert sorted(x["itemId"] for x in qs[68728]["rewards"]["items"])==[22746,22747,24587]
rewards=native.rows("Quest",["ActionReward"],set(qs))
assert len(rewards)==len(qs)==153
ids={n:d["ActionReward"] for n,d in rewards.items() if d["ActionReward"]}
assert len(ids)==len(set(ids.values()))==34 and ids[68728]==11385 and 68729 not in ids
actions=native.rows("Action",["ClassJob","UnlockLink","ClassJobLevel"],set(ids.values()))
assert [n for n,i in ids.items() if actions[i]["UnlockLink"]!=n]==[68728]
assert [n for n,i in ids.items() if not actions[i]["ClassJob"]]==[68123]
proof=[dict(q=n,job=qs[n]["job"],action=i,**actions[i]) for n,i in sorted(ids.items())]
def setup(tree):
 (tree/"src/Reimagined.Runs/OnlyProbe.cs").write_text("""namespace Reimagined.Runs;
public sealed partial class RunService
{
    public void SetBlueLevel(Operation op,int level)=>store.Mutate(op,new{kind="test-level",level},state=>{Own(state,op).Progress["BLU"].Level=level;return true;});
    public int[] Tracks(Operation op) => store.Mutate(op,new {kind="tracks",op.CharacterId},state=>{
        var c=Own(state,op);
        var original=c.Progress[catalog.ProgressionTrack(c.SelectedJobId)];
        var b=c.Progress.GetValueOrDefault("BLU");
        return new int[]{original.Level,(int)original.Experience,b?.Level??0,(int)(b?.Experience??0)};
    });
    public int ProbeSpell(Operation op,bool enabled) =>
        store.Mutate(op,new {kind="probe-spell",op.CharacterId,enabled},state=>
            PaidBlueSpell(Own(state,op),enabled)??0);
}
""",encoding="utf8")
 shutil.copyfile(WORK/"hw-base/job-start-contacts/Fixture.cs.in",tree/"src/Reimagined.Runs/BeforeFirst.cs")
gear=native.rows("Item",["ClassJobUse","EquipSlotCategory"],{22746,22747})
assert gear=={22746:dict(ClassJobUse=36,EquipSlotCategory=13),22747:dict(ClassJobUse=36,EquipSlotCategory=17)}
assert tc[68729]["QuestParams[4].ScriptArg"]==11385
assert qs[68729]["receiver"]["enpcBaseId"]==1026937
direct=[]
links=native.rows("Action",["UnlockLink","ClassJob","Name"],set(actionByRow.values()))
import re
sequence=[*range(68730,68736),*range(69268,69274),*range(69525,69531),*range(70309,70315)]
for prior,n in zip([68729]+sequence,sequence):
 d=qs[n]
 prev=d["requirements"]["previous"]
 assert prev[0]==prior and d["requirements"]["previousJoin"]=="all" and d["requirements"]["classJobRequired"]==36
 symbols=[(v,tc[n][k.replace("Instruction","Arg")]) for k,v in tc[n].items() if "ScriptInstruction" in k and str(v).startswith("REWARD_AOZ_ACTION")]
 link=spell=0
 observed=False
 if symbols:
  (sym,link),=symbols
  spell,=[i for i,v in links.items() if v["UnlockLink"]==link and v["ClassJob"]==36]
  scene=json.loads((WORK.parents[1]/f"data/story/scenes/{n}.json").read_bytes())
  observed=any("IsReward("+sym+")" in (x.get("condition") or "") for s in scene["scenes"] if s["scene"]==0 for x in s["steps"])
  assert observed or n==70313
 steps=[]
 for s in d["steps"][1:-1]:
  seq=s["seq"]
  kind=by[n,seq]["source"] or s["type"]
  if kind=="talk":
   args=[t["enpcBaseId"] for t in s["targetEnpc"]]
   if len(args)>1:
    assert (n,seq,args)==(69527,2,[1018989,1018990]) and tc[n]["TodoParams[1].ToDoQty"]==2
    kind="pair"
  elif kind=="job-interviews":
   data=(h/"job-interviews/contacts.patch").read_text(encoding="utf8")
   args=[[int(z) for z in row.split(",")] for row in re.findall(r"\("+str(n)+","+str(seq)+r",([0-9,]+),\"UI8\w+\",\d+\)",data)]
   assert args and sorted(x[1] for x in args)==sorted(y["enpcBaseId"]for y in s["targetEnpc"])
  elif (n,seq)==(69527,4):
   ev,=[x for x in evidence("job-item-progress") if x["q"]==n and x["stage"]==seq]
   assert ev["mode"]=="trade"
   args=[ev["target"],ev["zone"],ev["place"],ev["lines"][0][0]];kind="trade"
  else:
   ev,=[x for x in evidence(kind) if x["identity"][:2]==[n,seq]]
   if kind=="job-split-contacts":args=ev["targets"]
   elif kind=="job-lookout":args=[ev[k] for k in ("slot","obj","zone","place")]
   else:args=ev["identity"][2:]+[ev.get("enemies",[])]
  steps.append(dict(seq=seq,kind=kind,args=args,next=by[n,seq]["next"]))
 direct.append(dict(q=n,prior=prior,extra=prev[1:],issuer=d["issuer"]["enpcBaseId"],report=d["receiver"]["enpcBaseId"],level=d["level"],steps=steps,spell=spell,link=link,sceneCheck=observed,name=links[spell]["Name"] if spell else None))
gates=[]
conditions=native.rows("ContentFinderCondition",["Content","ContentLinkType","Name"],{635,699,754,948})
for n in (68735,69273,69530,70314):
 d=qs[n]
 cfc=d["instances"][0]["cfcId"]
 content=tc[n]["InstanceContent[0]"]
 assert conditions[cfc]["Content"]==content and conditions[cfc]["ContentLinkType"]==1
 assert tc[n]["InstanceContentJoin"]==1 and not any(v for k,v in tc[n].items() if k.startswith("InstanceContent[") and k!="InstanceContent[0]")
 assert d["requirements"]["previous"]==[n-1] and d["requirements"]["classJobRequired"]==36
 assert [s["seq"] for s in d["steps"]]==[0,255] and d["capabilities"]==["instance-duty"]
 scenes=json.loads((WORK.parents[1]/f"data/story/scenes/{n}.json").read_bytes())["scenes"]
 def locate(method):
  result,=[s["scene"]for s in scenes if any(x["method"]==method for x in s["steps"])]
  return result
 gates.append(dict(q=n,cfc=cfc,content=content,name=conditions[cfc]["Name"],issuer=d["issuer"]["enpcBaseId"],report=d["receiver"]["enpcBaseId"],level=d["level"],acceptScene=locate("QuestAccepted"),rewardScene=locate("QuestReward")))
path=HERE/"chain.patch"
def install(tree):
 setup(tree)
 (tree/"blue.json").write_bytes(json.dumps(direct).encode())
 (tree/"gates.json").write_bytes(json.dumps(gates).encode())
 name="src/Reimagined.Runs/RunService.Quests.cs"
 src=tree/name
 old=src.read_text(encoding="utf8")
 guard="""    private static bool BlueRoute(int quest) => quest is >=68729 and <=68735 or >=69268 and <=69273 or >=69525 and <=69530 or >=70309 and <=70314;
"""
 key="    public bool EnableBlueQuestProgress"
 oldTest="(questId is >=68729 and <=68734 || BlueDuty(questId).Cfc!=0)"
 assert old.count(oldTest)==3
 new=old.replace(key,guard+key).replace(oldTest,"BlueRoute(questId)")
 key="        68730 => (114,11395),"
 assert new.count(key)==1
 new=new.replace(key,"".join("        %d => (%d,%d),\n"%(x["q"],x["link"],x["spell"]) for x in direct if x["q"]>68735 and x["link"])+key)
 key="        var (ok, reason, entry) = rules.Talk(LogOf(career), q, npc);"
 assert new.count(key)==1
 new=new.replace(key,"""        if (EnableBlueQuestProgress && questId==69527 && LogOf(career).Active.TryGetValue(questId,out var bp) &&
            bp.Seq==2 && QuestVars.Rule8(q,2) is null)
        {
            if (bp.AcceptJob!=36 || !BlueSelected(career,operation,false) || npc is not (1018989 or 1018990) ||
                q.Step(2) is not {Type:"talk"} step || !step.TargetNpcs.Order().SequenceEqual(new[]{1018989,1018990}))
                return Refuse("talk",questId,"blue-contact");
            bp.Credited??=[];
            if (!bp.Credited.Add(npc)) return Refuse("talk",questId,"already-credited");
            QuestVars.MarkTarget(q,bp,npc);
            if (bp.Credited.Contains(1018989) && bp.Credited.Contains(1018990)) QuestRules.Advance(q,bp);
            return new QuestOutcome("talk",questId,true,null,QuestRules.View(questId,bp),false,false,null,[],bp.Slot);
        }
"""+key)
 delta="".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+name,"b/"+name,n=1)).replace("\n \n","\n\n")
 if path.exists():assert path.read_text(encoding="utf8")==delta
 else:path.write_bytes(delta.encode())
 for opt in [["--check"],[]]:subprocess.run(["git","apply","--no-index","--whitespace=error-all",*opt,"-"],input=delta.encode(),cwd=tree,check=True)
 assert src.read_text(encoding="utf8")==new
stack=[]
for x in json.loads((h/"job-items-sweep/verified.json").read_bytes())["stack"]:
 p=h/x["path"]
 assert hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==x["sha256LF"]
 stack.append(p)
stack.extend([h/"job-collection-report/link.patch",h/"job-eligibility/eligibility.patch",h/"class-job-identity/identity.patch",h/"job-accept-gate/accept.patch",h/"job-limited-entry/limited.patch",h/"job-blue-reward/reward.patch",h/"job-blue-first/selection.patch",h/"job-blue-learning/learning.patch",h/"job-blue-duty/duty.patch"])
result=driver.replay(HERE,BASE,stack,install,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["claims"]==24 and result["clears"]==4
(HERE/"verified.json").write_bytes((json.dumps(dict(base=BASE,registered=False,live=False,gear=gear,direct=[x for x in direct if x['q']>68735 and x['q'] not in [69273,69530,70314]],chain=direct,sha256LF=hashlib.sha256(path.read_text(encoding="utf8").encode()).hexdigest(),identity=identity,action=action,sheet=act,aoz=3,spellNumber=1,result=result),ensure_ascii=False,indent=2)+"\n").encode())
print(result)
