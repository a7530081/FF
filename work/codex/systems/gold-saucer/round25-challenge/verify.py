"""Static TC evidence followed by isolated, synthetic challenge receipts."""
from pathlib import Path
import sys
import json
import struct
import os
import subprocess
from collections import Counter
from tempfile import TemporaryDirectory
from dataclasses import asdict,replace
from hashlib import sha256

HERE=Path(__file__).resolve().parent
PREV=HERE.parent/"round25-event"
sys.dont_write_bytecode=True
sys.path.insert(0,str(PREV))
import bindings as b
from exdio import read_col

MACHINES={2359301:dict(object=2006037,placements=[6099249,6154928],name="礦脈探索"),
          2359302:dict(object=2005423,placements=[6099247,6154927],name="孤樹無援")}


def collect():
    local=b.local
    u32=local.u32
    hashes={}
    def load(path):
        data,_=local.archives.read(path)
        hashes[path]=sha256(data).hexdigest()
        return data
    zone=b.rows("TerritoryType",["Bg","PlaceName"],{388})[388]
    assert zone==dict(Bg="ffxiv/wil_w1/evt/w1ed/level/w1ed",PlaceName=1500)
    h=b.Exh("PlaceName")
    place,=[read_col(h,blob,0) for start,_ in h.pages for key,_,_,_,blob in b.load_page("PlaceName",start)[3]
            if key==1500]
    assert place=="陸行鳥廣場"
    bg="bg/"+zone["Bg"]
    lvb=load(bg+".lvb")
    header=20+u32(lvb,32)
    first=header+u32(lvb,header)
    sets={u32(lvb,first+28*i+4):u32(lvb,first+28*i+16) for i in range(u32(lvb,header+4))}
    table=20+u32(lvb,40)
    files=[local.cstr(lvb,table+u32(lvb,table+4*i)) for i in range(u32(lvb,44))]
    path=bg.rsplit("/",1)[0]+"/planmap.lgb"
    assert path in files
    data=load(path)
    group,=local.parse(data,objects=True)["groups"]
    objects={m["object"]:key for key,m in MACHINES.items()}
    points=[]
    for layer in group["layers"]:
        for obj in layer.get("objects",[]):
            pos=obj["at"]
            if obj["type"]!=45 or u32(data,pos+48) not in objects:
                continue
            base=layer["at"]
            assert layer["id"]==109831
            assert struct.unpack_from("<4I",data,base+u32(data,base+20))==(1,12,1,97642)
            assert sets[97642]==388 and u32(data,pos+4)==obj["id"]
            points.append(dict(placement=obj["id"],object=u32(data,pos+48),kind=45,zone=388,offset=pos,
                               layer=layer["id"],include=97642,xyz=struct.unpack_from("<3f",data,pos+12)))
    assert len(points)==4
    assert not b.rows("Level",["Type","Object","Territory"],{row["placement"] for row in points})
    rawObjects=b.rows("EObj",["Data","Target"],set(objects))
    arcade=b.rows("GoldSaucerArcadeMachine",["Unknown20","Unknown21","Unknown22","Unknown23"],set(MACHINES))
    prompts={9320,9321,9323,9324,9325,9326,9327,9328,9329,9330,9333,9993,9994}
    add={n:r["Text"] for n,r in b.rows("Addon",["Text"],prompts).items()}
    assert "已繳交的金碟幣不會予以返還" in add[9320] and "需要金碟幣" in add[9321]
    assert [add[i] for i in range(9323,9329)]==["選擇難度","尋找目標點","翻倍的機會！"]*2
    assert "剩餘時間" in add[9330] and "剩餘時間" in add[9333] and "剩餘時間" not in add[9329]
    for r in (9329,9333):
        assert all(x in add[r] for x in ("失敗的話則會什麼都得不到","還能夠挑戰","成功後能夠獲得的金碟幣","⇒"))
    for key,machine in MACHINES.items():
        eid=machine["object"]
        assert rawObjects[eid]==dict(Data=key,Target=True)
        assert sorted(row["placement"] for row in points if row["object"]==eid)==machine["placements"]
        text=arcade[key]
        assert text["Unknown20"]==machine["name"]==add[9993 if key==2359301 else 9994]
        assert "能量表歸零" in text["Unknown22"] and text["Unknown23"]=="當前所獲得金碟幣"
    checked={"GoldSaucerArcadeMachine":b.text_check("GoldSaucerArcadeMachine",set(MACHINES),[39,40,41,42]),
             "Addon":b.text_check("Addon",prompts,[0])}
    return dict(place=place,machines=MACHINES,points=points,digests=hashes,linesAndOffsets=checked,
                observedFee=False,observedScores=False,observedMultiplier=False,registered=False),arcade


def patch():
    text=[]
    for name,body in [("arcade_challenge.py",(HERE/"challenge.py").read_text(encoding="utf8")),
                      ("challenge-bindings.json",json.dumps(MACHINES,indent=2,ensure_ascii=False))]:
        lines=body.rstrip().splitlines()
        text.extend([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                     f"@@ -0,0 +1,{len(lines)} @@",*["+"+line for line in lines]])
    file=HERE/"challenge.patch"
    file.write_bytes(("\n".join(text)+"\n").encode("utf8"))
    return file


