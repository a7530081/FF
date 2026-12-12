"""70278 adjacent warp objects and 70279 camera branches. Decode local data only."""
from hashlib import sha256
from pathlib import Path
import importlib.util
import gzip
import json
import math
import struct
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
I=HERE.parent/"70278-intro"
spec=importlib.util.spec_from_file_location("prior_70278",I/"verify.py")
p=importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
rc,u,c,local,read=p.rc,p.u,p.c,p.local,p.read
ARCH=c.branch.ARCHIVE
A,B=70278,70279


def registered(meta):
    path=(ARCH/meta["raw"]).resolve()
    assert (ARCH/"raw/luac").resolve()in path.parents
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==meta["sha256"]
    funcs={f.path:f for f in u.iter_protos(u.parse(raw))}
    out={}
    for f in funcs.values():
        code=u.instructions(f)
        for a,b in zip(code,code[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[1]==0 and b[3]==a[1]:
                out[b[2]]=funcs[f"{f.path}.{a[2]}"]
    return out


def travel(q,old,level):
    # Follow every direct or ArrayEventHandler route to the observed Red Moon destinations
    # and the matching return trip. Warp.Column0 is a layout instance, not necessarily a Level row.
    warp=u.native("Warp",None)
    assert not any(r["Column1"] in (1159,1140) or r["Column0"] in (9927068,9906999)for r in warp.values())
    keys={i for i,r in warp.items()if r["Column1"]==1162}|{131527}
    assert keys=={131527,131528,131529,131535}
    arrays={i:[v for v in cols if v]for i,cols in rc.scan("ArrayEventHandler",range(16))if keys.intersection(cols)}
    assert arrays=={854682:[1704196,131529],854684:[1704196,131528]}
    handlers={i:v for i,(v,)in rc.scan("EObj",[9])if v in keys|set(arrays)}
    assert handlers=={2013362:854682,2013363:131527,2013366:854684,2013413:131535}
    names=u.native("EObjName",set(handlers)|{2013365,2013444})
    assert names[2013366]["Column0"]==names[2013444]["Column0"]==names[2013362]["Column0"]==names[2013413]["Column0"]
    listed={q[f"QuestListenerParams[{i}].Listener"]for i in range(64)}
    assert not listed.intersection(handlers) and {2013365,2013444}<=listed
    twin=u.native("EObj",{2013366,2013444})
    assert [twin[n]["Column9"]for n in (2013366,2013444)]==[854684,A]
    assert {k:v for k,v in twin[2013366].items()if k!="Column9"}=={k:v for k,v in twin[2013444].items()if k!="Column9"}
    locations={i:(z,obj)for i,(z,kind,obj)in rc.scan("Level",[9,5,6])if kind==45 and obj in handlers}
    assert locations=={9879481:(959,2013362),9906334:(1162,2013363),9906959:(1159,2013366)}
    assert all(warp[i]["Column0"]not in level for i in keys)
    points={959:{9879481:(45,2013362),9879485:(40,0),9906999:(40,0)},
            1159:{9906959:(45,2013366),10034926:(45,2013444),9927068:(40,0),9906958:(45,2013364)},
            1162:{9906334:(45,2013363),9906322:(40,0),9906335:(40,0),10110243:(40,0),9906321:(45,2013365)}}
    data={}
    read32=local.u32
    for z,bg in p.tc("TerritoryType",["Bg"],set(points)).items():
        path="bg/"+bg["Bg"]
        lvb,_=local.archives.read(path+".lvb")
        header=20+read32(lvb,32)
        first=header+read32(lvb,header)
        sets={read32(lvb,first+28*i+4):read32(lvb,first+28*i+16)for i in range(read32(lvb,header+4))}
        key=path.rsplit("/",1)[0]+"/planevent.lgb"
        buf,_=local.archives.read(key)
        assert sha256(buf).hexdigest()==old["layout"]["files"][str(z)]["lgbSha256"]
        group,=local.parse(buf,True)["groups"]
        for layer in group["layers"]:
            for o in layer.get("objects",[]):
                i=o["id"]
                if i not in points[z]:continue
                pos=o["at"]
                kind,base=points[z][i]
                assert i not in data and read32(buf,pos)==kind and (kind!=45 or read32(buf,pos+48)==base)
                at=layer["at"]+read32(buf,layer["at"]+20)
                mode,off,size=struct.unpack_from("<3I",buf,at)
                include=[read32(buf,at+off+4*n)for n in range(size)]
                assert mode==1 and off==12 and include and all(sets[n]==z for n in include)
                xyz=struct.unpack_from("<3f",buf,pos+12)
                if i in level:
                    assert (level[i]["Type"],level[i]["Object"],level[i]["Territory"])==(kind,base,z)
                    assert math.dist(p.xyz(level[i]),xyz)<.002
                data[i]=dict(zone=z,type=kind,base=base or None,level=i if i in level else None,include=include,
                             layer=layer["id"],name=layer["name"],offset=pos,xyz=xyz)
    assert set(data)==set().union(*points.values())
    assert data[9906959]["xyz"]==data[10034926]["xyz"]
    assert (data[9906959]["layer"],data[9906959]["name"])==(275058,"QST_MAIN_PUB_640")
    assert (data[10034926]["layer"],data[10034926]["name"])==(275056,"QST_AktKmk108")
    assert data[9906334]["layer"]==275042 and data[9906321]["layer"]==275038
    links=[]
    for k,i,b,j,d,z in [(131528,9906959,2013366,1,9906322,1162),(131527,9906334,2013363,None,9879485,959),
                        (131529,9879481,2013362,1,9906335,1162),(131535,None,2013413,None,10110243,1162)]:
        h=handlers[b]
        assert (h if j is None else arrays[h][j])==k and (warp[k]["Column0"],warp[k]["Column1"])==(d,z)
        assert data[d]["zone"]==z and (i==None or data[i]["base"]==b)
        links.append(dict(warp=k,base=b,level=i,origin=data[i]["zone"]if i else None,handler=h,arraySlot=j,destination=d,
                          zone=z,objectName=names[b]["Column0"],prompt=warp[k]["Column11"],active="OPEN"))
    distances={f"{x}-{y}":round(math.dist(data[x]["xyz"],data[y]["xyz"]),4)
               for x,y in [(9906322,9906321),(9879485,9906999),(9906322,9906334)]}
    return dict(placements=data,links=links,distances=distances,questObject=2013444,questInstance=10034926,
                directWarpToCube=None,requiredRoute="OPEN",layerActivation="OPEN")


def movies(a,tab):
    levels=p.tc("TerritoryType",["Bg"],set(range(1,1300)))
    out=[]
    for k,n,pc,zs in [(3068,6,4,[1162]),(3069,6,10,[814,864,870]),(3070,6,16,[1162]),(3071,15,13,[1162])]:
        body=a[f"OnScene{n:05}"]
        assert body[pc][3]=="PlayCutScene" and tab[body[pc+1][3]]==k
        cut=read(u.ROOT/f"data/story/cutscenes/{k}.json")
        assert cut["playedByQuests"]==[A] and cut["cutb"]=="cut/"+u.native("Cutscene",{k})[k]["Column0"]+".cutb"
        path=(ARCH/cut["raw"]).resolve()
        assert (ARCH/"raw/cutb").resolve() in path.parents
        raw=path.read_bytes()
        bg,=cut["level"]
        assert len(raw)==cut["bytes"] and bg.encode() in raw
        assert sorted(i for i,r in levels.items()if r["Bg"]==bg)==zs
        assert levels[1159]["Bg"]==levels[1140]["Bg"]!=bg and levels[959]["Bg"]!=bg
        out.append(dict(scene=n,pc=pc,cut=k,bg=bg,zoneMatches=zs,sha256=sha256(raw).hexdigest()))
    assert a["OnScene00006"][0][3]=="ContinueEventBGMUntilWarp"
    assert [(i,x[3])for i,x in enumerate(a["OnScene00007"])if x[0]=="SELF"and x[3] in ("FadeOut","ScreenImage",
             "LogMessageContentOpen","Skip")]==[(0,"FadeOut"),(16,"ScreenImage"),(24,"LogMessageContentOpen"),(37,"FadeOut"),(49,"Skip")]
    refs=[(k,i,x[3])for k,ops in a.items()for i,x in enumerate(ops)if x[0]=="GETTABLE"and
          x[3]in ("TERRITORYTYPE0","POPRANGE0","POPRANGE1","TERRITORYTYPE1")]
    assert refs==[("IsAcceptEvent",133,"TERRITORYTYPE1")] and tab["TERRITORYTYPE1"]==959
    return out


def follow(q,fs,tab,seqs,ref,levels):
    a=u.instructions(fs["OnScene00001"])
    jumps=[(i,r[2])for i,r in enumerate(a)if r[0]=="JMP"]
    assert jumps==[(7,13),(10,13),(12,38),(15,18),(17,38),(20,23),(22,38),(25,31),(28,31),(30,38),
                   (33,38),(36,38),(352,364),(363,410),(365,377),(376,410),(379,400),(382,389),(385,389),(388,400),(399,410)]
    assert a[0][3]=="GetSex" and a[2][3]=="GetRace"
    assert [i for i,r in enumerate(a[351:410],351)if r[0]=="SELF"]==[353,366,389,400]
    assert all(a[i][3]=="PlayTargetRelationCamera"for i in [353,366,389,400])
    assert a[410][3]=="Wait" and [i for i,x in enumerate(a)if x[0]=="RETURN"]==[787]
    assert a[714][3]=="QuestAccepted" and a[742][3]=="FadeOut" and a[785][3]=="EnableSceneSkip"
    assert not any(x[0]=="SELF" and x[3]in ("QuestReward","Menu","YesNo","CancelEventScene","PlayCutScene")for x in a)
    names={k:r["Column0"]for k,r in u.native("ENpcResident",{1045757,1042980,1045758,1045466}).items()}
    assert names[1045757]==names[1042980] and names[1045758]!=names[1045757]
    table=u.native("ENpcBase",set(names))
    assert all([table[j][f"Column{i}"]for i in (2,3)]==[A,B]for j in (1045757,1045758))
    assert table[1045466]["Column5"]==B
    assert q["IssuerStart"]==1045758 and q["IssuerLocation"]==9943302 and q["PreviousQuest[0]"]==A
    assert q["TodoParams[0].ToDoLocation[0]"]==9879082 and tab["ACTOR4"]==1045466
    assert c.listener(q,ref,1,1045466)["slot"]==3 and c.listener(q,ref,1,1045758)["slot"]==5
    assert (levels[9879082]["Object"],levels[9879082]["Type"],levels[9879082]["Territory"])==(1045466,8,959)
    first={k:p.post.branch(fs[k],1,"ACTOR4",seqs,tab)for k in ("IsAcceptEvent","IsAnnounce")}
    assert all(r["pc"]==47 and r["actorPC"]==50 for r in first.values())
    assert "URIANGER"in u.instructions(fs["OnScene00005"])[12][3]
    assert any(r["sequence"]==1 and r["interaction"]=="Interact" and
               any(v.get("actor_id")==1045466 for v in r["remaining_consumers"]) for r in ref["steps"])
    return dict(names=names,cameras=[353,366,389,400],merge=410,acceptedPC=714,fadePC=742,endPC=787,
                nextTarget=dict(npc=1045466,level=9879082,zone=959,slot=3,gates=first,sceneCandidate=5),dispatch="OPEN")


def extract():
    old=read(I/"verified.json")
    fields=set().union(*p.EXPECTED.values())|{9906230,9906952,9907000,9879082,9879481,9906334,9906959,9879485,9906322,9906335,10110243}
    levels=u.native("Level",fields,{"Type","Object","Territory","X","Y","Z","Radius"})
    assert json.loads(json.dumps(p.placements(levels)))==old["layout"]
    assert p.journal()==old["journal"]
    seqs={r["Column0"]:r["Column1"]for r in u.native("QuestSystemDefine",None).values()}
    assert "SEQ_0"not in seqs and seqs["SEQ_OFFER"]==0
    quests=u.native("Quest",{A,B})
    meta=read(H/"objective-args/sources.json")
    receiver,=[x for x in read(H/"duty-receivers/verified.json")["rows"]if x["quest"]==A]
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8")as f:
        refs={x["quest_id"]:x for s in f if (x:=json.loads(s))["quest_id"] in (A,B)}
    ops,tabs={},{}
    for row in old["issuers"]:
        k=row["quest"]
        info=meta[str(k)]
        tab=tabs[k]=u.params(quests[k],"QuestParams",50,"ScriptArg")
        assert p.callbacks(k,info,refs[k],tab,seqs,receiver)==row["callbacks"]
        ops[k]=registered(info)
    a={k:u.instructions(v)for k,v in ops[A].items()}
    assert old["returnEvent"]["territory"]==959 and old["returnEvent"]["listener"]["slot"]==12
    assert not any(s["sequence"]==3 for s in refs[A]["steps"])
    assert old["duty"]["level"]==9906958 and old["duty"]["zone"]==1159
    info=c.terms.rows("InstanceContent",["ContentTodo","BNpcBaseBoss","ContentFinderCondition"],{20089})[20089]
    assert info==dict(ContentTodo=0,BNpcBaseBoss=0,ContentFinderCondition=949)
    return dict(previousHash=sha256((I/"verified.json").read_bytes()).hexdigest(),travel=travel(quests[A],old,levels),
                movies=movies(a,tabs[A]),nextOffer=follow(quests[B],ops[B],tabs[B],seqs,refs[B],levels),
                mode="noTodo",live=False,registered=False,open=["SEQ_0","scene-dispatch","travel-order",
                "layer-activation","director-result","real-arrival","choice-wire-index"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print([r["warp"]for r in result["travel"]["links"]],result["movies"][-1]["zoneMatches"],
          result["nextOffer"]["cameras"],result["nextOffer"]["acceptedPC"],"OPEN")
