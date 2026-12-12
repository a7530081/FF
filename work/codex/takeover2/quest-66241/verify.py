"""Read-only native and story checks. --emit writes only local proposal artifacts."""
import json,hashlib,struct,sys,subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
ARCH=ROOT.parent/"nj4h96"
TC=ROOT.parent/"FINAL FANTASY XIV TC"
EXD=TC/"素材提取/named_tables/exd"
SCHEMA=TC/"FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema"
TARGET="data/original-client/quests/e27-quest-66241/"
read=lambda f: json.loads(f.read_bytes())
digest=lambda b: hashlib.sha256(b).hexdigest()

def collect():
    # Recheck each schema field against its native EXH before using its label.
    header=(EXD/"Quest.exh").read_bytes()
    layout=read(SCHEMA/"Quest.json")
    assert header[:4]==b"EXHF" and layout["header_sha256"]==digest(header)
    size,ncols=struct.unpack_from(">HH",header,6)
    col={}
    for f in layout["fields"]:
        i=f["original_index"]
        assert struct.unpack_from(">HH",header,32+4*i)==(f["original_type_code"],f["original_offset"])
        col[f["name"]]=i+1
    assert ncols==len(layout["fields"])==1525
    archive=read(ARCH/"tables/Quest.json")
    assert archive["columnTypes"]==[struct.unpack_from(">H",header,32+4*i)[0] for i in range(ncols)]
    quests={r[0]:r for r in archive["rows"]}
    t=quests[66241]
    raw=(EXD/"Quest_65536_tc.exd").read_bytes()
    assert raw[:4]==b"EXDF"
    index=dict(struct.iter_unpack(">II",raw[32:32+struct.unpack_from(">I",raw,8)[0]]))
    def native(qid,c):
        typ,offset=struct.unpack_from(">HH",header,32+4*(c-1))
        base=index[qid]+6
        address=base+offset
        if typ==0:
            ptr=base+size+struct.unpack_from(">I",raw,address)[0]
            return raw[ptr:raw.index(b"\0",ptr)].decode()
        if 25<=typ<=32:return bool(raw[address] & (1<<(typ-25)))
        return struct.unpack_from(">"+{1:"?",3:"B",5:"H",6:"i",7:"I"}[typ],raw,address)[0]
    assert [native(66241,i) for i in range(1,ncols+1)]==t[1:]
    assert [col[x] for x in ["Name","Id","ClassJobCategory0","ClassJobLevel[0]","PreviousQuestJoin",
            "PreviousQuest[0]","PreviousQuest[1]","PreviousQuest[2]","IssuerStart","IssuerLocation","TargetEnd",
            "ExpFactor","GilReward"]]==[1,2,4,5,9,10,12,13,40,41,43,1442,1443]
    assert [t[i] for i in [4,5,9,10,12,13,40,41,43]]==[1,50,1,70058,0,0,1005021,4265812,1003075]
    assert t[1442:1444]==[0,1659] and not any(t[1453:1514])
    assert native(70058,1)==quests[70058][1]=="超越幻想，究極武器"
    follow=[]
    for qid in sorted(index):
        if 66241 in [native(qid,i) for i in [10,12,13]]:
            assert [native(qid,i) for i in (1,9,10,12,13)]==[quests[qid][1],1,quests[qid][10],66241,0]
            follow.append(dict(questId=qid,previous=[quests[qid][10],66241]))
    assert [q["questId"] for q in follow]==[*range(66655,66664),67115]
    sheet=lambda name:read(ARCH/"tables"/(name+".json"))["rows"]
    def label(name,key):
        value,=[r[1] for r in sheet(name) if r[0]==key]
        return value
    assert label("ClassJobCategory",1)=="所有職業"
    assert label("EventItem",2000987)=="羅薇娜的債權書"
    scenePath=ROOT/"data/story/scenes/66241.json"
    scenes=read(scenePath)
    assert [scenes[x] for x in ("questId","name","nativeId")]==[66241,t[1],t[2]]
    assert digest(scenePath.read_bytes().replace(b"\r\n",b"\n"))=="be23070d625d281fb5e26abf582b7aef002ae7d6acf44096270846072436ba4e"
    source=scenes["source"]
    callback=(ARCH/source["raw"]).read_bytes()
    assert len(callback)==4669 and digest(callback)=="5a02ef48310a180da318c7603ce9ee82f7454f737332e9e4e04e2fbca2dcdf12"
    texts={r[1]:r[2] for r in read(ARCH/source["textSheet"])["rows"]}
    params=dict(zip(t[51:55],t[101:105]))
    assert params==dict(ACTOR0=1005021,ACTOR1=1001304,ITEM0=2000987,ACTOR2=1003075)
    assert all(scenes["defines"][k]["value"]==v for k,v in params.items())
    assert t[151:153]==t[1175:1177]==[1,255] and t[279:281]==[1001304,1003075]
    assert t[1223:1225]==[4374262,4311940] and t[343:345]==[1,1]
    levels={r[0]:r for r in sheet("Level") if r[0] in [4265812,4374262,4311940]}
    steps=[]
    for i,(seq,kind,place,zone,candidates) in enumerate([(0,"accept",4265812,140,[0,1]),(1,"talk",4374262,156,[2]),(255,"report",4311940,154,[3,4])]):
        actor=params["ACTOR"+str(i)]
        name=label("ENpcResident",actor)
        assert name==scenes["defines"]["ACTOR"+str(i)]["name"]
        loc=levels[place]
        assert (loc[6],loc[7],loc[10])==(8,actor,zone)
        steps.append(dict(seq=seq,type=kind,actor=actor,name=name,levelRow=place,territory=zone,
            slot=None if i==0 else i-1,sceneCandidates=candidates))
    sc=[r["steps"] for r in scenes["scenes"]]
    assert [r["scene"] for r in scenes["scenes"]]==list(range(5))
    for i,prefix in enumerate(["NEDRICK","ROWENA","GEROLT","GEROLT"],1):
        keys=[a["args"][2]["define"] for a in sc[i] if a["method"]=="Talk"]
        assert keys and all(key in texts and "_"+prefix+"_" in key for key in keys)
    assert sc[0][1]["method"]=="QuestOffer" and sc[1][6]["method"]=="QuestAccepted"
    assert sc[3][4]["method"]=="NpcTrade" and sc[3][4]["args"][0]["define"]=="NPC_TRADE_INVENTORY_MODE_EVENT"
    assert sc[3][5]["condition"]=="ret#8 == 1"
    assert [a["method"] for a in sc[4][6:13]]==["QuestReward","QuestCompleted",*(["SystemTalk"]*4),"CancelNpcTrade"]
    assert all(a["condition"]=="ret#6" for a in sc[4][7:12]) and sc[4][12]["condition"]=="not (ret#6)"
    info=scenes["hooks"]["GetNpcTradeItemInfo"]["steps"][0]
    assert info["condition"].endswith("p2 == SEQ_FINISH and p3 == ACTOR2")
    assert "1=ITEM0, 2=1, 3=false" in info["args"][0]["expr"]
    for i,seq in enumerate(["SEQ_1","SEQ_FINISH"]):
        item=scenes["hooks"]["GetEventItems"]["steps"][i]
        assert item["condition"].endswith("== "+seq) and item["args"]==[{"define":"ITEM0"},{"expr":"p1:GetQuestUI8BH(p0:GetQuestId())"},False]
    assert all("GetQuestUI8AL" in a["args"][0]["expr"] for a in scenes["hooks"]["GetTodoArgs"]["steps"][1:3])
    current={q["questId"] for q in read(ROOT/"data/original-client/quests/playable.json")["quests"]}
    assert 66241 not in current
    return dict(schema="e27-quest-66241-proposal/1",questId=66241,nativeId=t[2],name=t[1],enabled=False,registered=False,
        requirements=dict(level=50,categoryId=1,previous=[70058],previousJoin="all"),steps=steps,
        eventTrade=dict(seq=255,actor=1003075,eventItem=2000987,name="羅薇娜的債權書",count=1,countSource="GetQuestUI8BH",
                        tradeCandidate=3,rewardCandidate=4,onCancel="CancelNpcTrade"),
        rewards=dict(gil=1659,expFactor=0,items=[],optionalItems=[]),follow=follow,
        evidence=dict(questHeader=digest(header),scene="data/story/scenes/66241.json",callback=digest(callback)),
        open=["scene dispatch order","BH grant and deduction timing","trade cancellation and retry","live verification"])

def main():
    if not __debug__:raise RuntimeError("assertions required")
    assert sys.argv[1:] in ([],["--emit"])
    proposal=collect()
    data={"66241.json":proposal,"register.json":dict(defaultOff=True,register=[],held=[66241])}
    diff=""
    for name,value in data.items():
        path=TARGET+name
        lines=json.dumps(value,ensure_ascii=False,indent=2).splitlines()
        diff+=f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1,{len(lines)} @@\n"
        diff+="".join("+"+s+"\n" for s in lines)
    patch=HERE/"quest-66241.patch"
    outputs={patch:diff.encode(),HERE/"66241.json":(json.dumps(proposal,ensure_ascii=False,indent=2)+"\n").encode()}
    sums="".join(digest(v)+"  "+p.name+"\n" for p,v in outputs.items())
    outputs[HERE/"SHA256SUMS"]=sums.encode()
    for p,content in outputs.items():
        if sys.argv[1:]:p.write_bytes(content)
        assert content==p.read_bytes()
    subprocess.run(["git","apply","--check","--no-index","--whitespace=error-all",str(patch)],cwd=ROOT,check=True)
    print(sums)
if __name__=="__main__":main()
