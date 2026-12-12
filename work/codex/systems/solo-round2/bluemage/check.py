from native import ROOT,rows,require_blocked
from bluemage import BlueBook
from exdio import Exh,load_page,read_col
h=Exh("HowToPage");guides={}
for page,_ in h.pages:
    for key,_,_,_,body in load_page("HowToPage",page)[3]:
        if key in (2502,2504):guides[key]=read_col(h,body,4)
assert "擊敗魔物" in guides[2502] and "24種" in guides[2504]
a=rows("AozAction",["Action","Rank"],{2})[2]
info=rows("AozActionTransient",["Description","Number"],{2})[2]
assert a["Action"]==11384 and info["Number"]==26 and "奧爾特羅斯" in info["Description"]
assert rows("BNpcName",["Singular"],{3047})[3047]["Singular"]=="奧爾特羅斯"
actions=rows("Action",["Name","ClassJob"],{3130,3131,11384,35121,35122})
assert all(v["Name"]=="4星噸" for v in actions.values()) and actions[11384]["ClassJob"]==36
s=BlueBook(True);fixture_bindings={(3047,3130):11384} # synthetic choice among four unverified same-name casts
require_blocked(lambda:BlueBook().witness(1,3047,3130,fixture_bindings))
assert not s.witness(1,3047,3130,{}) and not s.victory(1,11384,36,True,True,True)
assert s.witness(10,3047,3130,fixture_bindings)
assert not s.victory(11,11384,36,True,True,True) and not s.victory(10,11384,35,True,True,True)
assert not s.victory(10,11384,36,True,True,False) and not s.victory(10,11384,36,True,True,True)
s.witness(12,3047,3130,fixture_bindings)
assert s.victory(12,11384,36,True,True,True)
s.equip([11384]);require_blocked(lambda:s.equip([11384,11384]));require_blocked(lambda:s.equip([99999]))
s.known.update(range(1,26));s.equip(list(range(1,25)));require_blocked(lambda:s.equip(list(range(1,26))))
print("PASS TC Blue #26, no admission by matching name, witness/victory per spawn, no reroll and 24 active")