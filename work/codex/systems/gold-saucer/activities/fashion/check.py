from fashion import FashionWeek
from native import read
p=read("HowToPage",[4]);a=read("Addon",[0]);themes=read("FashionCheckWeeklyTheme",[0])
assert "每週" in p[2390][0] and "除副武器外的11個" in p[2391][0]
assert "4次" in p[2392][0] and "100分" in p[2392][0] and "80分以上" in p[2393][0]
assert len({a[i][0] for i in range(11524,11535)})==11 and any(v[0] for v in themes.values())
s=FashionWeek("week A")
assert s.submit("week A","a",79)==("participation",)
assert s.submit("week A","a",79)==() and s.best==79
assert s.submit("week A","b",80)==("high-score",)
assert s.submit("week A","c",100)==() and s.submit("week A","d",77)==()
for args in [("week A","e",80),("week B","f",80),("week A","b",0),("week A","g",101)]:
    try:s.submit(*args)
    except ValueError:continue
    raise AssertionError(args)
assert s.best==100 and len(s.judgments)==4
assert FashionWeek("week B").submit("week B","a",82)==("participation","high-score")
print("PASS four weekly attempts; 79/80/100 boundaries, wrong week, conflict, retry, fresh week")
