from mahjong import *
from native import read
table=read("custom/005/CmnGscEMJGameTable_00547",[1]);texts=read("EmjAddon",[0]);addons=read("Addon",[0])
assert all("桌" in table[i][0] and "進行對戰" in table[i][0] for i in range(3))
assert "4人同時立直" in texts[173][0] and "第一張牌均為同一張風牌" in texts[176][0]
assert "四組刻子" in texts[284][0] and "全種類么九牌" in texts[309][0] and addons[12316][0]=="七對子" and addons[12335][0]=="國士無雙"
assert shapes([0,1,2,3,4,5,9,10,11,30,30,30,29,29])=={"standard-shape"}
assert shapes([0,0,8,8,17,17,18,18,26,26,28,28,33,33])=={"七對子"}
assert shapes(list(TERMINALS_HONORS)+[30])=={"國士無雙"}
assert shapes([0,0,1,1,2,2,3,3,4,4,5,5,6,6])=={"七對子","standard-shape"}
assert not shapes([7,8,9,13,14,15,18,19,20,27,27,27,30,30])
assert not shapes([0,1,2,9,10,11,18,19,20,27,28,29,33,33])
for invalid in [[0]*14,list(range(13)),list(range(13))+[34]]:
    try:shapes(invalid)
    except ValueError:continue
    raise AssertionError(invalid)
assert abort_reason([0,1,2,3],[])=="four-riichi" and abort_reason([0,0,1,2],[]) is None
assert abort_reason([],[29]*4)=="four-identical-first-winds" and abort_reason([],[32]*4) is None
print("PASS 3 NPC table guides, 3 closed hand shapes, branch ambiguity, suit boundaries and 2 aborts")
