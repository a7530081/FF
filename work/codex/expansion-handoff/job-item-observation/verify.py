from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="ccac7b84"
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

cov=json.loads((h/"job-chain-audit/coverage.json").read_bytes())["rows"]
acts={(r['q'],r['s']):r for r in json.loads((h/"job-return-complete/verified.json").read_bytes())["actions"]}
import runpy,hashlib
audit=runpy.run_path(str(h/'job-item-steps/audit.py'))
for n in [69611,70393]:
 sc=json.loads(Path(f'data/story/scenes/{n}.json').read_bytes())
 raw=(Path.cwd().parent/"nj4h96"/sc["source"]["raw"]).read_bytes()
 fs=audit['functions'](raw)
 seq,item,output,zone,slots=(2,2003077,2003078,148,[25,30,41,46]) if n==69611 else (3,2003559,2003502,613,[47,42,58,63])
 f=fs["GetEventItems"]
 fields=[]
 params={v:tc[n][k.replace("Instruction","Arg")] for k,v in tc[n].items() if k.endswith(".ScriptInstruction") and v}
 for pc,ident in zip(slots,[item,output,item if n==69611 else 2003501,output]):
  a,b=[audit["decode_ins"](w)for w in f.code[pc:pc+2]]
  assert a[0]=="GETTABLE" and b[0]=="SELF" and params[f.consts[a[3]-256]]==ident
  fields.append(f.consts[b[3]-256].removeprefix("GetQuest"))
 assert fields==(["UI8CH","UI8CL","UI8BH","UI8BL"] if n==69611 else ["UI8DL","UI8DH","UI8BH","UI8BL"])

 f=fs["IsEventItemUsable"]
 code=[audit["decode_ins"](w) for w in f.code]
 targets=[]
 active=False
 for i,(op,a,b,c) in enumerate(code):
  if op!="GETTABLE" or c<256:continue
  symbol=f.consts[c-256]
  if symbol.startswith("SEQ_"):active=symbol==f"SEQ_{seq}"
  if not active or not symbol.startswith(("ENEMY","EOBJECT")):continue
  layout=symbol.startswith("ENEMY")
  assert code[i+1]==("EQ",0,7 if layout else 6,8)
  assert params[f.consts[code[i+3][3]-256]]==item and code[i+4]==("EQ",0,3,8)
  bit=0
  if layout:
   assert code[i+6:i+8]==[("LOADBOOL",8,1,0),("RETURN",8,2,0)]
   row=lv[params[symbol]]
   assert row["Territory"]==zone and row["Type"]==9
  else:
   assert f.consts[code[i+6][3]-256]=="GetQuestBitFlag8" and f.consts[code[i+10][3]-256] is False
   bit=f.consts[code[i+8][2]]
  obj=params[symbol]
  targets.append([obj,bit,i])
  rows.append(f"        ({n},{seq},{zone},{item},{obj}) => {bit},")
 assert len(targets)==(4 if n==69611 else 16)
 proof.append(dict(q=n,seq=seq,zone=zone,item=item,output=output,targets=targets,fields=fields,pc=slots,sha256=hashlib.sha256(raw).hexdigest()))
path=driver.patch(HERE,"observation.patch","JobItemObservation.cs.in",rows)
def setup(tree):(tree/"cases.json").write_bytes(json.dumps(proof).encode())
result=driver.replay(HERE,BASE,[path],setup)
assert result["targets"]==20
(HERE/"verified.json").write_bytes((json.dumps(dict(base=BASE,live=False,proof=proof,result=result,sha256LF=hashlib.sha256(path.read_text(encoding="utf8").encode()).hexdigest()),indent=2)+"\n").encode())
print(result)