def replay(api,w,raw):
    count=Counter()
    A=api.Action
    def restore(wallet):
        obj=w.restore(json.loads(json.dumps(asdict(wallet))))
        assert obj==wallet
        count["reload"]+=1
        return obj
    def reject(wallet,event,reason="reject"):
        assert api.transition(wallet,event,enabled=True) is None
        count[reason]+=1
    def ok(wallet,event,amount):
        assert api.transition(wallet,event) is None and api.transition(wallet,event,enabled=1) is None
        count["off"]+=2
        new,receipt=api.transition(wallet,event,enabled=True)
        assert receipt==(event.operation,"challenge:"+event.kind,event.visit.actor,event.visit.token,0,amount)
        assert new.gil==wallet.gil and new.mgp==wallet.mgp+amount
        assert api.transition(restore(new),event,enabled=True)==(new,receipt)
        count["exactRetry"]+=1
        return new
    for key,m in MACHINES.items():
        for level in m["placements"]:
            for diff in ("泰坦","毛爾波爾","仙人掌怪"):
                wallet=w.Wallet(17,10,100)
                v=w.Visit(17,101,388,level,m["object"],key,3)
                opening=A(1,0,v,"admit",True)
                choosing=A(2,1,v,"choose",True,diff)
                if key==2359301:
                    n=api.mining_attempts(diff)
                    assert f"{diff}：{n}次" in raw[key]["Unknown21"]
                    sample=dict(swings=n)
                else:
                    speed=api.logging_speed(diff)
                    assert f"{diff}：{speed}" in raw[key]["Unknown21"]
                    sample=dict(speed=speed)
                for bad in (dict(fee=None),dict(fee=True),dict(fee=-1),dict(placement=1),dict(zone=144),
                            dict(actor=16),dict(object_id=2000000),dict(machine=2359297),dict(fee=101)):
                    reject(wallet,replace(opening,visit=replace(v,**bad)),"admission")
                pending=ok(wallet,opening,-3)
                reject(pending,replace(choosing,difficulty="unknown"))
                reject(pending,replace(choosing,confirmed=False))
                abort=ok(pending,A(10,1,v,"leave",True),0)
                assert abort.active is None
                reject(abort,replace(opening,operation=11),"spent")
                first=ok(pending,choosing,0)
                outside=w.Visit(17,222,144,5038690,2004804,2359297,1)
                assert w.transition(first,w.Request(14,"admit",outside,True),enabled=True) is None
                count["sharedWallet"]+=1
                clear=A(3,2,v,"clear",True,diff,gauge=0,prize=13,remaining=2,higher=21,**sample)
                for bad in (dict(gauge=1),dict(gauge=False),dict(parent=1),dict(prize=0),dict(higher=13),
                            dict(prize=None),dict(higher=None),dict(remaining=None),dict(remaining=True),
                            dict(swings=7),dict(speed="wrong"),dict(difficulty="wrong")):
                    reject(first,replace(clear,**bad),"badResult")
                loss=A(21,2,v,"lost",True,diff,gauge=1,**sample)
                reject(first,loss,"firstLossOpen")
                offer=ok(first,clear,0)
                claim=A(4,3,v,"claim",True,diff)
                paid=ok(offer,claim,13)
                assert paid.active is None and paid.mgp==110
                reject(paid,replace(claim,operation=5),"paidTwice")
                reject(paid,replace(clear,prize=12),"alteredRetry")
                reject(offer,A(4,3,v,"leave",True))
                risk=A(4,3,v,"risk",True,diff,may_continue=True)
                reject(offer,replace(risk,may_continue=False),"expired")
                reject(offer,replace(risk,may_continue=None),"expired")
                playing=ok(offer,risk,0)
                reject(playing,claim,"oldChoice")
                reject(playing,replace(claim,operation=13),"oldChoice")
                reject(playing,replace(clear,operation=5),"oldResult")
                lost=ok(playing,replace(loss,operation=5,parent=4),0)
                assert lost.mgp==97 and lost.active is None
                reject(lost,replace(claim,operation=6,parent=5),"forfeited")
                reject(playing,replace(loss,operation=5,parent=4,gauge=0))
                won=replace(clear,operation=5,parent=4,prize=21,remaining=1,higher=39)
                reject(playing,replace(won,prize=22),"offerMismatch")
                reject(playing,replace(won,remaining=2),"offerMismatch")
                nextOffer=ok(playing,won,0)
                paid2=ok(nextOffer,replace(claim,operation=6,parent=5),21)
                assert paid2.mgp==118 and paid2.active is None
                last=ok(nextOffer,replace(risk,operation=6,parent=5),0)
                finalOffer=ok(last,replace(won,operation=7,parent=6,prize=39,higher=None,remaining=0),0)
                reject(finalOffer,replace(risk,operation=8,parent=7),"exhausted")
                final=ok(finalOffer,replace(claim,operation=8,parent=7),39)
                assert final.mgp==136 and final.active is None
                assert api.transition(final,clear,enabled=True)[0]==final
                reject(replace(finalOffer,mgp=w.DATA["maxMgp"]),replace(claim,operation=8,parent=7),"overflow")
                new=ok(final,replace(opening,operation=9,visit=replace(v,token=303)),-3)
                reject(new,replace(claim,operation=10,parent=9),"foreign")
                assert w.transition(final,w.Request(11,"admit",outside,True),enabled=True)[0].active==outside
                count["paths"]+=1
    return count


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    report,raw=collect()
    with TemporaryDirectory(dir=HERE) as tmp:
        for source in [HERE.parent/"activities/arcade/rules.patch",PREV/"settlement.patch",patch()]:
            for action in (["--check"],[]):
                subprocess.run(["git","apply","--no-index",*action,str(source)],cwd=tmp,check=True,
                               env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        sys.path.insert(0,tmp)
        import arcade_challenge as api
        import arcade_wallet as w
        assert Path(api.__file__).resolve().parent==Path(tmp).resolve()
        report["synthetic"]=replay(api,w,raw)
    (HERE/"verified.json").write_bytes((json.dumps(report,indent=2,ensure_ascii=False)+"\n").encode("utf8"))
    print(report["synthetic"])


if __name__=="__main__":
    main()
