"""Checks for e27-open-dye. --rebuild also reads local TC sheets. Reads repo JSON (REPO_ROOT env or 4 levels up). Prints OK n checks or exits 1."""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("REPO_ROOT") or HERE.parents[2]).resolve()
T = json.loads((HERE / "dye-table.json").read_text("utf-8"))
fails, n = [], 0


def check(name, ok, detail=""):
    global n
    n += 1
    if not ok:
        fails.append(f"{name}: {detail}")


items = {r["id"]: r for r in json.loads((ROOT / "data/original-client/items/items.json").read_text("utf-8"))["rows"]}
reg = json.loads((HERE / "register.json").read_text("utf-8"))
check("closed candidate", reg.get("inert") is True and [row["questId"] for row in reg["questCandidates"]] == [66235]
      and reg["questCandidates"][0]["tier"] == "not installable" and bool(reg["questCandidates"][0]["blockedBy"]))
check("link 14 disabled", [(g["afterQuest"], g["link"], g["label"]) for g in reg["unlockLinkGrants"]] == [(66235, 14, "INFERRED")]
      and reg["unlockLinkGrants"][0]["defaultOn"] is False)
st = T["stains"]
check("129 stain rows 0..128", [s["stainRow"] for s in st] == list(range(129)))
check("stain 0 is no-dye and its item is turpentine", st[0]["name"] == "無染色" and st[0]["dyeItemName"] == "松節油")
used = st[1:126]
check("rows 126..128 are empty (no name, no dye item)", all(not x["name"] and x["dyeItem"] == 0 for x in st[126:]))
check("every stain 1..125 has a dye item named *染劑", all(x["dyeItem"] and x["dyeItemName"].endswith("染劑") for x in used))
check("dye item ids unique (rows 0..125)", len({x["dyeItem"] for x in st[:126]}) == 126)
check("dye items exist in items.json with ui category 55", all(items.get(x["dyeItem"], {}).get("ui") == 55 for x in st[:126]))
check("rgb is 6 hex digits", all(len(s["rgb"]) == 6 and int(s["rgb"], 16) >= 0 for s in st))
q = T["unlockQuest"]
check("quest id/level/issuer", q["questId"] == 66235 and q["level"] == 15 and q["issuer"]["enpcBaseId"] == 1004990 and q["issuer"]["territory"] == 140)
check("no previous quest / lock in TC sheet", q["previousQuests"] == [] and q["questLock"] == [])
check("required item is 柳橙汁 4745", q["requiredItem"]["item"] == 4745 and q["requiredItem"]["name"] == "柳橙汁" and 4745 in items)
check("reward items are three dyes x3", [(r["itemId"], r["count"]) for r in q["rewardItems"]] == [(5735, 3), (5762, 3), (5788, 3)])
check("reward general action 15 染色", q["generalActionReward"] == [{"id": 15, "name": "染色"}])
check("a juice vendor is placed in territory 140", any(p["territory"] == 140 for j in q["juiceVendors"] for s in j["sellers"] for p in s["placements"]))
check("ungated dye shops exist in the three starting cities", {p["territory"] for s in T["dyeShops"] if s["questGate"] is None for e in s["sellers"] for p in e["placements"]} >= {129, 131, 133})
check("quest rewards list contains 66235", any(r["quest"] == 66235 for r in T["questRewardDyes"]))
# not installed: nothing in the served catalogue knows 66235
for rel in ("data/original-client/quests/playable.json", "data/original-client/quests/definitions-e25c.json", "data/original-client/quests/definitions-e25d.json"):
    p = ROOT / rel
    ids = {row["questId"] for row in json.loads(p.read_text("utf-8"))["quests"]}
    check(f"66235 absent from {rel}", 66235 not in ids)
if "--rebuild" in sys.argv:
    sys.path.insert(0, str(HERE))
    import build_dye_table
    check("TC dye table rebuild", build_dye_table.build() == T)
check("counts match", T["counts"]["stains"] == 129 and T["counts"]["dyeItems"] == 126)
if fails:
    print("FAIL", *fails, sep="\n  ")
    sys.exit(1)
print(f"OK {n} checks")
