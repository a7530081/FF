from pathlib import Path
from collections import Counter
import hashlib
import json
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[6]
ARENA=HERE.parent/"arena-evidence"
sys.path[:0]=[str(ROOT/"work/codex/sb-base/tools"),str(ROOT/"tools/territory"),str(ROOT/"tools/scene_bridge")]
from routes import scan,EXD,Exh
import _spawn_native as native
from lgb_probe import parse

def refusal(call):
    try:call()
    except ValueError:return
    raise AssertionError("invalid trace accepted")

def addition(name,text):
    lines=text.splitlines()
    return f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+s+"\n" for s in lines)

def main():
    git=lambda *args,cwd=ROOT:subprocess.check_output(["git",*map(str,args)],cwd=cwd)
    base=git("rev-parse","origin/main").decode().strip()
    arena=json.loads((ARENA/"evidence.json").read_bytes())
    facilities=arena["facilities"]
    source=arena["source"]
    binary,_=native.read(source)
    layer,=[l for g in parse(binary,True)["groups"] for l in g["layers"] if l["name"]=="LVD_gimmick_01"]
    objs={o["id"]:o for o in layer["objects"]}
    eobjs=dict(scan("EObjName",[0]))
    for f in facilities:
        o=objs[f["instance"]]
        assert o["type"]==45 and o["next4"]==f["base"] and eobjs[f["base"]][0]==f["name"]
        assert all(abs(a-b)<0.002 for a,b in zip(o["pos"],f["position"]))
    assert len(facilities)==16
    names=dict(scan("Companion",[0]))
    ids={1:"微炸彈",2:"自走人偶001號",3:"巧兒陸行鳥",5:"凶惡巨獸寶寶"}
    assert all(names[i][0]==n for i,n in ids.items())
    assert dict(scan("GoldSaucerContent",[3]))[59]==[552]
    assert dict(scan("ContentFinderCondition",[1,2,3,43]))[552]==[506,4,59,"第1關：新手教學"]
    assert dict(scan("MinionStage",[0]))[1]==["第1關：新手教學"]
    col=next(i for i,c in enumerate(Exh("NpcYell").cols) if c[0]==0)
    yells=dict(scan("NpcYell",[col]))
    phrases=["快速鍵","移動鏡頭","萌寵之門A","召喚預約列表","黃圈","所有的巧兒陸行鳥","擊破敵方","進行防守","凶惡巨獸寶寶",
             "發動特殊技","恢復HP","其他萌寵之門","所有巧兒陸行鳥","攻擊敵方中央","自走人偶001號","微炸彈","徹底破壞"]
    assert all(s in yells[i][0] for i,s in enumerate(phrases,2584))
    assert "頭目" in yells[2604][0] and "敵方沒有奧秘核石" in yells[2604][0]
    reduced=[{k:f[k] for k in ("instance","name","position")} for f in facilities]
    patch=HERE/"tutorial.patch"
    patch.write_text(addition("verminion_tutorial.py",(HERE/"tutorial.py").read_text("utf-8-sig"))+
                     addition("verminion-arena.json",json.dumps(reduced,ensure_ascii=False,indent=1)),encoding="utf8",newline="\n")
    fixtures=[]
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)/"copy"
        git("clone","--quiet","--local","--shared","--no-checkout",ROOT,tree)
        git("read-tree",base,cwd=tree)
        git("apply","--cached","--check",patch,cwd=tree)
        git("apply","--cached",patch,cwd=tree)
        for n in ("verminion_tutorial.py","verminion-arena.json"):
            (tree/n).write_bytes(git("show",":"+n,cwd=tree))
        sys.path.insert(0,str(tree))
        from verminion_tutorial import Tutorial,STEPS
        arena_rows=json.loads((tree/"verminion-arena.json").read_bytes())
        for side in (-1,1):
            gates=sorted(f["instance"] for f in arena_rows if f["name"]=="萌寵之門" and f["position"][2]*side>0)
            args=dict(cfc=552,own_side=side,gate_a=gates[0],gate_b=gates[1])
            refusal(lambda:Tutorial(arena_rows,**args))
            refusal(lambda:Tutorial(arena_rows,**(args|{"cfc":555}),enabled=True))
            game=Tutorial(arena_rows,enabled=True,**args)
            refusal(lambda:game.finish(host_confirmed_clear=True))
            units={101:3,102:3,103:2,104:1}
            for row,event,species,quantity,dest in STEPS:
                targets=game.locations.get(dest,{dest})
                target=next(iter(sorted(targets))) if dest else None
                eligible=[u for u,v in units.items() if species is None or v==species]
                picked=eligible if quantity=="all" else eligible[:1] if quantity else []
                opts=dict(target=target,roster=units,selected=picked)
                refusal(lambda:game.record(row+1,event,**opts))
                refusal(lambda:game.record(row,"wrong-event",**opts))
                refusal(lambda:game.record(row,event,**(opts|{"target":-999})))
                if quantity:
                    refusal(lambda:game.record(row,event,**(opts|{"selected":[999]})))
                if quantity=="all":
                    refusal(lambda:game.record(row,event,**(opts|{"selected":picked[:-1]})))
                game.record(row,event,**opts)
                refusal(lambda:game.record(row,event,**opts))
            refusal(game.finish)
            one=game.finish(host_confirmed_clear=True)
            assert one==game.finish(host_confirmed_clear=True) and one["reward"] is None
            fixtures.append(dict(side=side,steps=game.index,core=next(iter(game.locations["enemy-core-b"])),
                                 shield=next(iter(game.locations["enemy-shield"])),result=one))
    doc=dict(base=base,cfc=552,content=59,territory=506,minionStage=1,yellRows=list(range(2584,2601)),
             companionIds=ids,planmapSha256=hashlib.sha256(binary).hexdigest(),fixtures=fixtures)
    (HERE/"verified.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(base,fixtures)

if __name__=="__main__":
    main()
