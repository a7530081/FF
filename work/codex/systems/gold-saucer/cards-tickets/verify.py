import json,os,subprocess,sys,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
src=(here/"cards_tickets.py").read_text("utf8").splitlines()
patch=here/"cards-tickets.patch"
patch.write_text("diff --git a/cards_tickets.py b/cards_tickets.py\nnew file mode 100644\n--- /dev/null\n+++ b/cards_tickets.py\n@@ -0,0 +1,%d @@\n"%len(src)+"".join("+"+s+"\n" for s in src),encoding="utf8",newline="\n")
def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError("expected rejection")
with tempfile.TemporaryDirectory(dir=here) as tmp:
    for p in (here.parent/"rules.patch",patch):
        subprocess.run(["git","apply","--no-index",p],cwd=tmp,check=True,env=os.environ|{"GIT_CEILING_DIRECTORIES":str(here)})
    sys.path.insert(0,tmp)
    from cards_tickets import SpecialMatch,TicketBook
    cards={1:(1,1,1,1),2:(10,10,10,10),3:(5,5,5,5)}
    decks=[[1,2,1,2,3],[2,1,2,1,3]]
    for rule in ([8],[10],[11],[10,11],[]):
        m=SpecialMatch(cards,decks,0,rule,enabled=True)
        if rule==[8]: reject(lambda:m.play(0,1,4))
        if 11 in rule:assert m.beats(1,10)==(10 not in rule)
        while m.turn is not None:m.solo_move(m.turn)
        assert sum(m.result()[0])==10
    for rule in (4,6):
        m=SpecialMatch(cards,decks,0,[rule],enabled=True)
        m.board[3]=(1,3);m.board[5]=(1,3)
        assert set(m.play(0,4,4))=={3,5}
    book=TicketBook(balance=100);buy=lambda i:book.buy("jumbo",1,i,10,"0012")
    reject(lambda:buy(1));book.enabled=True
    keys=[buy(i) for i in range(3)];reject(lambda:buy(3));reject(lambda:buy(1))
    key=keys[0];reject(lambda:book.redeem(key,"0012",{4:20},eligible=False))
    assert book.redeem(key,"0012",{4:20},eligible=True)==20 and book.balance==90
    reject(lambda:book.redeem(key,"0012",{4:20},eligible=True))
    key=book.buy("mini",2,0,5,(range(1,10),0))
    for slot in (1,2,3):book.tickets[key].reveal(slot)
    line=(0,1,2)
    assert book.redeem(key,line,{6:7},eligible=True,permitted_lines={line})==7 and book.balance==92
print("PASS 5 full games; Same/Plus direct flips; two ticket lifecycles, limits, payout and retry")
