from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="4c3fb3a7"
if not __debug__:raise RuntimeError()
sys.path.insert(0,str(WORK/"hw-base/67153-service"))
import walking
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,driver,read
scope.BASE=scope.full.BASE=BASE
proof=[]
short=b.module(HAND/"short-main")
plans=[]
import subprocess,difflib
sys.path.insert(0,str(WORK/"systems/solo-round2"))
import native
levels=native.rows("Level",["Type","Object","Territory"])
def ring_rows(db):
    ids=set(range(38076,38081))
    assert not ids.intersection(x["id"] for x in db["rows"])
    assert db["equipSlotCategories"]["12"]==dict(slots=[11,12],blocked=[])
    cols=dict(name="Name",ui="ItemUICategory",slotCat="EquipSlotCategory",cjc="ClassJobCategory",lvEquip="LevelEquip",ilvl="LevelItem",stack="StackSize",buy="PriceMid",sell="PriceLow",mainModel="ModelMain",defPhys="DefensePhys",defMag="DefenseMag",unique="IsUnique",untradable="IsUntradable",canHq="CanBeHq",icon="Icon",rarity="Rarity",restrict="EquipRestriction",glam="IsGlamorous",repairJob="ClassJobRepair",materia="MateriaSlotCount",baseParamModifier="BaseParamModifier",desynth="Desynth")
    fields=list(cols.values())+[f"{name}[{i}]"for name in ["BaseParam","BaseParamValue"]for i in range(6)]
    source=native.rows("Item",fields,ids)
    assert set(source)==ids
    rows=[]
    for key in sorted(ids):
        v=source[key]
        r={name:v[f]for name,f in cols.items()if v[f]}
        assert r["slotCat"]==12 and r["ilvl"]==630 and r["lvEquip"]==90 and r["stack"]==1 and not v["CanBeHq"]
        assert str(r["cjc"]) in db["classJobCategories"]
        r.update(id=key,slots=[11,12],mainModel=str(r["mainModel"]),params=[[v[f"BaseParam[{j}]"],v[f"BaseParamValue[{j}]"]]for j in range(6)if v[f"BaseParam[{j}]"]])
        rows.append(r)
    return rows
