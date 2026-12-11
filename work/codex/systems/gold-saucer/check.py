import json
from pathlib import Path
from saucer import MiniTicket, ordered_play, paired_flips, weekly_matches

data=json.loads((Path(__file__).resolve().parents[1]/"out/catalog.json").read_text("utf-8"))
assert len(data["cards"])>400 and "2邊" in data["rules"]["4"][1]
assert [weekly_matches("0123",w) for w in ["1234","9993","9923","9123","0123"]]==list(range(5))
def reject(f):
    try:
        f()
    except (ValueError,KeyError):
        return
    raise AssertionError("Unexpected acceptance")
reject(lambda:weekly_matches("１２３４","1234"))
t=MiniTicket(tuple(range(1,10)),0)
line=(0,1,2)
reject(lambda:t.settle(line,{line},{6:8}))
for c in (1,2,3):
    t.reveal(c)
reject(lambda:t.reveal(4))
reject(lambda:t.settle(line,{line},{}))
assert not t.settled and t.settle(line,{line},{6:8})==8
reject(lambda:t.settle(line,{line},{6:8}))
assert paired_flips(4,[(0,3,3,True),(2,4,4,True)])=={0,2}
assert not paired_flips(4,[(0,3,3,True),(2,4,2,True)])
assert paired_flips(6,[(0,3,2,True),(2,1,4,True),(3,1,1,True)])=={0,2}
reject(lambda:paired_flips(6,[(0,2,3,True),(0,1,4,True)]))
assert ordered_play(list(data["cards"])[:5])==next(iter(data["cards"]))
print("PASS native catalog, weekly 0..4 suffix, mini reveals and one-time settlement, rules 4/6/8")

from saucer import BasicMatch

cards={key:value["sides"] for key,value in data["cards"].items()}
decks=[list(cards)[:5],list(cards)[5:10]]
guide=data["basicGuide"]
assert "5張" in guide["41"][0] and "相鄰邊" in guide["46"][0] and "最後一張" in guide["47"][0]
reject(lambda:BasicMatch(cards,decks,0,[4]))
reject(lambda:BasicMatch(cards,[decks[0][:4],decks[1]],0))
for starter in (0,1):
    def walk():
        game=BasicMatch(cards,decks,starter)
        reject(game.result)
        reject(lambda:game.play(1-starter,0,0))
        reject(lambda:game.play(starter,-1,0))
        moves=[game.solo_move(starter)]
        assert moves==[(0,0)] and len(game.hands[starter])==4
        reject(lambda:game.play(1-starter,0,0))
        while game.turn is not None:
            moves.append(game.solo_move(game.turn))
        assert len(moves)==9 and len(game.hands[1-starter])==1
        counts,winner=game.result()
        assert sum(counts)==10 and winner==(None if counts[0]==counts[1] else int(counts[1]>counts[0]))
        reject(lambda:game.play(starter,0,1))
        return moves,counts,winner
    assert walk()==walk()
# Four different facing sides are compared; ties do not flip, and corners cannot wrap.
for neighbor,attack_side,defend_side in ((1,0,1),(7,1,0),(3,2,3),(5,3,2)):
    for value in (4,5,6):
        a=[1]*4; b=[10]*4
        a[attack_side]=value; b[defend_side]=5
        game=BasicMatch({"a":a,"b":b},[["a"]*5,["b"]*5],1)
        game.play(1,0,neighbor)
        assert game.play(0,0,4)==([neighbor] if value>5 else [])
game=BasicMatch({"a":[1]*4},[["a"]*5,["a"]*5],0)
for cell in range(9):
    game.play(cell%2,0,cell)
assert game.result()==((5,5),None)
game=BasicMatch({"a":[1]*4,"b":[10]*4},[["a"]*5,["b"]*5],0)
game.play(0,0,2)
assert game.play(1,0,3)==[]
print("PASS native basic rules, turn rejection, both starters, 9 moves, four directions, ties, deterministic NPC, hand-inclusive scores")
