"""Apply two existing/new patches to an isolated tree; play complete hands with fixed fixtures."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
if not os.environ.get("SOLO_HAND_FIXTURE"):
    out=here/"local";out.mkdir(exist_ok=True)
    tree=Path(tempfile.mkdtemp(dir=out))
    for cmd in (["git","init","-q"],["git","apply",str(here.parent/"rules.patch")],["git","apply",str(here/"rules.patch")]):
        subprocess.run(cmd,cwd=tree,check=True)
    env=dict(os.environ,SOLO_HAND_FIXTURE="1",PYTHONPATH=str(tree)+os.pathsep+str(here.parents[1]),PYTHONDONTWRITEBYTECODE="1",PYTHONUTF8="1")
    subprocess.run([sys.executable,"-B","-X","utf8",__file__,*sys.argv[1:]],env=env,cwd=tree,check=True)
    sys.exit()
from native import read
from solo_hand import SoloHand,discard_choice
from mahjong import shapes

def play(eobj,seed):
    game=SoloHand.seeded({68737},eobj,True,seed,enabled=True)
    assert len(game.dead)==14 and len(game.live)==70 and all(len(h)==13 for h in game.hands)
    for _ in range(71):
        if game.phase=="ended":break
        if game.turn:
            game.npc()
        else:
            tile=game.draw(0)
            if tile is not None and not game.tsumo(0):
                # Seat 0 uses a scripted test player's action via the public discard method.
                game.discard(0,discard_choice(game.hands[0]))
    assert game.phase=="ended" and game.outcome
    game.conserved()
    return game

def reject(fn):
    try:fn()
    except (ValueError,PermissionError):return
    raise AssertionError("illegal move accepted")

labels=read("EmjAddon",[0]);addons=read("Addon",[0])
assert all(labels[i][0]==w for i,w in [(14,"自摸！"),(29,"四風子連打"),(30,"荒牌平局"),(43,"東家"),(44,"南家"),(45,"西家"),(46,"北家")])
assert "僅用抓到的牌和牌" in labels[256][0] and addons[12282][0]=="門前清自摸"
objects=[2009669,2009707,2009708]
if "--find" in sys.argv:
    for seed in range(300):
        g=play(objects[0],seed)
        if g.outcome["kind"]=="closed-self-draw":print(seed,g.outcome,len(g.actions))
    sys.exit()
wall=list(range(136))
reject(lambda:SoloHand({68737},objects[0],True,wall))
reject(lambda:SoloHand(set(),objects[0],True,wall,True))
reject(lambda:SoloHand({68737},objects[0],True,[0]*136,True))
g=SoloHand.seeded({68737},objects[0],True,91,True)
reject(lambda:g.npc());reject(lambda:g.draw(1));reject(lambda:g.discard(0,g.hands[0][0]))
g.draw(0);assert not g.tsumo(0);reject(lambda:g.draw(0));reject(lambda:g.discard(0,-1))
results=[]
for obj,seed in zip(objects,[0,41,11]):
    g=play(obj,seed)
    again=play(obj,seed)
    assert g.outcome==again.outcome and g.actions==again.actions
    reject(lambda:g.draw(g.turn));reject(lambda:g.discard(g.turn,0))
    results.append(dict(eobj=obj,table=g.table,seed=seed,outcome=g.outcome,draws=sum(a[0]=="draw" for a in g.actions),
                        discards=[len(pile) for pile in g.discards],remaining=len(g.live),actions=g.actions))
assert [r["outcome"]["kind"] for r in results]==["closed-self-draw","closed-self-draw","exhaustive-draw"]
assert results[0]["outcome"]["winner"]==0 and results[1]["outcome"]["winner"]==2
assert results[2]["draws"]==70 and results[2]["remaining"]==0
# Lay the four physical east tiles in the opening hand of each seat.
fixed=list(range(136))
for pos,tile in zip([0,4,8,12],range(108,112)):
    source=fixed.index(tile);fixed[pos],fixed[source]=fixed[source],fixed[pos]
four=SoloHand({68737},objects[0],True,fixed,True)
for seat in range(4):
    four.draw(seat);four.discard(seat,108+seat)
assert four.outcome=={"kind":"four-identical-first-winds"}
print(json.dumps(results,ensure_ascii=False))
