from minions import *
from native import read
pages=read("HowToPage",[4]); rules=read("MinionRules",[0,1]); talk=read("GoldSaucerTalk",[17])
assert "不足3隻" in talk[410][0] and challenge([1,2,3]) and not challenge([1,1,2])
assert "單人" in pages[2170][0] and "不設置寵物快速鍵同樣可以" in pages[2171][0]
for a,b in ADVANTAGE:
    assert f'「{b}」' in (pages[2181][0]+pages[2182][0])
    assert attack_relation(a,b)==1 and attack_relation(b,a)==-1 and attack_relation("機件",a)==0
assert all(rules[i][0] for i in range(1,8))
assert [summon_allowed(i,10,60,"動物") for i in range(1,8)]==[1,1,0,1,1,0,0]
assert [summon_allowed(i,25,61,"玩偶") for i in range(1,8)]==[0,0,1,0,0,0,1]
assert "不影響寵物召喚" in pages[2192][0] and "不會遭到" in pages[2193][0]
assert gate_access(True,False)=={"canSummon":True,"canTraverse":False,"protectedFromAttack":False}
assert gate_access(False,True)["protectedFromAttack"]
print("PASS admission, three advantages, neutral type, seven summon limits, destroyed gate rules")
