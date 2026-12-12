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
from mahjong import solo_table
from native import ROOT
import sys
sys.path[:0]=[str(ROOT/"tools/story"),str(ROOT/"tools/territory")]
import _spawn_native as archive, luab_decode as lua
chunk,info=archive.read("game_script/custom/005/cmngscemjgametable_00547.luab")
assert info["sha256"]=="a668c2167e0f73f3b6688cb402f51905870985f5640c9ee40d0b3d3285191ad3"
proto=lua.parse(chunk)
def constants(p):
    return [*p.consts,*(c for child in p.protos for c in constants(child))]
symbols=constants(proto)
assert all(s in symbols for s in ("IsQuestCompleted","GetTableNo","IsEventObject","OpenEmjSolo","YesNo"))
v=read("CustomTalk",range(3,63))[721443]
args=dict(zip(v[:30],v[30:]))
assert args["QUEST0"]==68737
assert [solo_table(True,args[f"EOBJ_EMJ{i}"],True) for i in (1,2,3)]==[0,1,2]
assert solo_table(True,0,True) is None and solo_table(False,2009669,True) is None and solo_table(True,2009669,False) is None
assert [addons[args["EMJ_VS_NPC_NAME_"+k]][0] for k in "ABCDEFGHI"]==["魔石精","莫古利","曼德拉草","陸行鳥","炸彈","仙人掌怪","提燈怪","凶惡巨獸","毛爾波爾"]
print("PASS native solo-table EObj IDs, quest 68737, three class selectors and nine NPC labels")
