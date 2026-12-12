"""Static TC evidence only. Decode archived callbacks as data, never execute them."""
from pathlib import Path
import json,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
HAND=HERE.parents[1]/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b

def collect():
    s=b.module(HAND/"short-main")
    n,t,k,line,ref,ops,tab,seqs,digest=next(s.sources([67124]))
    assert line==1589 and t["Name"]==ref["name_tc"]==k["name"] and not k["enabled"]
    assert (t["PreviousQuest[0]"],t["PreviousQuestJoin"],t["ClassJobLevel[0]"],t["ClassJobCategory0"])==(67123,1,50,142)
    assert k["requirements"]["previous"]==[67123] and k["requirements"]["previousJoin"]=="all"
    assert s.q[67125]["requirements"]["previous"]==[67124]
    assert [(p["seq"],p["type"]) for p in k["steps"]]==[(0,"accept"),(1,"interact-eobj"),(2,"unresolved"),(255,"report")]
    assert not k["steps"][2]["targetEnpc"] and not k["steps"][2]["targetEobj"]
    assert k["steps"][1]["targetEobj"][0]["eobjId"]==2005408
    assert t["IssuerStart"]==tab["ACTOR0"]==1012344 and t["IssuerLocation"]==5856592
    assert (tab["EOBJECT0"],tab["EOBJECT1"],tab["ACTOR3"])==(2005408,2005407,1012348)
    assert [seqs[x] for x in ("SEQ_1","SEQ_2","SEQ_FINISH")]==[1,2,255]
    event=s.u.native("EventSystemDefine",None)
    assert (event[428]["Column0"],event[428]["Column1"])==("BASE_ID_TERRITORY_TYPE",5020000)
    symbols={"SEQ_0","DIRECTOR_RESULT_ID_QUEST_BATTLE_1"}
    assert not symbols.intersection(seqs)
    assert not symbols.intersection(v["Column0"] for v in event.values())
    assert not symbols.intersection(v[2] for v in b.read(s.m.ARCH/"tables/QuestDefineClient.json")["rows"])
    listeners=[]
    for i,row in enumerate(ref["raw_listeners"]):
        key=f"QuestListenerParams[{i}]."
        pair=[t[key+"ActorSpawnSeq"],t[key+"Listener"]]
        assert row["slot"]==i and pair==[row["actor_spawn_seq"],row["listener_raw"]]
        listeners.append([i,*pair])
    assert listeners==[[0,0,1012340],[1,1,2005408],[2,1,2005407],[3,1,1012344],[4,1,1012340],[5,1,1012330],
                       [6,2,5020000],[7,255,1012348],[8,255,1012345],[9,255,1012346],[10,255,1012347]]
    qb=s.u.native("QuestBattle",{111})[111]
    assert tab["QUESTBATTLE0"]==k["questBattles"][0]["questBattleId"]==111
    assert [qb[a] for a in ("Quest","LevelSync","TimeLimit","QuestBattleScene")]==[67124,52,30,1]
    assert (tab["TERRITORYTYPE0"],tab["TERRITORYTYPE1"],tab["CUT_SCENE_N_01"])==(479,397,792)
    assert not any(x[3] in ("TERRITORYTYPE0","TERRITORYTYPE1") for r in ops.values() for x in r)
    enemies=[qb[key.replace("ScriptInstruction","ScriptValue")] for key,v in qb.items()
             if key.endswith(".ScriptInstruction") and str(v).startswith("BNPC_ENEMY")]
    assert enemies==[5888456,*range(5888460,5888467)]
    pos=[tab[f"LOC_POS_ACTOR{i}"] for i in range(1,6)]
    assert pos==[5957957,5957958,5957959,5957961,5957962]
    levels={5856592:[8,397,1012344],5856593:[45,397,2005408],5856594:[45,397,2005407],5856624:[8,397,1012348]}
    levels.update({i:[5,397,0] for i in pos})
    levels.update({i:[9,479,v] for i,v in zip(enemies,[4316,4316,4318,4317,4319,4316,4316,4318],strict=True)})
    assert levels=={i:[r["Type"],r["Territory"],r["Object"]] for i,r in s.u.native("Level",set(levels)).items()}
    for index,level in [(0,5856592),(-1,5856624)]:
        a,=k["steps"][index]["targetEnpc"]
        assert a["levelRow"]==level and levels[level]==[8,a["territoryId"],a["enpcBaseId"]]
    r=k["rewards"]
    assert t["GilReward"]==r["gil"]==1399 and t["ExpFactor"]==r["expFactor"]==400
    assert not (r["items"] or r["optionalItems"] or r["systemRewards"])
    pcs={}
    def match(f,pairs):
        assert all(ops[f][i][3]==name for i,name in pairs.items()),f
        pcs[f]=pairs
    match("IsAcceptEvent",{5:"SEQ_0",8:"ACTOR0",12:"GetQuestUI8AL",19:"GetQuestBitFlag8",35:"SEQ_1",
          38:"EOBJECT0",42:"GetQuestUI8AL",49:"GetQuestBitFlag8",59:"EOBJECT1",83:"SEQ_2",86:"BASE_ID_TERRITORY_TYPE",
          92:"SEQ_FINISH",95:"ACTOR3"})
    ev=ops["IsAcceptEvent"]
    for i in (11,41):
        assert ev[i]==("LOADK",7,1,0) and ev[i+4:i+7]==[("LE",0,7,8),("JMP",0,i+8,0),("LOADBOOL",9,0,0)]
        assert ev[i+10]==("LOADK",12,1,0) and ev[i+12:i+16]==[("EQ",1,9,False),("JMP",0,i+15,0),("LOADBOOL",9,0,1),("LOADBOOL",9,1,0)]
    assert ev[87:91]==[("EQ",0,3,7),("JMP",0,118,0),("LOADBOOL",7,1,0),("RETURN",7,2,0)]
    match("IsTodoChecked",{12:"GetQuestUI8AL",23:"GetQuestUI8AL"})
    match("IsAcceptDirectorResult",{6:"SEQ_1",10:"DIRECTOR_RESULT_ID_QUEST_BATTLE_1"})
    dr=ops["IsAcceptDirectorResult"]
    assert dr[8]==dr[12]==("JMP",0,15,0) and dr[13]==("LOADBOOL",9,1,0) and dr[15]==("LOADBOOL",8,0,0)
    match("OnScene00000",{3:"QuestOffer"})
    match("OnScene00001",{43:"QuestAccepted"})
    match("OnScene00003",{0:"YesNoQuestBattle",1:"QUESTBATTLE0",8:"FadeOut"})
    assert ops["OnScene00003"][3:5]==[("TEST",3,0,0),("JMP",0,11,0)]
    match("OnScene00008",{2:"PlayCutScene",3:"CUT_SCENE_N_01"})
    match("OnScene00009",{0:"Position",1:"LOC_POS_ACTOR5",**{3+5*i:"CreateCharacter" for i in range(4)},
                          **{5+5*i:f"LOC_POS_ACTOR{i+1}" for i in range(4)}})
    match("OnScene00010",{15:"QuestReward",21:"QuestCompleted"})
    assert ops["OnScene00010"][19:21]==[("TEST",3,0,0),("JMP",0,23,0)]
    return dict(quest=n,name=k["name"],live=False,registered=False,route=s.m.c.branch.ROUTES.name,line=line,
                callback=b.read(HAND/"objective-args/sources.json")[str(n)]["raw"],sha256=digest,
                previous=67123,level=50,category=142,next=67125,listenerSlotSeqActor=listeners,levelTypeTerritoryObject=levels,
                battle=dict(id=111,sync=52,timeLimit=30,scene=1,enemyLevels=enemies),pc=pcs,
                rewards=dict(gil=1399,expFactor=400,items=[]),unresolvedSymbols=sorted(symbols),
                open=["scene order","actual instance and result","return event and landing","AL and bit updates"])

