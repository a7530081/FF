"""E27 c5-sys-hunts checker (read-only): the committed hunts-table.json equals a fresh build from the TC sheets, and the facts the
lane relies on hold in the sheets and in the repo's decoded scripts. Writes only a temporary file in the system temp folder.
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/e27-sys-hunts/check_hunts.py
The C# offline replay (HuntBills.SelfCheck) is run separately; see work/e27/lanes/c5-sys-hunts/STATUS.md.
"""
import json, os, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("REPO_ROOT", HERE.parents[2]))
n = 0


def ok(cond, what):
    global n
    if not cond:
        raise SystemExit("FAIL " + what)
    n += 1


def inert(reg):
    return (reg.get("enabled") is False and reg.get("register") == [] and
            reg["switch"]["name"] == "OF_E27_HUNTS" and reg["switch"]["default"] == "off")


reg = json.loads((HERE / "register.json").read_bytes())
ok(inert(reg), "must remain disabled")
ok(not inert(dict(reg, enabled=True)), "unexpected activation accepted")
ok(not inert(dict(reg, register=[1])), "unexpected bill registration accepted")
ok(not inert(dict(reg, switch=dict(reg["switch"], default="on"))), "unexpected switch default accepted")
table = json.loads((HERE / "hunts-table.json").read_bytes())
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / "t.json"
    env = dict(os.environ, REPO_ROOT=str(ROOT))
    subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(HERE / "build_hunts_table.py"), "--out", str(out)], check=True, env=env,
                   stdout=subprocess.DEVNULL)
    fresh = json.loads(out.read_bytes())
ok(fresh == table, "committed hunts-table.json equals a fresh build from the sheets")

types = {t["id"]: t for t in table["orderTypes"]}
targets = {t["id"]: t for t in table["targets"]}
orders = {o["id"]: o["lines"] for o in table["orders"]}
rewards = {r["id"]: r for r in table["rewards"]}
# MobHuntOrderType rows 0 / 4 (ARR daily / weekly).
ok((types[0]["orderStart"], types[0]["orderAmount"], types[0]["eventItem"], types[0]["eventItemName"], types[0]["quest"]) == (1, 50, 2001361, "怪物通緝令", 0),
"type 0 = bills 1..50, EventItem 2001361 怪物通緝令")
ok(types[4]["orderStart"] == 51 and types[4]["orderAmount"] == 17 and types[4]["eventItemName"] == "危險標的怪物通緝令", "type 4 = bills 51..67, 危險標的怪物通緝令")
ok(len(types) == 22, "22 order types")
# Bill 1 (Codex claim re-checked) and its five subrows.
l1 = orders[1]
ok([x["sub"] for x in l1] == [0, 1, 2, 3, 4], "bill 1 has subrows 0..4")
ok(l1[0] == {"sub": 0, "target": 1, "neededKills": 3, "type": 1, "rank": 2, "reward": 1}, "bill 1/0 = target 1, 3 kills, reward 1")
ok(targets[1]["bnpcNameId"] == 785 and targets[1]["name"] == "伐木巨人", "target 1 = BNpcName 785 伐木巨人")
ok(targets[1]["mapId"] == 53 and targets[1]["territoryId"] == 155 and targets[1]["territoryMapBack"] == 53, "Map 53 -> territory 155 -> Map 53")
ok(targets[1]["inSpawns"], "785 has an ambient group in data/original-client/spawns/155.json")
ok(rewards[1]["GilReward"] == 1000 and rewards[1]["CurrencyReward"] == 8 and rewards[1]["ExpReward"] == 0, "reward 1 = 0 exp, 1000 gil, currency 8")
ok(rewards[2]["GilReward"] == 2000 and rewards[2]["CurrencyReward"] == 20 and rewards[3]["GilReward"] == 5000, "rewards 2 and 3")
ok(targets[4]["fateId"] == 366 and targets[4]["fateName"] == "為老不尊——長腿老爹" and targets[4]["territoryId"] == 140, "target 4 is a FATE mark (Fate 366)")
# Every target resolves Map -> TerritoryType -> Map (the TerritoryType label of MobHuntTarget is a Map link).
ok(all(t["territoryMapBack"] == t["mapId"] for t in table["targets"] if t["territoryId"]), "all targets: TerritoryType.Map points back to the Map")
# ARR lines: Type 2 <=> FATE, Type 3 = weekly elite; names verbatim and non-empty.
arr = table["arrLines"]
ok(len(arr) == 267, "267 ARR lines")
ok(all(x["name"] for x in arr), "every ARR line has a non-empty BNpcName")
kinds = Counter((x["orderType"], x["fateId"] != 0) for x in arr)
ok(kinds == Counter({(0, False): 150, (0, True): 100, (4, False): 17}), "ARR: 150 plain + 100 FATE daily lines, 17 weekly elite")
byline = {(o, ln["sub"]): ln for o, ls in orders.items() for ln in ls}
ok(all((byline[(x["order"], x["sub"])]["type"] == 2) == (x["fateId"] != 0) for x in arr if x["orderType"] == 0), "daily: line type 2 <=> FATE mark")
ok(all(byline[(x["order"], x["sub"])]["type"] == 3 for x in arr if x["orderType"] == 4), "weekly: line type 3")
ok(sum(1 for x in arr if x["inSpawns"]) == 150 and all(x["inSpawns"] for x in arr if x["orderType"] == 0 and not x["fateId"]), "all 150 plain daily marks have an ambient spawn group")
ok(not any(x["inSpawns"] for x in arr if x["orderType"] == 4), "no weekly elite mark is in the spawn data")
# Board / officer / unlock from repo data (decoded scripts, quest data).
board = json.loads((ROOT / "data/story/scenes/custom/comdefmobhuntboard_00202.json").read_bytes())
ok(board["customTalkRow"] == 721098 and board["defines"]["ORDER_TYPE_DAILY_20"]["value"] == 0 and board["defines"]["ORDER_TYPE_WEEKLY_20"]["value"] == 4,
   "board script 721098: DAILY_20 = 0, WEEKLY_20 = 4")
