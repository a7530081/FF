from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="3d06c150"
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
for n in range(68730,68735):
 d=qs[n]
 assert d["requirements"]["previous"]==[n-1] and d["requirements"]["classJobRequired"]==36
 sym="REWARD_AOZ_ACTION_LEARNING_LV"+str(d["level"])
 link,=[tc[n][k.replace("Instruction","Arg")]for k,v in tc[n].items() if "ScriptInstruction" in k and v==sym]
 spell,=[i for i,v in links.items() if v["UnlockLink"]==link and v["ClassJob"]==36]
 scene=json.loads((WORK.parents[1]/f"data/story/scenes/{n}.json").read_bytes())
 assert any("not (p1:IsReward("+sym+"))" in x.get("condition","") for s in scene["scenes"] if s["scene"]==0 for x in s["steps"])
 steps=[]
 for s in d["steps"][1:-1]:
  seq=s["seq"]
  kind=by[n,seq]["source"] or s["type"]
  if kind=="talk":
   target,=s["targetEnpc"];args=[target["enpcBaseId"]]
  else:
   ev,=[x for x in evidence(kind) if x["identity"][:2]==[n,seq]]
   args=ev["identity"][2:]+[ev.get("enemies",[])]
  steps.append(dict(seq=seq,kind=kind,args=args))
 direct.append(dict(q=n,issuer=d["issuer"]["enpcBaseId"],report=d["receiver"]["enpcBaseId"],level=d["level"],steps=steps,spell=spell,link=link,name=links[spell]["Name"]))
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
path=HERE/"duty.patch"
def install(tree):
 setup(tree)
 (tree/"blue.json").write_bytes(json.dumps(direct).encode())
 (tree/"gates.json").write_bytes(json.dumps(gates).encode())
 name="src/Reimagined.Runs/RunService.Quests.cs"
 src=tree/name
 old=src.read_text(encoding="utf8")
 guard="""    public sealed record BlueClear(string Owner,string Actor,int Cfc,int Content,bool Cleared);
    public Func<string,string,int,BlueClear?>? ReadBlueClear { get; init; }
    private static (int Cfc,int Content) BlueDuty(int quest) => quest switch
    {
"""+ "".join("        %d => (%d,%d),\n"%(x["q"],x["cfc"],x["content"]) for x in gates)+"""        _ => (0,0)
    };
"""
 key="    public bool EnableBlueQuestProgress"
 assert old.count("questId is >=68729 and <=68734")==3
 new=old.replace(key,guard+key).replace("questId is >=68729 and <=68734","(questId is >=68729 and <=68734 || BlueDuty(questId).Cfc!=0)")
 key="            var requirement=BlueRequirement(questId);"
 new=new.replace(key,"""            var duty=BlueDuty(questId);
            if (duty.Cfc!=0)
            {
                var proof=ReadBlueClear?.Invoke(operation.OwnerId,operation.CharacterId,duty.Cfc);
                if (proof is not {Cleared:true} || proof.Owner!=operation.OwnerId || proof.Actor!=operation.CharacterId ||
                    proof.Cfc!=duty.Cfc || proof.Content!=duty.Content ||
                    q.InstanceCfcIds.Count!=1 || !q.InstanceCfcIds.Contains(duty.Cfc))
                    return Refuse("accept",questId,"blue-duty");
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
stack.extend([h/"job-collection-report/link.patch",h/"job-eligibility/eligibility.patch",h/"class-job-identity/identity.patch",h/"job-accept-gate/accept.patch",h/"job-limited-entry/limited.patch",h/"job-blue-reward/reward.patch",h/"job-blue-first/selection.patch",h/"job-blue-learning/learning.patch"])
result=driver.replay(HERE,BASE,stack,install,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["claims"]==5 and result["clears"]==4
(HERE/"verified.json").write_bytes((json.dumps(dict(base=BASE,registered=False,live=False,gear=gear,direct=gates,sha256LF=hashlib.sha256(path.read_text(encoding="utf8").encode()).hexdigest(),identity=identity,action=action,sheet=act,aoz=3,spellNumber=1,result=result),ensure_ascii=False,indent=2)+"\n").encode())
print(result)
