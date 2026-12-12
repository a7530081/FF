"""Evidence-only candidates. No original scripts or patched code executed."""
import sys
sys.dont_write_bytecode=True
from native_tables import ROOT,ARCH,read,digest,native_tables,table,write_outputs

PLAN={
  66053:([66393,34,1404],[0,1,2,3,255],["offer","talk","territory","investigate","report"],
    [1003281,5020000,1007686,1007687,1007688,1007689,1007467,1006355],
    [[0,1],[2],[3],[4],[5],[8],[9,10]],
    ["Actual territory and ACTOR2-5 scene assignment","Investigation credit and cutscene order","Reward-to-completion handoff"]),
  66280:([66279,24,1201],[0,1,255],["offer","player-event","trade-report"],
    [5010000,5010000,2001957,1007651,1007652,1007653,1000168,1007651,1007652,1007653],
    [[0,1],[3],[7,8]],
    ["Player vs range vs object trigger, emote carrier and credit","BH grant, cancellation and deduction timing"]),
  66282:([66280,24,1201],[0,1,2,255],["offer","talk","territory","report"],
    [1003785,5020000,1006688],[[0,1],[2],[3],[4]],
    ["Territory-entry dispatch and ordering","Actual cutscene acknowledgement and reward"])
}
MARKS={
  66053:[(0,1,"QuestOffer"),(1,14,"QuestAccepted"),(3,0,"FadeIn"),(9,13,"QuestReward"),(10,3,"QuestCompleted")],
  66280:[(0,1,"QuestOffer"),(1,3,"QuestAccepted"),(3,14,"SystemTalk"),(7,6,"NpcTrade"),(8,10,"QuestReward"),(8,11,"QuestCompleted"),(8,12,"CancelNpcTrade")],
  66282:[(0,0,"QuestOffer"),(1,36,"QuestAccepted"),(4,7,"QuestReward"),(4,8,"QuestCompleted")]
}