ok({board["defines"][k]["value"] for k in ("TERRITORY_TYPE_S1T1", "TERRITORY_TYPE_F1T1", "TERRITORY_TYPE_W1T1")} == {128, 130, 132}, "ARR boards in 128/130/132")
menu = [s for s in board["scenes"][0]["steps"] if s.get("kind") == "menu" and s.get("texts")]
ok(any(s["texts"][1:3] == ["怪物通緝令（每日更新）", "危險標的怪物通緝令（每週更新）"] for s in menu), "ARR board menu: daily / weekly")
ok(set(table["boardScript"]["boardEObj"]) == {"128","130","132"}, "board territory ids")
ok([q["id"] for q in table["arrUnlockQuests"]] == [67099,67100,67101], "unlock quest ids")
for t, eobj in table["boardScript"]["boardEObj"].items():
    npcs = json.loads((ROOT / f"data/original-client/npcs/{t}.json").read_bytes())
    ok(any(e.get("eobjBaseId") == eobj and e.get("name") == "狩獵任務告示板" for e in npcs.get("eobjs", [])), f"board EObj {eobj} 狩獵任務告示板 in territory {t}")
    ok(any(x.get("enpcBaseId") == table["officer"]["enpc"][t] and x.get("name") == "狩獵任務負責人" for x in npcs["npcs"]), f"officer in territory {t}")
for q in table["arrUnlockQuests"]:
    d = json.loads((ROOT / f"data/story/quests/quests/{q['id']}.json").read_bytes())
    req = d["requirements"]
    ok(d["name"] == q["name"] and req["classJobLevel"] == 50 and req["grandCompanyRank"] == 9 and req["grandCompany"], f"{q['id']} needs Lv50 + GC rank 9")
    ok(any(u["instruction"] == "UNLOCK_IMAGE_MOBHUNT" for u in d["unlockParams"]), f"{q['id']} carries UNLOCK_IMAGE_MOBHUNT")
ok("怪物通緝令" in table["howToPage1711"] and "每週" in table["howToPage1711"], "HowToPage 1711 daily/weekly text")
# Inert: no main-tree file outside the lane's own files names the switch or the table (report-only after hooks are added).
refs = []
for base in ("src", "work/original-client-run"):
    for p in (ROOT / base).rglob("*"):
        if p.suffix in (".cs", ".py") and p.is_file() and "bin" not in p.parts and "obj" not in p.parts and p.name != "HuntBills.cs":
            try:
                txt = p.read_text("utf-8", errors="ignore")
            except OSError:
                continue
            if "OF_E27_HUNTS" in txt or "HuntBills" in txt or "e27-sys-hunts" in txt:
                refs.append(str(p.relative_to(ROOT)))
print("references outside the lane files (hooks):", refs or "none (inert)")
print(f"PASS {n} c5-sys-hunts data checks")