generated=[]
book=json.loads((WORK.parents[1]/"data/original-client/items/items.json").read_bytes())
extra_rings=ring_rows(book)
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([70281,70282,70289]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==90
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    slots={70281:[[1],[6],[11,12,13],[23],[35]],70282:[[4],[10],[14],[18],[22],[25]],70289:[[0,1,2,3],[5],[6],[7],[9],[12]]}[n]
    defs=[(int(f[7:]),tab[r[i+1][3]])for f,r in ops.items()if f.startswith('OnScene')for i,x in enumerate(r)if x[3]=='PlayCutScene']
    assert defs=={70281:[(1,3160)],70282:[(6,3161),(21,3162),(26,3163)],70289:[(9,3185),(13,3186),(17,3187),(17,3188),(17,3189)]}[n]
    assert k['issuer']['territoryId']=={70281:819,70282:820,70289:962}[n]
    if n==70281:
        assert ops['GetTodoArgs'][32][2]==3
        for j,level in enumerate([9930665,9930668]):
            assert tab[f'EVENTRANGE{j}']==level and levels[level]==dict(Type=49,Object=5000000,Territory=820)
            assert [([z[3]for z in ev[:pc]if str(z[3]).startswith("SEQ_")][-1],ev[pc+4][3])for pc,x in enumerate(ev)if x[3]==f'EVENTRANGE{j}']==[('SEQ_3','EFFECT0'),('SEQ_4','EFFECT0')]
    if n==70289:assert ops["GetTodoArgs"][16][2]==4
    menus=[(int(f[7:]),next(z[2]for z in r[i+1:]if z[0]=='CALL')-3)for f,r in ops.items()if f.startswith("OnScene") for i,x in enumerate(r)if x[3]=="Menu"]
    assert menus=={70281:[(3,2)],70282:[],70289:[(1,2),(8,3),(8,3)]}[n]
    def field(i,key):return t[f"QuestListenerParams[{i}].{key}"]
    assert len(slots)==len(k["steps"])-1
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        for slot in slots.pop(0):
            actor=field(slot,"Listener")
            kind=field(slot,"QuestUInt8A")
            assert field(slot,"ActorSpawnSeq")==stage
            bit=slot-10 if n==70281 and stage==3 else slot+1 if n==70289 and stage==1 else 0
            territory={70281:[820]*5,70282:[817,817,817,817,815,819],70289:[962,962,962,962,987,962]}[n][-1 if stage==255 else stage-1]
            if bit:
                r=ops["IsAnnounce"]
                assert any(tab.get(r[i-11][3])==actor and r[i+2][2]==bit for i,x in enumerate(r)if x[3]=="GetQuestBitFlag8")
            if n==70282 and stage==2:assert actor==field(11,'Listener')==1029197 and field(11,'Behavior')==33710 and field(11,'QuestUInt8A')==23
            m,=[i for i in marker if levels[i]["Object"]==actor]
            level=m
            if stage==255:assert actor==k['receiver']['enpcBaseId']
            assert levels[m]["Territory"]==territory
            area=levels[m]["Territory"]
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=20
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(x["itemId"],x["count"])for x in fixed]=={70281:[],70282:[],70289:[(41469,1)]}[n]
    if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"])==(fixed[0]["itemId"],1)
    options=k["rewards"]["optionalItems"]
    if n==70282:
        assert [(x["itemId"],x["name"],x["count"],x["hq"]) for x in options]==[(x["id"],x["name"],1,False)for x in extra_rings]
        (HERE/"ring-overlay.json").write_bytes((json.dumps(dict(enabled=False,rows=extra_rings),indent=1,ensure_ascii=False)+"\n").encode())
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Plan=defs,Menus=menus,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=",".join("new(%d,1,false)"%x["itemId"] for x in fixed)
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"ew-base/dualcount-proof/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (DualCountProofManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (SatchelProofManaged(questId)) return Refuse("'+action+'",questId,"satchelproof-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","SatchelProofSettlement",body.replace("PaySun","PaySatchelProof"))
patch=walking.write_patch(HERE/"satchelproof.patch","EventSatchelProof",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"ew-base/dualcount-proof/verified.json")["patches"]]+[guard,pay,patch]
def reviewed_catalog(tree):
    import shutil
    from hashlib import sha256
    stable=scope.full.stable
    temp=tree/"book"
    temp.mkdir()
    shutil.copyfile(stable.HERE/"stable.patch",tree/"stable.patch")
    stable.HERE=tree
    shared=stable.isolate(temp)
    full=shared.module("full",HAND/"full-named-catalog/verify.py")
    assert full.common is shared
    def compose(ref,name):
        full.BASE=ref
        dst=tree/name
        dst.mkdir()
        book,_,_,report=full.compose(dst)
        return shared.read(book/"catalog.json"),report["sha256"]
    old,original=compose("052d98a7","reviewed")
    assert original in {read(HAND/"multi-talk-audit/verified.json")["fullDigest"],"cb11a72a78e3f95847b7f8e4a7a8a060652ea86fe7dd6581dd216cd0be22dffc"}
    rows,current=compose(BASE,"whole")
    def playable(ref):
        return json.loads(subprocess.check_output(["git","show",ref+":data/original-client/quests/playable.json"],cwd=WORK))
    a,c=playable("052d98a7"),playable(BASE)
    extra=c["quests"][len(a["quests"]):]
    assert [x["questId"] for x in extra]==[66284,66086]
    assert dict(c,quests=c["quests"][:-2])==a
    replaced={x["questId"]:x for x in extra}
    assert len(rows["quests"])==5239 and rows["registered"] is False
    diff=[x["questId"] for x,y in zip(old["quests"],rows["quests"],strict=True) if x!=y]
    print("catalog diff",diff,original,current,flush=True)
    assert set(diff)==set(replaced)
    assert dict(old,quests=[replaced.get(x["questId"],x) for x in old["quests"]])==rows
    (tree/driver.BOOK).mkdir(exist_ok=True,parents=True)
    shared.write(tree/driver.BOOK/"complete.json",rows)
    (HERE/"catalog-check.json").write_text(json.dumps(dict(source="052d98a7",base=BASE,original=original,current=current,changed=diff,unchanged=5239-len(diff)),indent=1)+"\n",encoding="utf8")
scope.full.catalog=reviewed_catalog
def setup(tree):
    db=json.loads((tree/"data/original-client/items/items.json").read_bytes())
    overlay=read(HERE/"ring-overlay.json")
    assert overlay["enabled"] is False and db==book
    db["rows"].extend(overlay["rows"])
    db["rows"].sort(key=lambda x:x["id"])
    (tree/"satchel-items.json").write_bytes(json.dumps(db,ensure_ascii=False).encode())
    (tree/"satchelproof.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==72 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
