import json
from pathlib import Path
from housing import Estate

data = json.loads((Path(__file__).resolve().parents[1] / "out/catalog.json").read_text("utf-8"))
catalog = {area: {r["item"] for r in data[sheet]} for area, sheet in
           [("inside","HousingFurniture"),("yard","HousingYardObject")]}
plot = (data["landRows"][0], "fixture-slot")
vacant = {plot}
e = Estate.claim("owner", plot, vacant)
assert not vacant
def reject(action):
    try:
        action()
    except (ValueError, KeyError):
        return
    raise AssertionError("Invalid operation accepted")
reject(lambda: Estate.claim("other", plot, vacant))
reject(lambda: e.travel("owner", "inside"))
reject(lambda: e.travel("guest", "yard"))
for area in ("yard", "inside"):
    e.travel("owner", area)
    item = min(catalog[area] - catalog["inside" if area=="yard" else "yard"])
    inv = {item:1}
    args = ("owner", "a", item, (1,2,3,0), inv, catalog)
    reject(lambda: e.place(*args, lambda *_:False))
    assert inv[item] == 1 and not e.furnishings
    e.place(*args, lambda *_: True)
    assert inv[item] == 0
    reject(lambda: e.place(*args, lambda *_:True))
    reject(lambda: e.retrieve("other","a",inv))
    e.retrieve("owner","a",inv)
    reject(lambda: e.retrieve("owner","a",inv))
    assert inv[item] == 1 and not e.furnishings
e.travel("owner","yard")
e.travel("owner","outside")
print("PASS single owner, indoor/yard catalog, navigation, bounds rejection, inventory conservation, replay")