def collect():
    quests,col,header=native_tables()
    levels=table("Level")
    event=table("EventSystemDefine")
    assert event[427][1:]==["BASE_ID_PLAYER",5010000] and event[428][1:]==["BASE_ID_TERRITORY_TYPE",5020000]
    assert [(k,r[1]) for k,r in table("Emote").items() if r[1]=="張望"]==[(22,"張望")]
    assert table("EventItem")[2000596][1]=="風精靈族的親筆信"
    out={}
    for n,(req,seqs,kinds,ids,scene_lists,missing) in PLAN.items():
        q=quests[n]
        assert [q[10],q[5],q[1443]]==req and [q[4],q[9],q[12],q[13],q[1442]]==[130,1,0,0,400]
        key=f"{n}.json"
        sceneFile=ROOT/"data/story/scenes"/key
        s=read(sceneFile)
        f=read(ROOT/"data/original-client/quests/scenes"/key)
        story=read(ROOT/"data/story/msq/quests"/key)
        assert s["nativeId"]==q[2]==f["nativeId"]==story["nativeId"] and q[1]==story["name"]
        assert f["sequences"]==seqs and [q[1175+i] for i in range(len(seqs)-1)]==seqs[1:]
        params=dict(zip(q[51:101],q[101:151]))
        scenes={a["scene"]:a["steps"] for a in s["scenes"]}
        for scene,i,method in MARKS[n]:
            assert scenes[scene][i]["method"]==method
        movies=[(scene,x["i"],params[x["args"][0]["define"]]) for scene,actions in scenes.items() for x in actions if x["method"]=="PlayCutScene"]
        assert movies=={66053:[(8,1,246),(8,3,98),(8,5,247),(10,1,248)],66280:[(1,1,242)],66282:[(3,1,96)]}[n]
        steps={}
        for i,(seq,kind) in enumerate(zip(seqs,kinds,strict=True)):
            todo=None if i==0 else story["objectives"]["todos"][i-1]
            lr=q[41] if i==0 else q[1222+i]
            if todo:assert todo["levels"]==[lr] and todo["completesSeq"]==seq
            loc=levels[lr]
            steps[seq]=dict(seq=seq,kind=kind,todo=todo["text"] if todo else None,levelRow=lr,levelType=loc[6],
                levelObject=loc[7],territory=loc[10],listeners=[],sceneCandidates=[])
        assert q[40]==steps[0]["levelObject"] and q[43]==steps[255]["levelObject"]
        assert list(filter(bool,q[279:343]))==ids
        for i,actor in enumerate(ids):
            get=lambda field:q[col[f"QuestListenerParams[{i}]."+field]]
            seq=get("ActorSpawnSeq")
            assert get("Listener")==actor
            steps[seq]["listeners"].append(dict(slot=i,actor=actor,conditionType=get("ConditionType"),
                conditionValue=get("ConditionValue"),questUInt8A=get("QuestUInt8A")))
        for x,chain in zip(f["interactions"],scene_lists,strict=True):
            seq=x["sequence"]; aid=x["actor"]["id"];slot=x["actor"]["listenerRow"]
            assert (seq==0 and slot is None and aid==q[40]) or (ids[slot]==aid and q[151+slot]==seq)
            assert [a["scene"] for a in x["scenes"]]==chain and set(chain)<=scenes.keys()
            steps[seq]["sceneCandidates"].append(dict(actor=aid,slot=slot,scenes=chain,basis=x["confidence"],verifiedDispatch=False))
        for seq,stage in steps.items():
            covered={x["slot"] for x in stage["sceneCandidates"]}
            left=[x["actor"] for x in stage["listeners"] if x["slot"] not in covered]
            assert left==[x["actor"]["id"] for x in f["noScene"] if x["sequence"]==seq]
            stage["unmappedListenerSlots"]=[x["slot"] for x in stage["listeners"] if x["slot"] not in covered]
        accepted=s["hooks"].get("IsAcceptEvent",{}).get("steps",[])
        if n==66053:
            assert params["EVENT_ACTION_SEARCH"]==1 and params["TERRITORYTYPE0"]==steps[2]["territory"]==212
            for a,symbol in zip(accepted[:5],["BASE_ID_TERRITORY_TYPE","ACTOR2","ACTOR3","ACTOR4","ACTOR5"],strict=True):
                assert "== SEQ_2" in a["condition"] and a["condition"].endswith("p3 == "+symbol) and a["args"]==[True]
            assert steps[3]["levelObject"]==params["ACTOR6"]==1007467
            steps[2].update(acceptHook=[0,1,2,3,4],unmappedActors=[1007688,1007689])
            assert scenes[9][4]["method"]=="Menu" and scenes[9][13]["condition"].endswith("and ret#4 == 3")
            steps[255].update(menuRewardChoice=3,completionSceneCandidate=10)
            steps[3].update(searchParameter=1,credit="OPEN")
        if n==66280:
            assert params["ACTOR1"]==5010000 and params["ITEM0"]==2000596 and params["EOBJECT0"]==2001957
            assert params["EVENTRANGE0"]==q[col["QuestListenerParams[1].ConditionValue"]]==4323294
            assert q[col["QuestListenerParams[1].ConditionType"]]==4 and levels[4323294][6:]==[49,5000000,5,66280,152]
            assert levels[4269047][6:8]==[45,2001957] and levels[4269047][10]==steps[1]["territory"]==152
            assert "張望" in steps[1]["todo"] and [a["args"] for a in accepted[:4]]==[[False],[True],[True],[False]]
            assert "ACTOR1 and 1 <= p1:GetQuestUI8AL" in accepted[0]["condition"] and "EOBJECT0 and p1:GetQuestUI8AL(p0:GetQuestId()) < 1" in accepted[2]["condition"]
            info=s["hooks"]["GetNpcTradeItemInfo"]["steps"][0]
            assert "1=ITEM0, 2=1, 3=false" in str(info["args"]) and info["condition"].endswith("SEQ_FINISH and p3 == ACTOR5")
            assert all("GetQuestUI8BH" in str(a["args"]) for a in s["hooks"]["GetEventItems"]["steps"][:3])
            assert scenes[7][7]["condition"]=="ret#10 == 1"
            assert scenes[8][11]["condition"]=="ret#10" and scenes[8][12]["condition"]=="not (ret#10)"
            steps[1].update(rangeLevel=4323294,objectLevel=4269047,emoteCandidate=22,playerAndObjectGuard="AL < 1")
            steps[255].update(eventItem=2000596,count=1,held="BH",cancel="CancelNpcTrade")
        if n==66282:
            assert not accepted and params["TERRITORYTYPE0"]==steps[2]["territory"]==212
            assert q[1453]==30362 and q[1460]==33
            assert scenes[4][8]["condition"]=="ret#7"
            steps[2].update(acceptHook=None)
        assert [(i["itemId"],i["count"])for i in story["rewards"]["items"]]==([(30362,33)] if n==66282 else [])
        callback=(ARCH/s["source"]["raw"]).resolve()
        assert callback.is_relative_to((ARCH/"raw/luac").resolve()) and callback.suffix==".luac"
        out[str(n)]=dict(questId=n,nativeId=q[2],name=q[1],enabled=False,registered=False,status="OPEN",
          previous=[q[10]],level=q[5],classJobCategory=q[4],steps=list(steps.values()),gil=q[1443],expFactor=q[1442],
          items=story["rewards"]["items"],sceneActions=MARKS[n],movies=movies,open=missing,questHeader=header,
          decodedStory=digest(sceneFile.read_bytes().replace(b"\r\n",b"\n")),callback=digest(callback.read_bytes()))
    out["register"]=dict(enabled=False,register=[],held=list(PLAN))
    return out

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    write_outputs(collect())
