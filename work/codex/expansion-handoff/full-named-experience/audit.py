"""Build the native dataset and verify already-recorded EXP samples, without running their source."""
import gzip,hashlib,json,struct,sys
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
GAME=ROOT.parent/"FINAL FANTASY XIV TC"
WORK=ROOT/"work/codex"
sys.path.insert(0,str(WORK/"systems/solo-round2"))
from native import rows
sys.path.insert(0,str(WORK/"sb-base/tools"))
from routes import scan,EXD
def read(p):return json.loads(p.read_bytes())

def check_trace(where):
    trace=read(where/"native_exp_executed_instructions.json")
    with (GAME/"game/ffxiv_dx11.exe").open("rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==trace["exe_sha256"]
        f.seek(60);pe=struct.unpack("<I",f.read(4))[0];f.seek(pe);assert f.read(4)==b"PE\0\0"
        h=f.read(20);count=struct.unpack_from("<H",h,2)[0]
        optional=f.read(struct.unpack_from("<H",h,16)[0]);base=struct.unpack_from("<Q",optional,24)[0]
        sections=[]
        for _ in range(count):
            sh=f.read(40);addr,size,off=struct.unpack_from("<III",sh,12);sections.append((addr,size,off))
        special=[]
        for r in trace["instructions"]:
            rva=int(r["va"],16)-base
            addr,size,off=next(s for s in sections if s[0]<=rva<s[0]+s[1])
            expected=bytes.fromhex(r["bytes"]);f.seek(off+rva-addr);actual=f.read(len(expected))
            assert expected==actual
            if r["va"] in ("0x140c64db2","0x140c64dba","0x140c64dc2"):
                special.extend(struct.unpack("<HH",actual[-4:]))
        assert special==[600,640,680,720,760,800]
    return special,dict(exeSha256=trace["exe_sha256"],instructionCount=len(trace["instructions"]))

def audit():
    directory=GAME/"FFXIV_TW73_R10_2026-12-10/modules/quest_execution/data"
    special,local=check_trace(directory)
    mapping=dict(Version="Expansion",Level="ClassJobLevel[0]",Offset="QuestLevelOffset",Factor="ExpFactor",Type="Type",Maximum="LevelMax",Tribe="BeastTribe",Reputation="BeastReputationValue",Repeat="RepeatIntervalType",RepeatFlag="QuestRepeatFlag")
    qs={i:dict(Id=i,**{k:r[n] for k,n in mapping.items()}) for i,r in rows("Quest",["Name",*mapping.values()]).items() if r["Name"]}
    pg=rows("ParamGrow",["ExpToNext","ScaledQuestXP","QuestExpModifier"],set(range(1,101)))
    tribes=[dict(Id=i,Fixed=f,Cap=c,Bonus=b) for i,(f,c,b) in scan("BeastTribe",[0,1,2])]
    bonuses=[dict(Id=i,Percent=v) for i,v in scan("BeastRankBonus",list(range(8)))]
    data=dict(Quests=list(qs.values()),Tribes=tribes,Bonuses=bonuses,Special=special,**{key:[pg[i][col] for i in range(1,101)] for key,col in [("Next","ExpToNext"),("Scaled","ScaledQuestXP"),("Mod","QuestExpModifier")]})
    tmap={t["Id"]:t for t in tribes}
    path=directory/"native_exp_cases.jsonl.gz";cases=[];seen=set()
    with gzip.open(path,"rt",encoding="utf8") as f:
        for line in f:
            r=json.loads(line);id=r["quest_id"]
            if id not in qs:continue
            level=r["current_class_level"];rank=r["beast_rank_profile"];p=r["portable"];q=qs[id]
            assert (id,level,rank) not in seen and r["passed"] and r["native_EXP"]==p["experience"]
            seen.add((id,level,rank));cases.append(dict(Id=id,Player=level,Rank=rank,XP=r["native_EXP"],Effective=p["effective_level"],Branches=p["branches"]))
            accesses=[]
            tribe=q["Tribe"]
            if tribe:accesses.append(("BeastTribe",tribe))
            if "BeastTribe cap returns literal1000" not in p["branches"]:
                accesses.append(("ParamGrow",p["effective_level"]))

                if tribe and q["Reputation"]==0 and q["Repeat"]==1 and q["RepeatFlag"]==0:
                    accesses.append(("BeastTribe",tribe))
                    if tmap[tribe]["Bonus"]:accesses.append(("BeastRankBonus",tmap[tribe]["Bonus"]))
            expected_access=[(t["table"],t["row"]) for t in r["table_accesses"]]
            assert accesses==expected_access,(id,level,accesses,expected_access)
            if "scaled_quest_xp" in p:
                grow=pg[p["effective_level"]]
                assert (p["exp_factor"],p["scaled_quest_xp"],p["quest_exp_modifier"])==(q["Factor"],grow["ScaledQuestXP"],grow["QuestExpModifier"])
    assert seen=={(id,l,r) for id,q in qs.items() if q["Factor"] for l,r in [(15,1),(60,4),(100,8)]}
    assert len(qs)==5239
    return data,cases,dict(native=local,r10Sha256=hashlib.sha256(path.read_bytes()).hexdigest(),headers={n:hashlib.sha256((EXD/(n+".exh")).read_bytes()).hexdigest() for n in ("Quest","ParamGrow","BeastTribe","BeastRankBonus")})
if __name__=="__main__":
    d,c,e=audit();print(len(d["Quests"]),len(c),e["native"])
