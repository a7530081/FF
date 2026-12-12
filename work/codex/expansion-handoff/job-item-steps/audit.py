"""Static TC Quest/EventItem/scene audit, limited to new-job objectives not covered by the action layer."""
from collections import Counter,defaultdict
from pathlib import Path
import gzip
import hashlib
import json
import re
import subprocess
import sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path[:0]=[str(ROOT/"tools/story"),str(ROOT/"work/codex/sb-base/tools")]
from luab_decode import decode_ins,iter_protos,parse
from routes import EXD,Exh,load_page,read_col,scan
BASE="870d82a51661b860d715dbdb10ec96b18753f7b2"

def j(a):return json.dumps(a,ensure_ascii=False,indent=1)+"\n"
def pinned(name):return subprocess.check_output(["git","show",BASE+":"+name],cwd=ROOT)
def table(name,ids,cols):
    h=Exh(name)
    return {q:[read_col(h,b,c) for c in cols] for start,_ in h.pages for q,_,_,_,b in load_page(name,start)[3] if q in ids}

def functions(raw):
    named={}
    for parent in iter_protos(parse(raw)):
        for pc,word in enumerate(parent.code[1:],1):
            op,reg,idx,_=decode_ins(parent.code[pc-1])
            cmd,_,key,val=decode_ins(word)
            if op=="CLOSURE" and cmd=="SETTABLE" and key>=256 and val==reg:
                named[parent.consts[key-256]]=parent.protos[idx]
    return named

def stage_parts(fn):
    code=[decode_ins(w) for w in fn.code]
    stage=None;target=None
    for i,(op,a,b,c) in enumerate(code):
        if op!="GETTABLE" or b!=0 or c<256:continue
        ident=fn.consts[c-256]
        if re.fullmatch(r"SEQ_(?:\d+|FINISH|OFFER)",str(ident)):
            stage=i
            target=None
        if re.fullmatch(r"(?:ACTOR|EOBJECT|ENEMY)\d+",str(ident)):
            target=i
        if re.fullmatch(r"ITEM\d+",str(ident)):
            assert stage is not None and target is not None
            yield code,stage,target,i

def jump(code,i):
    assert code[i][0]=="JMP"
    return i+1+code[i][2]

def outer_slot_count(fn,seq,symbol):
    c=[decode_ins(w) for w in fn.code]
    stage=None
    for i,(op,a,b,k) in enumerate(c):
        if op!="GETTABLE" or b!=0 or k<256:continue
        n=fn.consts[k-256]
        if n.startswith("SEQ_"):stage=n
        if n==symbol and stage==seq:
            assert c[i+1]==("EQ",0,2,4) and c[i+3][:2]==("LOADK",4)
            assert c[i+6]==("MOVE",7,4,0) and c[i+8][0]=="FORPREP"
            assert c[i+10][:3]==("SELF",11,0) and fn.consts[c[i+10][3]-256]=="getNpcTradeItemInfo"
            assert c[i+11:i+15]==[("MOVE",13,9,0),("MOVE",14,1,0),("MOVE",15,2,0),("CALL",11,5,2)]
            return fn.consts[c[i+3][2]]
    raise ValueError((seq,symbol))

