from arcade import award,mining_attempts,logging_speed,exhausted_gauge
from native import read
rows=read("GoldSaucerArcadeMachine",[39,40,41])
names={v[0]:v for v in rows.values() if v[0]}
assert len(names)==6
assert all(x in names["怪物投籃"][1] for x in ("1分～2分：20","3分～4分：30","5分以上：50"))
assert [award("怪物投籃",i) for i in range(1,7)]==[20,20,30,30,50,50]
for k in ["大球","小球"]:
    assert f"{k}：{award('莫古抓球機',k)}金碟幣" in names["莫古抓球機"][1]
for machine in ["重擊伽美什","強襲水晶塔"]:
    for hit in ["打得好","打得漂亮","全力一擊"]:
        assert f"{hit}：{award(machine,hit)}金碟幣" in names[machine][1]
for diff in ("泰坦","毛爾波爾","仙人掌怪"):
    assert f"{diff}：{mining_attempts(diff)}次" in names["礦脈探索"][1]
    assert f"{diff}：{logging_speed(diff)}" in names["孤樹無援"][1]
assert all("能量表歸零" in names[m][2] for m in ("礦脈探索","孤樹無援"))
assert exhausted_gauge(0) and not exhausted_gauge(1)
for fn,args in [(award,("怪物投籃",-1)),(award,("莫古抓球機","未知")), (mining_attempts,("無",)),(exhausted_gauge,(-1,))]:
    try:fn(*args)
    except (KeyError,ValueError):continue
    raise AssertionError(args)
print("PASS 6 arcade rows, score boundaries, native grades and difficulty, invalid inputs")