def main():
    if not __debug__: raise RuntimeError("assertions required")
    row=collect()
    md=f"""# 67124 {row['name']} 靜態核對

執行 `py -3 -B evidence.py`。讀取 `{row['route']}` 第 {row['line']} 列、原生表及 `{row['callback']}`。PC 從 0 起算。完整摘要、槽、Level 和 PC 見 `evidence.json`。未驗實機。

|階段|可核對的條件|
|---|---|
|接取|67123 完成、等級 50、類別 142。1012344／5856592／397。場景 0 PC3 提供、1 PC43 接受。IsAcceptEvent PC5、8、12、19 檢查 SEQ_0、ACTOR0、AL 小於 1、bit1 為假。|
|1|IsAcceptEvent PC35、38、42、49 對應槽 1 的 2005408／5856593／397，同樣檢查 AL 和 bit1。PC59 的槽 2 物件 2005407 也可互動，無證據可代替入口。IsTodoChecked PC12、23 均讀 AL。|
|戰鬥|場景 3 PC0–4 確認 QB111，可取消。同步 52、限時 30、QuestBattleScene 1。8 個敵人配置均為 Type 9、區域 479。IsAcceptDirectorResult PC6、10 要求 SEQ_1 和 DIRECTOR_RESULT_ID_QUEST_BATTLE_1。須另驗同角色、同嘗試、同實例勝利。|
|2|IsAcceptEvent PC83、86 檢查地區事件。EventSystemDefine[428] 的 5020000 對上槽 6。場景 8 PC2–3 播放 792，場景 9 的五個定位點在 397。|
|255|PC92、95 指向槽 7 的 1012348／5856624／397，與接取者同名。場景 10 PC15 領獎，PC19–20 取消跳過 PC21 完成。1399 gil、經驗係數 400，無物品及選獎。後續 67125。|

**OPEN**　兩個地區參數未被回呼直接引用。實際進場、回程落點、影片及場景順序、AL 和 bit 寫入仍需宿主確認。SEQ_0 和戰鬥結果符號在核對的三張定義表未解出數值。敵人配置不證明擊殺順序或勝利規則。
"""
    (HERE/"evidence.json").write_text(json.dumps(row,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    (HERE/"EVIDENCE.md").write_text(md,encoding="utf8",newline="\n")
    print(row["quest"],row["sha256"],len(row["pc"]))

if __name__=="__main__":main()
