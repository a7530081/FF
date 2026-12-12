"""Audit exact placed job-quest objects and native IsAcceptEvent predicates without executing game scripts."""
from collections import Counter
from pathlib import Path
import hashlib, importlib.util, json, re
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
ROOT=HERE.parents[3]
def mod(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj);return obj
item=mod(HAND/"job-item-steps/audit.py","itemaudit")
battle=mod(HAND/"job-battle-steps/audit.py","battleaudit")
def read(path):return json.loads(path.read_bytes())
def predicate(fn,seq,symbol,params):
    if not fn:return
    ops=[item.decode_ins(w) for w in fn.code]
    def named(i,name):return ops[i][3]>=256 and fn.consts[ops[i][3]-256]==name
    if [op[0] for op in ops[:5]]!=["SELF","CALL","SELF","MOVE","CALL"] or not named(0,"GetQuestId") or not named(2,"GetQuestSequence"):return
    if ops[0][:3]!=("SELF",5,0) or ops[1]!=("CALL",5,2,2) or ops[2][:3]!=("SELF",6,1) or ops[3:5]!=[("MOVE",8,5,0),("CALL",6,3,2)]:return
    for i,(op,a,b,k) in enumerate(ops[:-24]):
        if op!="GETTABLE" or a!=7 or b!=0 or not named(i,"SEQ_"+str(seq)):continue
        stage=i;cursor=i+3
        while cursor+2<len(ops) and ops[cursor][:3]==("GETTABLE",7,0) and ops[cursor+1]==("EQ",0,3,7) and ops[cursor+2][0]=="JMP":
            key=fn.consts[ops[cursor][3]-256]
            if key==symbol:break
            if key not in params or params[key]==params[symbol] or ops[cursor+2][2]<=0:return
            cursor+=3+ops[cursor+2][2]
        if cursor+20>=len(ops) or cursor+20>=stage+3+ops[stage+2][2]:continue
        s=ops[i:i+3]+ops[cursor:cursor+21]
        def localname(j,key):return named(cursor+j-3,key)
        if s[1]!=("EQ",0,6,7) or s[2][0]!="JMP" or s[3][:3]!=("GETTABLE",7,0) or not localname(3,symbol):continue
        if s[4]!=("EQ",0,3,7) or s[5]!=("JMP",0,18,0) or s[2][2]<23:continue
        if s[6][:2]!=("LOADK",7) or s[7][:3]!=("SELF",8,1) or not localname(7,"GetQuestUI8AL"):continue
        if s[8:14]!=[("MOVE",10,5,0),("CALL",8,3,2),("LE",0,7,8),("JMP",0,2,0),("LOADBOOL",9,0,0),("RETURN",9,2,0)]:continue
        if s[14][:3]!=("SELF",9,1) or not localname(14,"GetQuestBitFlag8") or s[15]!=("MOVE",11,5,0) or s[16][:2]!=("LOADK",12):continue
        if s[17]!=("CALL",9,4,2) or s[18][:3]!=("EQ",1,9) or fn.consts[s[18][3]-256] is not False:continue
        if s[19:23]!=[("JMP",0,1,0),("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),("RETURN",9,2,0)]:continue
        threshold=fn.consts[s[6][2]];bit=fn.consts[s[16][2]]
        if type(threshold) is int and 1<=threshold<=15 and type(bit) is int and 1<=bit<=8:return dict(sequencePC=i,targetPC=cursor,field="AL",threshold=threshold,bit=bit)
def build():
    defs=battle.definition()["quests"]
    actions={(r["quest"],r["sequence"]) for r in read(HAND/"job-objectives/evidence.json")}
    items={(r["quest"],r["seq"]) for r in read(HAND/"job-item-steps/evidence.json")["stages"]}
    fights={(r["quest"],r["sequence"]) for r in read(HAND/"job-battle-steps/evidence.json")["stages"]}
    scope={(q["questId"],s["seq"]) for q in defs for s in q["steps"] if s["type"]=="unresolved"}-actions
    assert len(defs)==153 and len(scope)==305
    population=scope-items-fights
    native=item.table("Quest",{q["questId"] for q in defs},[1]+list(range(50,214))+list(range(278,342))+list(range(1174,1222)))
    system=dict(item.scan("QuestSystemDefine",[0,1])).values()
    sequences={k:v for k,v in system}
    candidates=[];others=[];all_emotes={}
    for q in defs:
        qid=q["questId"]
        if qid not in native:continue
        v=native[qid];params=dict(zip(v[1:51],v[51:101]))
        emotes={k:val for k,val in params.items() if re.fullmatch(r"EMOTE\d+",k)}
        src=read(ROOT/f"data/story/scenes/{qid}.json")
        raw=(ROOT.parent/"nj4h96"/src["source"]["raw"]).read_bytes()
        assert len(raw)==src["source"]["bytes"] and v[0]==src["nativeId"]
        fn=item.functions(raw)
        if emotes:all_emotes[qid]=emotes
        story=read(ROOT/f"data/story/quests/quests/{qid}.json")["objectives"]
        for s in q["steps"]:
            seq=s["seq"]
            if (qid,seq) not in population:continue
            ts=[t for t in story["todos"] if t["completesSeq"]==seq]
            txt=" ".join(t["text"] for t in ts)
            targets=[(t,a) for t in ts for a in t["targets"] if a["kind"]=="EObj"]
            if not targets and not re.search("情感動作|表情動作|調查|張望|指定地點",txt):continue
            row=dict(quest=qid,seq=seq,job=q["job"],text=txt,nodes=[])
            for t,a in targets:
                obj=a["id"];idx=t["index"]
                assert v[229+idx]==seq and v[253+idx]==t["qty"]
                slots=[i for i in range(64) if v[101+i]==seq and v[165+i]==obj]
                listeners=[x for stage in story["sequences"] if stage["seq"]==seq for x in stage["listeners"] if x["id"]==obj and x["todoIndex"]==idx]
                nodes=[p for p in t["levelDetails"] if p and p["levelType"]==45 and p["object"]==obj and p["levelId"] in t["levels"]]
                symbols=[k for k,n in params.items() if re.fullmatch(r"EOBJECT\d+",k) and n==obj]
                branch=predicate(fn.get("IsAcceptEvent"),seq,symbols[0],params) if len(symbols)==1 else None
                n=dict(target=obj,todo=idx,slots=slots,levelRows=t["levels"],placements=[(p["levelId"],p["territoryId"]) for p in nodes],symbol=symbols,predicate=branch,listener=bool(listeners))
                row["nodes"].append(n)
            emoteText="情感動作" in txt or "表情動作" in txt
            if emoteText:
                assert emotes=={"EMOTE0":140} and txt.count("默哀")==1
                row["emote"]=140
            if any(n["predicate"] and n["slots"] and n["listener"] and len(n["placements"])==1 for n in row["nodes"]) and sequences.get(f"SEQ_{seq}")==seq:
                row["hook"]="IsAcceptEvent";row["sha256"]=hashlib.sha256(raw).hexdigest();candidates.append(row)
            else:others.append(row)
    assert all_emotes=={68454:{"EMOTE0":140}} and item.table("Emote",{140},[0])[140]==["默哀"]
    levels={l for r in candidates for n in r["nodes"] for l,z in n["placements"]}
    nativelevel=mod(ROOT/"work/codex/arr-base/quest-battle-coverage/audit.py","questnative").native("Level",levels,{"Type","Object","Territory"})
    for r in candidates:
        for n in r["nodes"]:
            for l,z in n["placements"]:assert nativelevel[l]=={"Type":45,"Object":n["target"],"Territory":z}
    return dict(initial=305,afterOtherLayers=len(population),emoteParameters=all_emotes,eligible=candidates,open=others,otherSteps=len(population)-len(candidates)-len(others))

if __name__=="__main__":
    data=build()
    (HERE/"evidence.json").write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n","utf8")
    print(data["afterOtherLayers"],len(data["eligible"]),len(data["open"]),data["otherSteps"])
