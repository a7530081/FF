"""Compare prior talk targets with TC quest data, raw callbacks and R10 indexes. No game or saves."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/"multi-talk-evidence"))
import audit as previous
from exdio import Exh, load_page, read_col

core, native, ROOT, R10=previous.core,previous.native,previous.ROOT,previous.R10
FOCUS={
    67189:("ACTOR0",11,12,13,[(4,33,58),(9,42,64)]),
    68816:("ACTOR2",14,15,15,[(7,648,89),(9,929,111),(10,831,131)]),
}


def instructions(f):
    result=[]
    for word in f.code:
        op,a,b,c=native.decode_ins(word)
        if op in ("SELF","GETTABLE","EQ") and c>=256:c=f.consts[c-256]
        if op in ("LOADK","GETGLOBAL"):b=f.consts[b]
        result.append((op,a,b,c))
    return result


def exact(code,pc,*expected):
    assert code[pc:pc+len(expected)]==list(expected),(pc,code[pc:pc+len(expected)])


def check_display(f,doc,seq,count):
    code=instructions(f)
    displays={}
    sections=[x for x in doc["hooks"]["GetEventItems"]["steps"] if x["args"]]
    assert len(sections)==2
    for label,key,step in zip((f"SEQ_{seq}","SEQ_FINISH"),(seq,255),sections,strict=True):
        pc=code.index(("GETTABLE",4,0,label))
        assert step["condition"].endswith("== "+label)
        assert code[pc+1]==("EQ",0,3,4) and code[pc+2][0]=="JMP"
        start=pc+4
        cols=[]
        for index in range(count):
            reg=5+index*3
            i=start+index*5
            getter=code[i+1][3]
            assert re.fullmatch(r"GetQuestUI8[A-Z][HL]",getter)
            exact(code,i,("GETTABLE",reg,0,f"ITEM{index}"),("SELF",reg+1,1,getter),
                  ("MOVE",reg+3,2,0),("CALL",reg+1,3,2),("LOADBOOL",reg+2,0,0))
            assert step["args"][3*index:3*index+3]==[
                {"define":f"ITEM{index}"},{"expr":f"p1:{getter}(p0:GetQuestId())"},False]
            cols.append(getter[8:])
        assert len(set(cols))==count and len(step["args"])==3*count
        exact(code,start+count*5,("RETURN",5,count*3+1,0))
        displays[key]=cols
    return displays


def check_trade(get,doc,actor,trade,reward,completion,seq,n):
    f=get("getNpcTradeItemInfo")
    code=instructions(f)
    last=len(code)-1
    for k in range(seq+1):
        pc=3+k*4
        exact(code,pc,("GETTABLE",6,0,f"SEQ_{k}"),("EQ",0,2,6),("JMP",0,1,0),("JMP",0,last-pc-4,0))
    pc=3+4*(seq+1)
    exact(code,pc,("GETTABLE",6,0,"SEQ_FINISH"),("EQ",0,2,6),("JMP",0,last-pc-3,0),
          ("GETTABLE",6,0,actor),("EQ",0,3,6),("JMP",0,last-pc-6,0))
    for slot in range(n):
        start=pc+6+17*slot
        exact(code,start,("NEWTABLE",6,14,0),("GETTABLE",7,0,f"ITEM{slot}"),("LOADK",8,1,0),
              ("LOADBOOL",9,0,0),*[("LOADK",j,0,0) for j in range(10,21)],("SETLIST",6,14,1))
        op,a,b,c=code[start+16]
        assert (op,a,c)==("SETTABLE",5,6) and b>=256 and f.consts[b-256]==slot+1
    exact(code,last-2,("GETTABLE",6,5,1),("RETURN",6,2,0),("RETURN",0,1,0))
    step=doc["hooks"]["getNpcTradeItemInfo"]["steps"][0]
    assert step["condition"].endswith("== SEQ_FINISH and p3 == "+actor)
    assert all(f"{j+1}={{1=ITEM{j}, 2=1, 3=false" in step["args"][0]["expr"] for j in range(n))
    table=instructions(get("GetNpcTradeItems"))
    assert ("LOADK",4,n,0) in table and len([x for x in table if x[3]=="getNpcTradeItemInfo"])==2
    def scene(no):return get(f"OnScene{no:05}")
    f=scene(trade)
    ops=instructions(f)
    pc=ops.index(("SELF",6,0,"NpcTrade"))
    exact(ops,pc-17,("LOADK",5,n,0),("LOADK",6,1,0),("MOVE",7,5,0),("LOADK",8,1,0),
          ("FORPREP",6,11,0),("SELF",10,0,"SetNpcTradeItem"),("MOVE",12,9,0),("GETGLOBAL",13,"unpack",0),
          ("SELF",14,0,"getNpcTradeItemInfo"),("MOVE",16,9,0),("MOVE",17,4,0),("SELF",18,2,"GetBaseId"),
          ("CALL",18,2,0),("CALL",14,0,0),("CALL",13,0,0),("CALL",10,0,1),("FORLOOP",6,-12,0),
          ("SELF",6,0,"NpcTrade"),("GETTABLE",8,0,"NPC_TRADE_INVENTORY_MODE_EVENT"),("LOADNIL",9,10,0),
          ("MOVE",11,5,0),("CALL",6,6,2),("EQ",0,6,1),("JMP",0,2,0),("RETURN",6,2,0))
    assert native.decode_ins(f.code[pc+5])[3]>=256
    projected=next(x for x in doc["scenes"] if x["scene"]==trade)
    line,=[s for s in projected["steps"] if s["method"]=="NpcTrade"]
    assert line["args"]==[{"define":"NPC_TRADE_INVENTORY_MODE_EVENT"},None,None,n]
    pay=instructions(scene(reward))
    mark=pay.index(("SELF",3,0,"QuestReward"))
    exact(pay,mark+3,("CALL",3,4,3),("TEST",3,0,0))
    cancel=pay.index(("SELF",5,0,"CancelNpcTrade"))
    assert pay[mark+5]==("JMP",0,cancel-mark-6,0)
    end=instructions(scene(completion))
    finish=end.index(("SELF",5,0,"QuestCompleted"))
    if reward==completion:
        assert finish==mark+6
    else:
        assert not any(x[3]=="QuestCompleted" for x in pay)
        exact(end,8,("SELF",4,0,"PlayCutScene"),("GETTABLE",6,0,"CUT_SCENE_N_02"),("CALL",4,3,1),
              ("SELF",4,0,"EndCutScene"),("CALL",4,2,1))
    return dict(tradePC=pc,rewardPC=mark,cancelPC=cancel,completePC=finish)


def text_rows(raw):
    sheet=raw["text"]["sheet"]
    assert re.fullmatch(r"quest/\d+/[a-zA-Z0-9_]+",sheet)
    h=Exh(sheet)
    assert h.cols==[(0,0),(0,4)]
    result={}
    for page,_ in h.pages:
        for idx,_,_,_,body in load_page(sheet,page)[3]:
            start=h.dsz+struct.unpack_from(">I",body,4)[0]
            result[idx]=(read_col(h,body,0),body[start:body.index(b"\0",start)])
    return result


def acquisition(q,p,slot,item,name,get,text,raw):
    scene,pc,line=FOCUS[q][4][slot]
    f=get(f"OnScene{scene:05}")
    ops=instructions(f)
    key,data=text[line]
    native_text=data.replace(b"\x02\x10\x01\x03",b"\n").decode("utf8")
    label="system" if q==68816 else "dialogue"
    project,=[r for r in raw["text"][label] if r["row"]==line]
    assert native_text==project["text"] and key.endswith("_"+project["key"])
    assert ops[pc][0]=="GETTABLE" and ops[pc][3]==key and ops[-1]==("RETURN",0,1,0)
    assert all(r[0]!="RETURN" or r[2]==1 for r in ops)
    todo,=[t for t in raw["objectives"]["todos"] if t["index"]==p["todo"]]
    npc,=[t["name"] for t in todo["targets"] if t["id"]==p["npc"]]
    if q==68816:
        assert npc in native_text and name.removeprefix("話題") in native_text and "獲得了話題" in native_text
        assert ops[pc-1][3]=="SystemTalk" and ops[pc-3][3]=="DisableSceneSkip" and ops[pc+3][3]=="EnableSceneSkip"
        basis="explicit-topic-message"
    else:
        assert ops[pc-3][3]=="Talk" and "拿" in native_text
        assert "ACTION_TIMELINE_EVENT_ITEM" in [op[3] for op in ops[pc:]]
        assert name.split("的")[0] in todo["text"] and npc in todo["text"]
        # Exact native EventItem SeString payload for this one journal row.
        assert b"\x02\x28\x11\xff\x0aEventItem\xf6"+item.to_bytes(3,"big")+b"\x01\x03" in text[2][1]
        basis="inferred-guild-and-journal"
    return dict(item=item,name=name,amount=1,npc=p["npc"],npcName=npc,level=p["level"],territory=p["layout"]["Territory"],
                talk=p["counter"],scene=scene,line=line,pc=pc,key=key,basis=basis)


def collect():
    original=core.read(HERE.parent/"multi-talk-evidence/verified.json")
    checked=previous.audit()
    assert original==json.loads(json.dumps(checked))
    groups=checked["results"]
    ids=set(groups)
    assert len(ids)==12
    fields=core.fields()+[f"QuestListenerParams[{i}].ItemBool" for i in range(64)]
    quests=core.rows("Quest",fields,ids)
    events={i:r for i,r in core.rows("EventItem",["Quest","Singular","Action","StackSize"]).items() if r["Quest"] in ids}
    assert len(events)==5 and {e["Quest"] for e in events.values()}==set(FOCUS)
    hashes={v["digest"] for v in groups.values()}
    callbacks={}
    with gzip.open(R10/"quests/data/quest_callback_contracts.jsonl.gz","rt",encoding="utf8") as stream:
        for line,s in enumerate(stream,1):
            record=json.loads(s)
            if record["raw_sha256"] in hashes:
                callbacks[record["raw_sha256"],record["member"]]=(line,record)
    progress={r["quest_id"]:r for _,r in previous.refs("quest_execution/data/quest_progress_execution.jsonl.gz",FOCUS)}
    results={}
    for q,g in sorted(groups.items()):
        raw=core.read(ROOT/f"data/story/quests/quests/{q}.json")
        doc=core.read(ROOT/f"data/story/scenes/{q}.json")
        original_bytes=(previous.RAW/doc["source"]["raw"]).read_bytes()
        assert sha256(original_bytes).hexdigest()==g["digest"]
        fs={f.path:f for f in native.iter_protos(native.parse(original_bytes))}
        lines={}
        def get(key):
            f,=native.registered(fs,key)
            line,r=callbacks[g["digest"],key]
            assert r["function_prototype_path"]==f.path.replace(".","/")
            assert r["instruction_bytes_sha256"]==sha256(struct.pack("<"+"I"*len(f.code),*f.code)).hexdigest()
            lines[key]=line
            return f
        row=quests[q]
        assert not any(row[f"QuestListenerParams[{i}].ItemBool"] for i in range(64))
        methods=sorted({str(c) for f in fs.values() for op,_,_,c in instructions(f) if op=="SELF"
                        and any(v in str(c).lower() for v in ("item","trade","inventory","give"))})
        result=dict(name=g["name"],seq=g["seq"],people=len(g["people"]),digest=g["digest"],
                    progressLine=g["r10Line"],bindingLine=g["questBindingLine"],itemMethods=methods)
        results[q]=result
        if q not in FOCUS:
            assert not methods and not raw["itemsUsed"] and not native.registered(fs,"GetEventItems")
            result["scope"]="no-item-evidence"
            continue
        actor,trade,reward,complete,targets=FOCUS[q]
        assert g["next"]==255 and len(g["people"])==len(targets)
        assert all(step["native_server_mutation_commands"] is None for step in progress[q]["steps"])
        assert "NpcTrade" in methods and "CancelNpcTrade" in methods
        params={row[f"QuestParams[{i}].ScriptInstruction"]:row[f"QuestParams[{i}].ScriptArg"] for i in range(50)}
        receiver=row["TargetEnd"]
        assert receiver==params[actor]==raw["target"]["id"]
        end,=[i for i in range(24) if row[f"TodoParams[{i}].ToDoCompleteSeq"]==255]
        loc=row[f"TodoParams[{end}].ToDoLocation[0]"]
        where=core.rows("Level",["Object","Type","Territory"],{loc})[loc]
        assert where["Object"]==receiver and where["Type"]==8 and raw["target"]["placement"]["levelId"]==loc
        show=check_display(get("GetEventItems"),doc,g["seq"],len(targets))
        proof=check_trade(get,doc,actor,trade,reward,complete,g["seq"],len(targets))
        text=text_rows(raw)
        items=[]
        for n,p in enumerate(g["people"]):
            item=params[f"ITEM{n}"]
            info=events[item]
            assert info["Quest"]==q and info["StackSize"]==1 and not info["Action"]
            assert raw["itemsUsed"][n]==dict(instruction=f"ITEM{n}",eventItemId=item,name=info["Singular"])
            x=acquisition(q,p,n,item,info["Singular"],get,text,raw)
            x.update(early=show[g["seq"]][n],late=show[255][n])
            items.append(x)
        assert {x["item"] for x in items}=={i for i,r in events.items() if r["Quest"]==q}
        assert not set(show[g["seq"]])&{p["counter"] for p in g["people"]}
        result.update(scope="require-host-receipts",items=items,trade=trade,reward=reward,complete=complete,
                      receiver=receiver,receiverName=raw["target"]["name"],level=loc,territory=where["Territory"],
                      pcs=proof,callbackLines=lines,textSheet=raw["text"]["sheet"])
    return results
