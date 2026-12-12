from racing import *
from native import read
ranks=read("ChocoboRaceRank",[0,1,2,3])
races={tuple(v) for k,v in read("ChocoboRace",[0,1]).items() if k}
pages=read("HowToPage",[4]);text=read("GoldSaucerTextData",[0]);talk=read("GoldSaucerTalk",[17])
assert "只能同時登記一隻" in pages[1892][0] and "40級" in pages[1910][0]
assert "登記" in talk[123][0] and [text[k][0] for k in range(30,38)]==[f"第{i}名" for i in range(1,9)]
for rank in range(2,15):
    lo,hi,_,fee=ranks[rank]
    for _,track in (pair for pair in races if pair[0]==rank):
        assert registration(7,rank,track,lo,fee,races,ranks)==0
        assert registration(7,rank,track,hi,fee+1,races,ranks)==1
        for bird,rating,balance in [(0,lo,fee),(7,hi+1,fee),(7,lo-1,fee),(7,hi,fee-1)]:
            try:registration(bird,rank,track,rating,balance,races,ranks)
            except ValueError:continue
            raise AssertionError(rank)
assert not retirement_eligible_for_breeding(39) and retirement_eligible_for_breeding(40)
order=[]; entrants=list(range(8))
assert [record_finish(order,c,entrants) for c in entrants]==list(range(1,9))
assert record_finish(order,7,entrants)==8 and len(order)==8
print("PASS native normal ranks 2..14, eligibility bounds/fee/track, eight places and breeding retirement")
