"""Apply the parent rules and test TC card values in private offline matches."""
from collections import Counter
import json, os, random, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
if "--fixture" not in sys.argv:
    with TemporaryDirectory(dir=HERE) as temp:
        subprocess.run(["git","init","-q"],cwd=temp,check=True)
        for patch in [HERE.parents[1]/"rules.patch",HERE.parent/"cards-tickets.patch",HERE/"rules.patch"]:
            subprocess.run(["git","apply",str(patch)],cwd=temp,check=True)
        paths = os.pathsep.join((temp,str(ROOT/"work/codex/sb-base/tools")))
        subprocess.run([sys.executable,"-B","-X","utf8",__file__,"--fixture"],cwd=temp,
                       env=dict(os.environ,PYTHONPATH=paths,PYTHONDONTWRITEBYTECODE="1"),check=True)
    sys.exit()
from routes import scan
from rematch_combo import SingleComboMatch,SuddenDeath
from saucer import BasicMatch
guide=dict((i,v[0]) for i,v in scan("custom/002/CmnGscTripleTriadGuide_00238",[1]) if 59<=i<=67)
for i,s in [(59,"2邊"),(60,"連擊"),(61,"一邊"),(62,"第9回合"),(63,"各自控制"),(64,"第5次再戰"),(65,"和相等"),(66,"連擊"),(67,"一邊")]:
    assert s in guide[i]
cards={i:r for i,r in scan("TripleTriadCardResident",[1,2,3,4]) if i and all(1<=n<=10 for n in r)}
ids=sorted(cards)[:10]
initial=[ids[:5],ids[5:]]
def rejected(fn):
    try: fn()
    except ValueError:return
    raise AssertionError("expected rejection")
def round_moves(g,seed):
    rng=random.Random(seed);cells=list(range(9));rng.shuffle(cells)
    moves=[]
    for cell in cells:
        actor=g.turn
        slot=rng.randrange(len(g.hands[actor]))
        moves.append((actor,slot,cell))
        g.play(actor,slot,cell)
    return moves
sd=SuddenDeath(cards,initial,0,enabled=True)
rejected(lambda:SuddenDeath(cards,initial,0))
rejected(sd.next_decks)
decks=initial
rounds=[]
for number in range(6):
    # Find a replayable draw on exactly the five cards actually controlled by each player.
    for seed in range(5000):
        probe=BasicMatch(cards,decks,number%2)
        moves=round_moves(probe,seed)
        if probe.result()[1] is None:
            break
    else:raise AssertionError("no draw fixture")
    for action in moves:sd.match.play(*action)
    assert sd.match.result()==((5,5),None)
    next_decks=sd.next_decks()
    rounds.append(dict(number=number,seed=seed,decks=decks,moves=moves,score=[5,5]))
    if number==5:
        assert next_decks is None
        rejected(lambda:sd.restart(decks,0))
    else:
        assert all(len(d)==5 for d in next_decks)
        assert Counter(sum(next_decks,[]))==Counter(ids)
        bad=[list(d) for d in next_decks]
        bad[0][0],bad[1][0]=bad[1][0],bad[0][0]
        rejected(lambda:sd.restart(bad,0))
        decks=[list(reversed(d)) for d in next_decks]
        sd.restart(decks,1-number%2)
assert sd.original==tuple(map(tuple,initial)) and sd.rematches==5
assert any(sorted(r["decks"][0])!=initial[0] for r in rounds)
win=SuddenDeath(cards,initial,0,enabled=True)
for seed in range(500):
    probe=BasicMatch(cards,initial,0)
    moves=round_moves(probe,seed)
    if probe.result()[1] is not None:break
for move in moves:win.match.play(*move)
assert win.next_decks() is None
rejected(lambda:win.restart(initial,1))
examples={}
for rule in (4,6):
    rejected(lambda:SingleComboMatch(cards,initial,0,rule))
    for seed in range(10000):
        game=SingleComboMatch(cards,initial,0,rule,enabled=True)
        rng=random.Random(seed);cells=list(range(9));rng.shuffle(cells)
        actions=[];seen=False;open_depth=False
        for cell in cells:
            actor=game.turn;slot=rng.randrange(len(game.hands[actor]))
            card=game.hands[actor][slot]
            before=(list(game.board),[list(h) for h in game.hands],actor)
            try:first,extra=game.waves(card,cell)
            except ValueError:
                rejected(lambda:game.play(actor,slot,cell))
                assert before==(game.board,game.hands,game.turn)
                examples.setdefault(f"{rule}-depth-open",dict(seed=seed,prior=actions,blocked=[actor,slot,cell]))
                open_depth=True
                break
            flips=game.play(actor,slot,cell)
            assert set(flips)==first|extra and all(game.board[n][0]==actor for n in flips)
            seen|=bool(extra)
            actions.append(dict(move=[actor,slot,cell],primary=sorted(first),combo=sorted(extra)))
        if seen and not open_depth:
            examples.setdefault(f"{rule}-full",dict(seed=seed,actions=actions,score=game.result()[0]))
        if f"{rule}-full" in examples and f"{rule}-depth-open" in examples:break
    assert f"{rule}-full" in examples and f"{rule}-depth-open" in examples
print(json.dumps(dict(cards=ids,rematches=rounds,nonDrawScore=win.match.result()[0],combo=examples),
                 ensure_ascii=False,indent=2))
