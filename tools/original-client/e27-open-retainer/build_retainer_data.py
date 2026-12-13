#!/usr/bin/env python
"""E27 open-retainer: derive the retainer data files from local read-only sources.

DATA ONLY. Nothing here runs the game, a server or a listener, and nothing is wired into playable.json or the front.

Inputs (read-only, all already extracted; nothing is rescanned):
  data/story/quests/quests/<id>.json      quest sheet records (66968 / 66969 / 66970)
  data/story/scenes/<id>.json             decoded quest scripts (scene step kinds)
  data/story/scenes/custom/<label>.json   decoded CustomTalk scripts (CmnDefRetainerDesk_00009 / Bell_00544)
  data/original-client/npcs/<T>.json      placements of the desk / quest NPCs and the quest EObj
  <tables>/Item.json CustomTalk.json DefaultTalk.json RetainerTask*.json ...   TC sheets (default nj4h96/tables)

Usage (from the repo root; --out is a scratch or the target data folder):
  python -I -B -X utf8 tools/original-client/e27-open-retainer/build_retainer_data.py --out <dir> [--tables <dir>]
check_retainer_data.py calls build_all() and compares it with the committed files, so a data/sheet drift is caught.
Names are copied verbatim from the TC sheets / decoded text; no value is invented. Labels: MEASURED / INFERRED / OPEN.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_TABLES = Path(os.environ.get("E27_TABLES") or ROOT.parent / "nj4h96/tables")

QUESTS = (66968, 66969, 66970)
DESK_NPCS = (1003275, 1000233, 1001963)            # 利姆薩 / 格里達尼亞 / 烏爾達哈 (CustomTalk 720905 args NPC_OF_LIMSA / GRIDANIA / ULDAH)
ITEM_IDS = (7064, 21072, 8837, 8841, 9748, 9749, 17002, 25201, 32161, 33915, 41783)
SHEETS = ("RetainerTask", "RetainerTaskNormal", "RetainerTaskRandom", "RetainerTaskParameter", "RetainerTaskLvRange",
          "RetainerTaskParameterLvDiff", "RetainerFortuneRewardRange", "ItemRetainerLevelUp")
CUSTOM_ROWS = (720905, 720906, 720907)
CUSTOM_SCRIPTS = ("cmndefretainerdesk_00009", "cmndefretainerbell_00544")
SCHEMA = "e27-open-retainer/1"
STATUS = "DATA ONLY; nothing here was run in the client or the server"


def jload(path):
    with open(path, encoding="utf8") as f:
        return json.load(f)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def pos3(p):
    return [round(float(x), 4) for x in p]


def scene_kinds(scene_doc, wanted=None):
    out = {}
    for sc in scene_doc["scenes"]:
        if wanted is not None and sc["scene"] not in wanted:
            continue
        kinds = []
        for st in sc["steps"]:
            k = st["kind"]
            if not kinds or kinds[-1][0] != k:
                kinds.append([k, 1])
            else:
                kinds[-1][1] += 1
        out[str(sc["scene"])] = [f"{k}x{n}" if n > 1 else k for k, n in kinds]
    return out


def quest_record(root, qid):
    q = jload(os.path.join(root, "data/story/quests/quests/%d.json" % qid))
    sc = jload(os.path.join(root, "data/story/scenes/%d.json" % qid))
    req = q["requirements"]
    todos = q["objectives"]["todos"]
    ev_npc = next(a for a in q["scriptActors"] if a["name"] == "新人僱員")
    eobj_id = q["scriptEventObjects"][0]["id"]
    eobj_terr = ev_npc["placementCandidates"][0]["territoryId"]
    eobj = None
    for e in jload(os.path.join(root, "data/original-client/npcs/%d.json" % eobj_terr)).get("eobjs", []):
        if e.get("eobjBaseId") == eobj_id:
            eobj = {"eobjBaseId": eobj_id, "territory": eobj_terr, "instanceId": e["instanceId"], "layer": e["layer"], "position": pos3(e["position"]),
                    "nameInSheet": e.get("name")}
    params = {p["instruction"]: p["value"] for p in q["questParams"]}
    return {
        "questId": qid,
        "name": q["name"],
        "nativeId": q["nativeId"],
        "level": req["classJobLevel"],
        "classJobCategory": req["classJobCategory"]["name"],
        "journal": q["journal"]["category"],
        "previousQuests": req["previousQuests"],
        "questLock": req["questLock"],
        "acceptChecks": req["acceptChecks"],
        "issuer": {"enpcBaseId": q["issuer"]["id"], "name": q["issuer"]["name"], "territoryId": q["issuer"]["placement"]["territoryId"],
                   "levelRow": q["issuer"]["placement"]["levelId"], "position": pos3(q["issuer"]["placement"]["position"])},
        "target": {"enpcBaseId": q["target"]["id"], "name": q["target"]["name"], "title": q["target"].get("title"),
                   "territoryId": q["target"]["placement"]["territoryId"], "levelRow": q["target"]["placement"]["levelId"],
                   "position": pos3(q["target"]["placement"]["position"])},
        "eventNpc": {"enpcBaseId": ev_npc["id"], "name": ev_npc["name"], "territoryId": eobj_terr, "position": pos3(ev_npc["placementCandidates"][0]["position"]),
                     "levelRow": ev_npc["placementCandidates"][0]["levelId"], "spawnPolicy": "quest-gated (npcs/%d.json)" % eobj_terr},
        "eobj": eobj,
        "eventRange": {"instruction": "EVENTRANGE0", "levelRow": params["EVENTRANGE0"]},
        "enemies": [{"instruction": e["instruction"], "layoutInstanceId": e["layoutInstanceId"], "bnpcNameId": e["bnpcNameId"], "name": e["name"],
                     "bnpcBaseId": e["bnpcBaseId"], "territoryId": e["territory"], "position": pos3(e["position"]), "layer": e["layer"],
                     "basis": "BNpcName verbatim from the TC sheet; instance->name pairing is 'reference-derived (Sapphire spawn capture)' in data/story, not an in-client reading"}
                    for e in q["enemies"]],
        "todos": [{"index": t["index"], "qty": t["qty"], "text": t["text"], "levelRows": [lv["levelId"] for lv in t["levelDetails"]],
                   "area": [{"territoryId": lv["territoryId"], "position": pos3(lv["position"]), "radius": lv["radius"], "levelType": lv["levelType"]}
                            for lv in t["levelDetails"]]} for t in todos],
        "sequences": [s["seq"] for s in q["objectives"]["sequences"]],
        "rewards": {"gil": q["rewards"]["gil"], "expFactor": q["rewards"]["expFactor"], "items": q["rewards"]["items"],
                    "systemReward": q["rewards"]["systemReward"], "optionalItems": q["rewards"]["optionalItems"]},
        "unlock": {"instruction": "UNLOCK_RETAINER", "value": params["UNLOCK_RETAINER"], "label": "INFERRED",
                   "basis": "QuestParams instruction NAME is MEASURED (sheet); that value 179 is the ScreenImage id passed by ScreenImage(UNLOCK_RETAINER) in scene 10 is INFERRED from the script call; "
                            "what the client does to enable hiring is OPEN"},
        "journalText": [{"row": j["row"], "text": j["text"]} for j in q["text"]["journal"]],
        "sceneStepKinds": scene_kinds(sc, {0, 1, 2, 3, 4, 9, 10}),
        "sceneNotes": {
            "0": "SystemTalk x2 ('available in all three city-states', 'same reward from any city') then QuestOffer",
            "2": "ScenarioMessage 察覺到了敵人的氣息！ (condition: enemy-owner checks)",
            "3": "ScenarioMessage 打倒出現的敵人之後才能進行下一步動作。 while UI8AL < 2 else LogMessage EVENT_NOT_TALK",
            "4": "cutscene-style scene (Position/camera/Fade/Transparency), the rescue",
            "10": "QuestReward, QuestCompleted, ScreenImage(UNLOCK_RETAINER), SystemTalk x2"},
        "capabilitiesNeeded": ["event-npc", "event-enemies", "eobj-interact", "cutscene", "unlock-screen-image"],
        "sourceFiles": ["data/story/quests/quests/%d.json" % qid, "data/story/scenes/%d.json" % qid, "data/original-client/npcs/%d.json" % eobj_terr],
        "listed": False,
    }


def desk_records(root, tables):
    ct = {r[0]: r for r in jload(os.path.join(tables, "CustomTalk.json"))["rows"]}
    row = ct[720905]
    desk_text = {}
    for r in jload(os.path.join(tables, "DefaultTalk.json"))["rows"]:
        if r[0] in (589871, 589966, 589967):
            desk_text[str(r[0])] = [c for c in r if isinstance(c, str) and c not in ("0",)][:2]
    out = []
    for npc in DESK_NPCS:
        found = None
        import glob
        for f in sorted(glob.glob(os.path.join(root, "data/original-client/npcs/*.json"))):
            d = jload(f)
            stack = [d]
            while stack and not found:
                o = stack.pop()
                if isinstance(o, dict):
                    if o.get("enpcBaseId") == npc and o.get("title") == "僱員窗口":
                        found = (os.path.basename(f), o)
                    stack.extend(o.values())
                elif isinstance(o, list):
                    stack.extend(o)
            if found:
                break
        fn, o = found
        out.append({"enpcBaseId": npc, "name": o["name"], "title": o["title"], "territoryId": o["levelRow"]["territory"], "instanceId": o["instanceId"],
                    "position": pos3(o["position"]), "yaw": o["yaw"], "layer": o["layer"], "spawnPolicy": o["spawn"]["policy"],
                    "handlers": [{"kind": h["kind"], "handlerId": h["handlerId"], **({"label": h["label"]} if "label" in h else {}),
                                  **({"questId": h["questId"], "name": h["name"], "role": h["role"]} if h["kind"] == "Quest" else {})} for h in o["handlers"]],
                    "source": "data/original-client/npcs/" + fn})
    return {
        "customTalk": {
            "rows": {str(r): {"script": ct[r][3], "text65": ct[r][65]} for r in CUSTOM_ROWS},
            "deskArgs": {"deskNpcs(args 41-43)": [row[41], row[42], row[43]],
                         "note": "Args 41/42/43 are NPC_OF_LIMSA / NPC_OF_GRIDANIA / NPC_OF_ULDAH in the decoded script defines; the other args (Ishgard 1011198, 1018983, 1037056, 1048384) belong to later expansions"},
        },
        "defaultTalkRows": desk_text,
        "desks": out,
        "menuEntriesFromScript": "main menu = [create/hire, register-market-in-this-city (city specific), ...]; per-city register strings LIMSA/GRIDANIA/ULDAH; full list in data/story/scenes/custom/cmndefretainerdesk_00009.json scene 0",
    }


def item_records(tables):
    rows = {r[0]: r for r in jload(os.path.join(tables, "Item.json"))["rows"]}
    return [{"itemId": i, "name": rows[i][1], "description": rows[i][9], "icon": rows[i][11], "label": "MEASURED (Item.json row %d, columns 1/9/11)" % i} for i in ITEM_IDS]


def sheet_records(tables):
    out = {}
    for s in SHEETS:
        p = os.path.join(tables, s + ".json")
        d = jload(p)
        out[s] = {"rows": len(d["rows"]), "columnTypes": d["columnTypes"], "firstRows": d["rows"][:3], "sha256": sha(p),
                  "columnMeaning": "OPEN (the tables carry no column names; no Lumina schema is vendored here; do not read a column as a field name until a sheet-order source is found)"}
    return out


def script_calls(root):
    import re
    out = {}
    for name in CUSTOM_SCRIPTS:
        s = jload(os.path.join(root, "data/story/scenes/custom/%s.json" % name))
        meth, p0 = {}, {}
        for sc in s["scenes"]:
            for st in sc["steps"]:
                if st["kind"] in ("other", "spawn", "set", "yes_no", "menu", "log_message", "howto"):
                    k = "%s:%s" % (st["kind"], st.get("method"))
                    meth[k] = meth.get(k, 0) + 1
                for x in re.findall(r"p0:(\w+)\(", json.dumps(st, ensure_ascii=False)):
                    p0[x] = p0.get(x, 0) + 1
        for hn, h in s.get("hooks", {}).items():
            for st in h["steps"]:
                if st["kind"] in ("other", "spawn", "set", "yes_no", "menu", "log_message", "howto"):
                    k = "%s:%s" % (st["kind"], st.get("method"))
                    meth[k] = meth.get(k, 0) + 1
                for x in re.findall(r"p\d:(\w+)\(", json.dumps(st, ensure_ascii=False)):
                    p0[x] = p0.get(x, 0) + 1
        out[name] = {"scenes": [sc["scene"] for sc in s["scenes"]], "scriptCalls": dict(sorted(meth.items())), "playerStateQueries": dict(sorted(p0.items())),
                     "source": "data/story/scenes/custom/%s.json" % name}
    return out


# What a retainer feature needs from the server / front and what the repo has. Evidence given as file:line or sheet row.
GAPS = [
    ("quest-event-npc", "event-npc capability (spawn the rescued 新人僱員 1008951/1005413/1008799 in 152/138/145 while the step is active)", "MISSING",
     "ClientQuests.cs:140 FrontServedCapabilities has no 'event-npc' (docs/original-client-play.md:3576 names the capability, R10)"),
    ("quest-event-enemies", "kill 2 enemies per quest (飢餓禿鷲 2757 / 凶殘螳螂 2755 / 狂熱土狗 2756)", "TRIAL-ONLY",
     "QuestHost.cs:24-26 EventEnemiesEnabled needs the served capability; StationTrial.cs:29 OF_QUEST_EVENT_ENEMIES=1 enables it for a trial; never run live"),
    ("quest-eobj", "eobj-interact: search the EObj 2004103/2004104/2004105 inside EVENTRANGE0 (EVENT_ACTION_SEARCH 1)", "MISSING",
     "not in FrontServedCapabilities; wp-handover-eobj.md covers the packet side offline only"),
    ("quest-cutscene-scene4", "scene 4 camera/fade rescue scene", "PARTLY",
     "'cutscene' is a served capability but the camera ops of this scene are not audited"),
    ("quest-unlock-screen-image", "ScreenImage(UNLOCK_RETAINER) in scene 10 + the retainer unlock flag the client reads", "MISSING",
     "The unlock scene and the retainer flag have no verified client replay."),
    ("catalog-listing", "the three quests are not in playable.json / index-quests.json (521 rows) / definitions-e25d.json", "MISSING",
     "grep 66968 in those files = 0; register.json hands them to the integrator as data-ready (waits for front)"),
    ("desk-customtalk-720905", "CustomTalk 0xB0000|720905 (CmnDefRetainerDesk_00009): menu, hire / remove / market-register scenes", "MISSING",
     "CustomTalk 720905 and bell flows need verified retainer messages and menu results."),
    ("desk-engine-calls", "player-state queries and actions the desk script performs (GetAvailableRetainerSlots, GetRetainerEmployedCount, LoadRetainerCreation, "
     "MakeRetainer, SendRetainerCharaMake, CreateRetainer, SelectRetainer, RemoveRetainer, SetCurrentRetainerIndex, MarketRegister, LoadRetainerRemake, RemakeRetainer)", "MISSING",
     "retainer-script-calls.json lists the exact counts from the decoded scripts"),
    ("retainer-charamake", "hiring uses the lobby-style character maker for the retainer (script calls LoadRetainerCreation, SendRetainerCharaMake, PromptName)", "MISSING",
     "chara_lobby.py:35 / lobby_b.py:105 name action 6 RemakeRetainer only as a table entry; the in-game retainer maker packet is not in opcodes-tc-7.3.json (no entry named for it)"),
    ("retainer-state-store", "persistent retainer roster (name, race/appearance, personality, class/job, level, venture state, bag, gil, market)", "MISSING",
     "Offline Python rules have no persistent roster or host storage transaction."),
    ("lobby-retainer-list", "DistRetainerInfo 23 (sent all-zero) + UpdateRetainerSlots 16", "STUB",
     "lobby_b.py:188-189 sends 536 zero bytes; opcodes-tc-7.3.json:61/:64 name 16 and 23; enough for 0 retainers only"),
    ("zone-retainer-information", "RetainerInformation 693 (zone, verified opcode) and the retainer inventory packets (docs/original-client-inventory-packets.md:246 lists 0x170..0x194 as 'retainer, market, gearset, armoury and housing' code paths, not named)", "MISSING",
     "docs/original-client-features.md:233 plans 'RetainerInformation 693 empty'; opcodes-tc-7.3.json:4716 'verified' name only; payload layout OPEN"),
    ("bell-item-and-housing", "傳喚鈴 7064 bell (CmnDefRetainerBell_00544 is the bell script (placed-object nature INFERRED) with ~40 calls: OpenRetainerBag, RetainerTaskAccept, ...)", "MISSING",
     "bell needs an owned placeable (housing) or an ItemAction row; neither is served; the bell script is the retainer menu (sell, venture, class, level-up)"),
    ("ventures", "探索委託 (RetainerTask*, RetainerTaskRandom 30001..., 探險幣 21072 cost) with timers, results, rewards", "PARTLY",
     "e27_retainers_rules.py replays eligible ventures offline. Persistent roster, inventory settlement and client result packets remain OPEN."),
    ("market-board", "retainer sells on the market board (MarketRegister, OpenMarketFromRetainer)", "MISSING",
     "docs/original-client-features.md:147 'Retainers, market board: stub only'; docs/original-client-store.md covers the Gil/store adaptation only"),
]


def build_all(root, tables):
    quests = [quest_record(root, q) for q in QUESTS]
    docs = {
        "retainer-unlock-quests.json": {
            "schema": SCHEMA + "/quests", "status": STATUS, "installedBuild": "2026.11.05.0000.0000",
            "evidence": "MEASURED: local TC sheets via data/story (quest rows, text, QuestParams) and data/original-client/npcs (placements). INFERRED/OPEN labels are on the individual fields.",
            "openQuestions": [
                "The sheet says the three 僱員大探險 quests (Lv17, no previous quest, mutually exclusive via questLock) carry UNLOCK_RETAINER; docs/references/tw-7-3/FFXIV_TW_7_3_Reference.md:732 says 'after 拂曉血盟 66045'. Whether the hire menu is gated by these quests, by 66045 or by neither is OPEN (the desk script decode contains no quest check, scene 0 menu is unconditional).",
                "Quest.json PreviousQuest for the three rows is empty in our decode; an in-client acceptance check beyond Lv17 (e.g. main-scenario progress) is OPEN.",
                "Which city's quest a player gets is by city of the issuer (player picks any of the three; the other two lock). Starting-city lock behaviour is MEASURED from questLock only."],
            "quests": quests},
        "retainer-desks.json": {"schema": SCHEMA + "/desks", "status": STATUS, **desk_records(root, tables)},
        "retainer-items.json": {"schema": SCHEMA + "/items", "status": STATUS, "items": item_records(tables),
                                "note": "傳喚鈴 is the TC name of the bell item (no item is named 僱員鈴 in Item.json); the task's '僱員鈴' wording is not a sheet name."},
        "retainer-venture-sheets.json": {"schema": SCHEMA + "/venture-sheets", "status": STATUS, "source": "nj4h96/tables (read-only)", "sheets": sheet_records(tables)},
        "retainer-script-calls.json": {"schema": SCHEMA + "/script-calls", "status": STATUS, "scripts": script_calls(root)},
        "retainer-gaps.json": {"schema": SCHEMA + "/gaps", "status": STATUS,
                               "gaps": [{"id": g[0], "need": g[1], "state": g[2], "evidence": g[3]} for g in GAPS]},
    }
    docs["register.json"] = {
        "enabled": False, "register": [],
        "schema": SCHEMA + "/register", "status": STATUS + "; inert until the integrator merges it; default listed=false",
        "dataReady": [{"questId": q["questId"], "name": q["name"], "level": q["level"], "groups": ["open:retainer"], "waitsForFront": q["capabilitiesNeeded"],
                       "data": "data/original-client/e27-open-retainer/retainer-unlock-quests.json"} for q in quests],
        "desks": [{"enpcBaseId": d["enpcBaseId"], "territoryId": d["territoryId"], "customTalk": 720905, "state": "waits for CustomTalk flow (retainer-gaps.json desk-customtalk-720905)"}
                  for d in docs["retainer-desks.json"]["desks"]],
        "doNotList": "Do NOT add the three quests to playable.json: capabilities event-npc / eobj-interact / unlock-screen-image are not served (quest would stall)."}
    return docs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--tables", default=DEFAULT_TABLES)
    ap.add_argument("--root", default=ROOT)
    a = ap.parse_args()
    if Path(a.out).exists() and any(Path(a.out).iterdir()):
        raise SystemExit("use an empty scratch directory")
    docs = build_all(a.root, a.tables)
    os.makedirs(a.out, exist_ok=True)
    for name, doc in docs.items():
        with open(os.path.join(a.out, name), "w", encoding="utf8", newline="\n") as f:
            json.dump(doc, f, ensure_ascii=False, indent=1, sort_keys=False)
            f.write("\n")
        print("wrote", name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
