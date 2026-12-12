"""Join territory 506 facility placements to TC object names and tutorial objectives."""
import json
from collections import Counter
from pathlib import Path
import sqlite3
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1]))
from native import Exh, read

root = Path("D:/Download/nj4h96")
source = "bg/ffxiv/sea_s1/pvp/s1p3/level/planmap.lgb"
with sqlite3.connect((root/"index/assets.sqlite").as_uri()+"?mode=ro", uri=True) as db:
    entry, = db.execute("SELECT json FROM scenes WHERE game_path=?", (source,)).fetchone()
plan = json.loads((root/entry).read_bytes())
layer, = [layer for group in plan["groups"] for layer in group["layers"] if layer["name"] == "LVD_gimmick_01"]
objects = [i for i in layer["instances"] if i["type"] == "EventObject"]
visuals = [i for i in layer["instances"] if i["type"] == "SharedGroup"]
assert len(objects) == len(visuals) == 16
names = read("EObjName", [0])
facilities = []
for o in sorted(objects, key=lambda obj:obj["id"]):
    mates = [v for v in visuals if all(abs(a-b) < .011 for a,b in zip(v["pos"], o["pos"]))]
    v, = mates
    facilities.append(dict(instance=o["id"], base=o["baseId"], name=names[o["baseId"]][0],
                           position=o["pos"], visual=v["id"], asset=v["asset"].split("/")[-1]))
for positive in (True, False):
    assert Counter(f["name"] for f in facilities if (f["position"][2] > 0) == positive) == {
        "萌寵之門":3,"奧秘核石":3,"防禦盾":1,"探索眼":1}
yell = read("NpcYell", [next(i for i,c in enumerate(Exh("NpcYell").cols) if c[0] == 0)])
prompts = {i:yell[i][0] for i in (2591,2594,2596,2597,2598,2599,2600,2604)}
assert "奧秘核石B" in prompts[2598] and "防禦盾" in prompts[2599] and "徹底破壞" in prompts[2600]
assert "敵方沒有奧秘核石" in prompts[2604] and "打倒頭目即可勝利" in prompts[2604]
print(json.dumps(dict(territory=506,source=source,layer=layer["name"],facilities=facilities,prompts=prompts),ensure_ascii=False,indent=2))
