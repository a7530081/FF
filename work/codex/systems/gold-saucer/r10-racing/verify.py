"""Compare the R10 lead against local TC sheets; apply the proposal inside a private directory and replay it."""
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import base64, gzip, hashlib, importlib.util, json, subprocess, sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
sys.path.insert(0,str(ROOT/"work/codex/sb-base/tools"))
from routes import EXD, scan

def native(table, ids, cols):
    answer={i:v for i,v in scan(table,list(range(cols))) if i in ids}
    assert set(answer)==set(ids)
    lead=ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/data/rows"/(table.lower()+"_tc.jsonl.gz")
    with gzip.open(lead,"rt",encoding="utf8") as f:
        hinted={r["row_id"]:r["values"] for line in f if (r:=json.loads(line))["row_id"] in ids}
    hinted={i:[base64.b64decode(x["raw_base64"],validate=True).decode("utf8") if isinstance(x,dict) else x for x in row] for i,row in hinted.items()}
    assert hinted==answer
    return dict(rows=answer,source=lead.name,tcHeaderSha256=hashlib.sha256((EXD/(table+".exh")).read_bytes()).hexdigest())

def main():
    pot=native("ChocoboRaceItem",{0,1},3)
    abilities=native("ChocoboRaceAbility",{41,42,43},5)
    assert pot["rows"][1]==["陸行鳥治療劑","恢復自身最大體力的10%。",70102] and pot["rows"][0][0]=="沒有道具"
    for id,pct in [(41,50),(42,65),(43,80)]:
        r=abilities["rows"][id]
        assert r[1]==f"恢復體力時的恢復量增加{pct}%。" and r[3:]==[13,pct]
    body=(HERE/"race_potion.py").read_text("utf-8-sig").splitlines()
    target="race_potion.py"
    patch=HERE/"racing-potion.patch"
    patch.write_text(f"diff --git a/{target} b/{target}\nnew file mode 100644\n--- /dev/null\n+++ b/{target}\n@@ -0,0 +1,{len(body)} @@\n"+"".join("+"+l+"\n" for l in body),"utf8",newline="\n")
    with TemporaryDirectory(dir=HERE) as temp:
        root=Path(temp)
        subprocess.run(["git","init","-q"],cwd=root,check=True)
        subprocess.run(["git","apply",patch],cwd=root,check=True)
        spec=importlib.util.spec_from_file_location("temporary_race_potion",root/target)
        rule=importlib.util.module_from_spec(spec);spec.loader.exec_module(rule)
        R,E,apply=rule.Racer,rule.UsedItem,rule.apply_potion
        # Raw stamina units need not divide evenly. Expectations stay rational.
        initial=R("race-a",7,"slot-a",1,Fraction(12),Fraction(101),())
        e=E("race-a",7,"slot-a",1,True)
        assert apply(initial,e) is None
        rows=[]
        for mods,inc in [((),Fraction(101,10)),((41,),Fraction(303,20)),((42,),Fraction(3333,200)),((43,),Fraction(909,50))]:
            r=replace(initial,recovery_abilities=mods)
            new=apply(r,e,enabled=True)
            assert new.stamina==r.stamina+inc and new.held==0 and new.pickup=="" and r.held==1
            assert apply(new,e,enabled=True) is None
            rows.append(dict(modifier=list(mods),restored=str(inc),before=str(r.stamina),after=str(new.stamina)))
        boundary=replace(initial,maximum=100,stamina=90)
        assert apply(boundary,e,enabled=True).stamina==100
        assert apply(replace(initial,stamina=0),e,enabled=True).stamina==Fraction(101,10)
        invalid=[(initial,replace(e,**k)) for k in [dict(race="other"),dict(bird=11),dict(item=2),dict(confirmed=False),dict(pickup="old")]]
        invalid.extend((replace(initial,**k),e) for k in [dict(stamina=100),dict(stamina=101),dict(stamina=-1),dict(maximum=0),dict(held=0),dict(held=2),dict(recovery_abilities=None),dict(recovery_abilities=(40,)),dict(recovery_abilities=(41,42)),dict(stamina=0.1)])
        for r,event in invalid:assert apply(r,event,enabled=True) is None
        # Old network receipt after a fresh pickup of the same item must never consume the new item.
        nextslot=replace(new,held=1,pickup="slot-b")
        assert apply(nextslot,e,enabled=True) is None and apply(nextslot,replace(e,pickup="slot-b"),enabled=True) is not None
    out=dict(native=dict(potion=pot,abilities=abilities),replay=rows,boundaries=["zero","exact maximum"],rejected=len(invalid),staleAfterNewPickup=True,duplicateAfterConsumption=True,defaultClosed=True)
    (HERE/"verified.json").write_text(json.dumps(out,ensure_ascii=False,indent=1)+"\n","utf8")
    print(len(rows),len(invalid),rows[-1])

if __name__=="__main__":main()