def audit():
    defs=pinned("work/codex/expansion-handoff/job-quests/job-quests.patch").decode("utf8").splitlines()
    quests=json.loads("\n".join(x[1:] for x in defs if x.startswith("+") and not x.startswith("+++")))["quests"]
    actions=json.loads(pinned("work/codex/expansion-handoff/job-objectives/evidence.json"))
    old={(r["quest"],r["sequence"]) for r in actions}
    scope={(q["questId"],s["seq"]):s for q in quests for s in q["steps"] if s["type"]=="unresolved" and (q["questId"],s["seq"]) not in old}
    assert len(quests)==153 and len(scope)==305
    qs={q["questId"] for q in quests}
    vals=table("Quest",qs,[1]+list(range(50,214))+list(range(278,342))+list(range(1174,1222)))
    names={i:r[0] for i,r in scan("EventItem",[0])}
    folder=EXD.parents[2]/"FFXIV_TW73_R10_2026-12-10"
    leads=defaultdict(list)
    with gzip.open(folder/"modules/quest_execution/data/objective_gates.jsonl.gz","rt",encoding="utf8") as gz:
        for line in gz:
            h=json.loads(line)
            if h.get("quest_id") in qs:
                leads[h["quest_id"],h.get("sequence")].append(h)
    stages={};opens=[];seen=Counter()
    for q in quests:
        id=q["questId"];v=vals[id]
        scene=json.loads((ROOT/f"data/story/scenes/{id}.json").read_bytes())
        src=scene["source"];raw=(ROOT.parent/"nj4h96"/src["raw"]).read_bytes()
        assert scene["nativeId"]==v[0] and len(raw)==src["bytes"]
        funcs=functions(raw);params=dict(zip(v[1:51],v[51:101]))
        for hook in ("getNpcTradeItemInfo","IsEventItemUsable"):
            fn=funcs.get(hook)
            if not fn:continue
            seen[hook]+=1
            trade=hook.startswith("get")
            if trade:
                outer=funcs["GetNpcTradeItems"]
                trade_scenes=[n for n,x in funcs.items() if n.startswith("OnScene") and
                              {"NpcTrade","SetNpcTradeItem","getNpcTradeItemInfo","NPC_TRADE_INVENTORY_MODE_EVENT"}<=set(x.consts)]
                assert trade_scenes
            else:
                assert [fn.consts[decode_ins(fn.code[i])[3]-256] for i in (0,2,5,7)]==["GetQuestId","GetQuestSequence","GetBaseId","GetLayoutId"]
            for c,sp,tp,i in stage_parts(fn):
                seq_name=fn.consts[c[sp][3]-256];actor=fn.consts[c[tp][3]-256];symbol=fn.consts[c[i][3]-256]
                item=params[symbol];target=params[actor]
                if not seq_name[4:].isdigit():
                    opens.append(dict(quest=id,sequence=seq_name,symbol=actor,item=item,reason="finish hook outside unresolved numeric stages"));continue
                seq=int(seq_name[4:]);key=(id,seq)
                if key not in scope:
                    opens.append(dict(quest=id,sequence=seq,reason="not in remaining stage scope"));continue
                todo,=scope[key]["todos"]
                assert v[229+todo["index"]]==seq and v[253+todo["index"]]==todo["qty"] and names[item]
                listener=[x for x in range(64) if v[101+x]==seq and v[165+x]==target]
                if actor.startswith("ENEMY") and not trade:
                    assert c[tp+1]==("EQ",0,7,8) and c[i+1]==("EQ",0,3,8)
                    opens.append(dict(quest=id,sequence=seq,item=item,layout=target,reason="layout target alternative; native on-use transition unproven"));continue
                assert listener
                if trade:
                    assert c[sp+1]==("EQ",0,2,6) and c[tp+1]==("EQ",0,3,6) and jump(c,sp+2)>i and jump(c,tp+2)>i
                    assert c[i-1]==("NEWTABLE",6,14,0) and c[i][:3]==("GETTABLE",7,0) and c[i+1][:2]==("LOADK",8)
                    qty=fn.consts[c[i+1][2]]
                    assert type(qty) is int and qty>0 and c[i+2]==("LOADBOOL",9,0,0)
                    for n in range(3,14):assert c[i+n][:2]==("LOADK",7+n) and fn.consts[c[i+n][2]]==0
                    assert c[i+14]==("SETLIST",6,14,1) and c[i+15][:2]==("SETTABLE",5)
                    slot=fn.consts[c[i+15][2]-256]
                    total=outer_slot_count(outer,seq_name,actor)
                    mode="show" if any(x in todo["text"] for x in ("查看","展示","看一看")) else "trade"
                    bit=None
                else:
                    assert c[sp+1]==("EQ",0,5,8) and c[tp+1]==("EQ",0,6,8) and c[i+1]==("EQ",0,3,8)
                    assert jump(c,sp+2)>i and jump(c,tp+2)>i
                    assert c[i+3][:3]==("SELF",8,1) and fn.consts[c[i+3][3]-256]=="GetQuestBitFlag8"
                    assert c[i+4]==("MOVE",10,4,0) and c[i+5][:2]==("LOADK",11)
                    bit=fn.consts[c[i+5][2]]
                    assert c[i+6]==("CALL",8,4,2) and c[i+7][:3]==("EQ",1,8) and fn.consts[c[i+7][3]-256] is False
                    assert jump(c,i+8)==i+10 and c[i+9:i+12]==[("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0)]
                    mode="use";qty=1;slot=1;total=1
                s=stages.setdefault(key,dict(quest=id,job=q["job"],seq=seq,mode=mode,todo=todo["text"],todoQty=todo["qty"],
                          nodes=[],raw=src["gamePath"],sha256=hashlib.sha256(raw).hexdigest(),hook=hook,proto=fn.path,
                          tradeScenes=trade_scenes if trade else [],r10=[dict(kind=r["kind"],actor=r.get("actor_id"),item=r.get("item_id")) for r in leads[key]]))
                node=next((n for n in s["nodes"] if n["target"]==target),None)
                if node is None:
                    node=dict(target=target,symbol=actor,listenerSlots=listener,bit=bit,items=[],count=total,proof=[])
                    s["nodes"].append(node)
                node["items"].append([item,qty])
                node["proof"].append(dict(slot=slot,itemName=names[item],sequencePC=sp,targetPC=tp,itemPC=i))
    for s in stages.values():
        for n in s["nodes"]:
            assert sorted(p["slot"] for p in n["proof"])==list(range(1,n["count"]+1))
        if s["mode"]=="use" and (len(s["nodes"])!=1 or s["todoQty"]!=1 or any(o["quest"]==s["quest"] and o.get("sequence")==s["seq"] for o in opens)):
            s["mode"]="use-guard-only"
    return sorted(stages.values(),key=lambda s:(s["quest"],s["seq"])),opens,dict(seen)

def add(name,body):
    ls=body.splitlines()
    return f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(ls)} @@\n"+"".join("+"+v+"\n" for v in ls)

def build():
    stages,opens,seen=audit()
    doc=dict(base=BASE,scope=305,hooks=seen,stages=stages,openBranches=opens)
    (HERE/"evidence.json").write_text(j(doc),encoding="utf8")
    cat=[{k:s[k] for k in ("quest","seq","mode")}|{"nodes":[{k:n[k] for k in ("target","items","bit")} for n in s["nodes"]]} for s in stages]
    (HERE/"items.patch").write_text(add("job_items.py",(HERE/"rule.py").read_text("utf-8-sig"))+add("job-items.json",j(cat)),encoding="utf8",newline="\n")
    print(Counter(s["mode"] for s in stages),len(opens))
    return doc
if __name__=="__main__":build()
