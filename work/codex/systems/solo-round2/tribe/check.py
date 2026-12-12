from native import rows,require_blocked
from tribe import Reputation
quest_id=66758
q=rows("Quest",["Name","BeastTribe","BeastReputationRank","ReputationReward"],{quest_id})[quest_id]
t=rows("BeastTribe",["Name","CurrencyItem","MaxRank"],{1})
r=rows("BeastReputationRank",["RequiredReputation","Name"],{1,2,3,4})
assert q=={"Name":"收集占卜凶吉之物","BeastTribe":1,"BeastReputationRank":1,"ReputationReward":10}
assert t[1]["CurrencyItem"]==21076 and r[1]["RequiredReputation"]==150
s=Reputation(True)
require_blocked(lambda:Reputation().complete(0,quest_id,q,1,1,True,1))
for tribe,rank,quota in [(2,1,1),(1,0,1),(1,1,0)]:require_blocked(lambda:s.complete(0,quest_id,q,tribe,rank,True,quota))
for day in range(14):
    assert s.complete(day,quest_id,q,1,1,True,1) and not s.complete(day,quest_id,q,1,1,True,1)
assert not s.eligible_rankup(1,1,t,r)
assert s.complete(14,quest_id,q,1,1,True,1) and s.eligible_rankup(1,1,t,r)
assert not s.eligible_rankup(1,4,t,r)
print("PASS tribe 1 quest 66758, ten-unit reward, daily duplicate, 140/150 eligibility range and max rank")
