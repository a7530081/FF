from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="d38cfb58"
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
def setup(tree):
 shutil.copyfile(WORK/"hw-base/job-start-contacts/Fixture.cs.in",tree/"src/Reimagined.Runs/BeforeFirst.cs")
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"limited.patch"
name="src/Reimagined.Runs/BlueEligibility.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")


stack=[]
for x in json.loads((h/"job-items-sweep/verified.json").read_bytes())["stack"]:
 p=h/x["path"]
 assert hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==x["sha256LF"]
 stack.append(p)
stack.extend([h/"job-collection-report/link.patch",h/"job-eligibility/eligibility.patch",h/"class-job-identity/identity.patch",h/"job-accept-gate/accept.patch",path])
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["checks"]>=20
(HERE/"verified.json").write_bytes((json.dumps(dict(base=BASE,registered=False,live=False,identity=identity,action=action,sheet=act,aoz=3,spellNumber=1,result=result),ensure_ascii=False,indent=2)+"\n").encode())
print(result)
