"""Check the exact positive and negative branches of 68089 without executing the native program."""
from luab_decode import parse,iter_protos,decode_ins


def instructions(f):
    result=[]
    for pc,word in enumerate(f.code):
        op,a,b,c=decode_ins(word)
        if op in ("SELF","GETTABLE","SETTABLE","EQ","LE","LT"):
            if c>=256:c=f.consts[c-256]
            if b>=256:b=f.consts[b-256]
        if op=="LOADK":b=f.consts[b]
        if op=="JMP":b+=1+pc
        result.append((op,a,b,c))
    return result


def seq(stage,end,reg=7):
    return [("GETTABLE",reg,0,f"SEQ_{stage}"),("EQ",0,6,reg),("JMP",0,end,0)]


def plain(name,truth,other,default):
    return [("GETTABLE",7,0,name),("EQ",0,3,7),("JMP",0,other,0),
            ("LOADBOOL",7,int(truth),0),("RETURN",7,2,0),("JMP",0,default,0)]


def duty(start,stage,fail,key):
    return seq(stage,fail,8)+[
        ("VARARG",8,2,0),("LOADK",9,1,0),("GETTABLE",10,0,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT"),
        ("EQ",0,3,10),("JMP",0,49,0),("GETTABLE",10,0,key),("EQ",0,8,10),("JMP",0,49,0),
        ("SELF",10,1,"GetQuestBitFlag8"),("MOVE",12,5,0),("LOADK",13,1,0),("CALL",10,4,2),
        ("EQ",0,10,True),("JMP",0,start+19,0),("LOADBOOL",10,0,0),("RETURN",10,2,0),
        ("LOADBOOL",10,1,0),("RETURN",10,2,0)]


def territory(start,other,key):
    return [("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,other,0),
            ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,start+21,0),
            ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,key),
            ("EQ",0,7,8),("JMP",0,508,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
            ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,start+18,0),
            ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0),("JMP",0,508,0),
            ("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,508,0)]


def inspect(raw):
    fs={f.path:f for f in iter_protos(parse(raw))}
    def get(parent,name):
        ops=instructions(fs[parent])
        idx,=[a[2] for a,b in zip(ops,ops[1:]) if a[0]=="CLOSURE" and b==("SETTABLE",0,name,a[1])]
        return instructions(fs[f"{parent}.{idx}"])
    director=get("0.1","IsAcceptDirectorResult")
    accept=get("0.1","IsAcceptEvent")
    hint=get("0.1","IsAnnounce")
    assert director[:5]==accept[:5]==hint[:5]==[
        ("SELF",5,0,"GetQuestId"),("CALL",5,2,2),("SELF",6,1,"GetQuestSequence"),
        ("MOVE",8,5,0),("CALL",6,3,2)]
    assert director[5:]==[("LOADK",7,0,0)]+duty(6,1,28,"INSTANCEDUNGEON0")+[
        ("JMP",0,49,0)]+duty(28,3,49,"INSTANCEDUNGEON2")+[
        ("LOADBOOL",8,0,0),("RETURN",8,2,0),("RETURN",0,1,0)]
    for callback,default,last in ((accept,508,173),(hint,526,131)):
        assert callback[default:]==[("LOADBOOL",7,0,0),("RETURN",7,2,0),("RETURN",0,1,0)]
        assert callback[53:56]==seq(1,92)
        assert callback[56:62]==plain("BASE_ID_PLAYER",True,62,default)
        for n in range(5):
            start=62+n*6
            assert callback[start:start+6]==plain(f"ACTOR{n}",callback is accept,start+6 if n<4 else default,default)
        assert callback[last:last+3]==seq(5,last+90)
        assert callback[last+3:last+24]==[
            ("GETTABLE",7,0,"ACTOR7"),("EQ",0,3,7),("JMP",0,last+24,0),
            ("LOADK",7,1,0),("SELF",8,1,"GetQuestUI8AL"),("MOVE",10,5,0),("CALL",8,3,2),
            ("LE",0,7,8),("JMP",0,last+14,0),("LOADBOOL",9,0,0),("RETURN",9,2,0),
            ("SELF",9,1,"GetQuestBitFlag8"),("MOVE",11,5,0),("LOADK",12,1,0),("CALL",9,4,2),
            ("EQ",1,9,False),("JMP",0,last+21,0),("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),
            ("RETURN",9,2,0),("JMP",0,default,0)]
        for n in range(8,19):
            start=last+24+6*(n-8)
            assert callback[start:start+6]==plain(f"ACTOR{n}",callback is accept,start+6 if n<18 else default,default)
    assert accept[92:125]==seq(2,125)+territory(95,119,"TERRITORYTYPE0")+plain("ACTOR6",True,508,508)
    assert accept[125:146]==seq(3,146)+plain("BASE_ID_PLAYER",True,134,508)+[
        ("GETTABLE",7,0,"ACTOR6"),("EQ",0,3,7),("JMP",0,508,0),
        ("SELF",7,1,"GetQuestUI8AL"),("MOVE",9,5,0),("CALL",7,3,2),
        ("LT",1,7,1),("JMP",0,143,0),("LOADBOOL",7,0,1),("LOADBOOL",7,1,0),
        ("RETURN",7,2,0),("JMP",0,508,0)]
    assert accept[146:173]==seq(4,173)+territory(149,508,"TERRITORYTYPE1")
    assert hint[92:107]==seq(2,107)+plain("BASE_ID_TERRITORY_TYPE",True,101,526)+plain("ACTOR6",False,526,526)
    assert hint[107:122]==seq(3,122)+plain("BASE_ID_PLAYER",True,116,526)+plain("ACTOR6",False,526,526)
    assert hint[122:131]==seq(4,131)+plain("BASE_ID_TERRITORY_TYPE",True,526,526)
    scenes={n:get("0.0",f"OnScene{n:05d}") for n in (1,12,13,14,16)}
    assert scenes[1][829:831]==[("SELF",10,0,"QuestAccepted"),("CALL",10,2,1)]
    for n,pc,register,key in ((1,846,10,"INSTANCEDUNGEON0"),(12,10,3,"INSTANCEDUNGEON2")):
        assert scenes[n][pc:pc+3]==[("SELF",register,0,"LogMessageContentOpen"),
                                  ("GETTABLE",register+2,0,key),("CALL",register,3,1)]
    for n in (13,14):
        assert scenes[n][20:]==[("SELF",3,0,"YesNo"),("GETTABLE",5,0,"TEXT_STMBDA706_02553_EVENTAREA_WARP_YESNO_TITLE"),
            ("LOADNIL",6,7,0),("GETTABLE",8,0,"DEFAULT_NO"),("CALL",3,6,2),("EQ",0,3,False),
            ("JMP",0,30,0),("SELF",4,0,"CancelEventScene"),("CALL",4,2,1),("JMP",0,31,0),
            ("RETURN",3,2,0),("RETURN",0,1,0)]
    assert [c for op,a,b,c in scenes[16] if op=="GETTABLE" and str(c).startswith("TEXT_")]==[
            f"TEXT_STMBDA706_02553_LYSE_000_08{i}" for i in range(4)]
    return {"IsAcceptDirectorResult":[6,48],"IsAcceptEvent":[53,262],"IsAnnounce":[53,220],
            "territoryPC":[95,149],"logMessageContentOpen":[[1,846],[12,10]],
            "reentryPrompts":[[13,20],[14,20]],"talk16":[i for i,o in enumerate(scenes[16]) if o[-1]=="Talk"]}
