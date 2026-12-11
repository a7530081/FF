"""Opening and character-creation flow as data (WP20 input) -> data/story/opening/<city>.json.

Sources (read-only): Opening, OpeningSystemDefine, CharaMakeType, CharaMakeClassEquip, Level, Cutscene, ENpcResident, Item,
ClassJob, Race, Tribe sheets under D:/Download/nj4h96/tables; the decoded opening scripts
data/story/scenes/system/opening_*.json; the quest facts in data/story/msq/quests; the index for CUTB files.
"""
from __future__ import annotations
import json, re, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_quest_scenes as B  # noqa: E402

P = B.PROJECT
T = B.PACK / "tables"
OUT = P / "data/story/opening"
CITY = {"OpeningUldah": ("uldah", "openinguldah"), "OpeningGridania": ("gridania", "openinggridania"),
        "OpeningLimsaLominsa": ("limsa", "openinglimsalominsa")}


def rows(name):
    return B.jload(T / (name + ".json"))["rows"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    level = {r[0]: r for r in rows("Level")}
    cut = {r[0]: r[1] for r in rows("Cutscene")}
    enpc = {r[0]: r[1] for r in rows("ENpcResident") if r[1]}
    item = {r[0]: r[1] for r in rows("Item")}
    cj = {r[0]: (r[1], r[2]) for r in rows("ClassJob")}
    race = {r[0]: r[1] for r in rows("Race")}
    tribe = {r[0]: r[1] for r in rows("Tribe")}
    db = sqlite3.connect("file:%s?mode=ro" % (B.PACK / "index/assets.sqlite").as_posix(), uri=True)
    sysdef = [(r[1], r[2]) for r in rows("OpeningSystemDefine") if r[1]] + [(rows("OpeningSystemDefine")[0][1] or "HOWTO_MOVE_AND_CAMERA", 1)]
    opening = {}
    for r in rows("Opening"):
        if r[1]:
            names = [x for x in r[3:43] if x]
            vals = r[43:83]
            opening[r[1]] = {"id": r[0], "firstQuest": r[2], "defs": dict(zip(names, vals[:len(names)]))}
    charamake = [{"row": r[0], "race": race.get(r[1]), "tribe": tribe.get(r[2]), "raceId": r[1], "tribeId": r[2],
                  "gender": "male" if r[3] == 0 else "female"} for r in rows("CharaMakeType")]
    classes = [{"classJobId": r[8], "name": cj.get(r[8], ("?",))[0], "abbr": cj.get(r[8], ("", "?"))[1], "equipRow": r[0],
                "rawColumns": r[1:8]} for r in rows("CharaMakeClassEquip")]
    chain = B.jload(P / "data/story/msq/chain.json")
    qs = {}
    def quest(i):
        if i not in qs:
            qs[i] = B.jload(P / ("data/story/msq/quests/%d.json" % i))
        return qs[i]

    def lv(i):
        r = level.get(i)
        if not r:
            return {"levelId": i, "resolved": False}
        d = {"levelId": i, "territory": r[10], "position": [round(r[1], 3), round(r[2], 3), round(r[3], 3)], "radius": round(r[5], 2), "levelType": r[6], "object": r[7]}
        if r[7] in enpc:
            d["npc"] = enpc[r[7]]
        return d

    def resolve(name, v):
        if name.startswith(("ERANGE_", "POS_", "ENPC_")):
            return lv(v)
        if name.startswith(("NCUT_",)):
            path = cut.get(v)
            g = ("cut/" + path + ".cutb") if path else None
            row = db.execute("select raw from assets where kind='cutb' and game_path=?", (g,)).fetchone() if g else None
            size = (B.PACK / row[0]).stat().st_size if row else None
            return {"cutsceneId": v, "path": path, "cutb": g if row else None, "bytes": size}
        return {"value": v}

    for label, (city, scr) in CITY.items():
        op = opening[label]
        script = B.jload(P / ("data/story/scenes/system/opening_%s.json" % scr))
        defs = {n: resolve(n, v) for n, v in op["defs"].items()}
        fq = quest(op["firstQuest"])
        offer = defs.get("ENPC_QUEST_OFFER", {})
        second = []
        for g, members in chain["alternativeGroups"].items():
            if g.startswith("20:" + city):
                for m in members:
                    q = quest(m)
                    v = q["requirements"]["startClassVariant"]
                    second.append({"questId": m, "name": q["name"], "classJobId": v["classJobId"], "class": v["name"]})
        # scenes reduced to what matters
        scenes = {}
        for sc in script["scenes"]:
            red = []
            for st in sc["steps"]:
                if st["kind"] in ("return",):
                    continue
                e = {"kind": st["kind"], "method": st["method"]}
                if st.get("args"):
                    e["args"] = st["args"]
                if st.get("textKey"):
                    e["textKey"], e["text"] = st["textKey"], st.get("text")
                if st.get("condition"):
                    e["condition"] = st["condition"]
                red.append(e)
            scenes[sc["handler"]] = red
        hooks = {k: [{"kind": s["kind"], "method": s["method"], "args": s.get("args"), "condition": s.get("condition")} for s in v["steps"] if s["kind"] != "return" or s.get("args")]
                 for k, v in script["hooks"].items()}
        ncuts = [(n, d) for n, d in defs.items() if n.startswith("NCUT_")]
        doc = {
            "schemaVersion": 1, "city": city, "openingRow": op["id"], "openingLabel": label,
            "source": {"sheets": ["Opening", "OpeningSystemDefine", "Level", "Cutscene", "CharaMakeType", "CharaMakeClassEquip"],
                       "script": "game_script/opening/%s.luab" % scr, "decoded": "data/story/scenes/system/opening_%s.json" % scr},
            "firstQuest": {"questId": op["firstQuest"], "name": fq["name"], "native": fq["nativeId"], "offeredBy": offer.get("npc"),
                           "offerLevel": offer, "territory": [t["id"] for t in fq["territories"]][:1],
                           "territoryName": [t["name"] for t in fq["territories"]][:1], "scenesFile": "data/story/scenes/%d.json" % op["firstQuest"]},
            "secondQuestByStartingClass": sorted(second, key=lambda x: x["classJobId"]),
            "defines": defs,
            "openingScenes": scenes, "openingHooks": hooks,
            "flow": [
                {"n": 1, "step": "character creation", "data": "CharaMakeType 32 identities (race x tribe x gender), CharaMakeClassEquip 8 starting classes",
                 "startingClassesForThisCity": [c for c in classes if c["classJobId"] in {s["classJobId"] for s in second}],
                 "basis": "classes grouped by the start-class variants of the second main quest (Quest.ClassJobUnlock)"},
                {"n": 2, "step": "first login: enter the opening territory", "territory": offer.get("territory"),
                 "scriptEntry": "OnScene00000 via onLogin (called by the server when the character has no progress)", "basis": "script; the server call and the spawn point are not in the data"},
                {"n": 3, "step": "opening cutscenes", "cutscenes": [{"define": n, **d} for n, d in ncuts],
                 "condition": "OnScene00000 chooses NCUT_LIGHT_* variants when the character IsWarriorOfLight (reroll), otherwise NCUT_<city>_1..3",
                 "fadeAndMusic": "BGM none, fade out, cutscenes (skip disabled), fade in, zone BGM %s, skip re-enabled" % ("%s" % [d for n, d in defs.items() if n.startswith("BGM_MUSIC_ZONE")])},
                {"n": 4, "step": "tutorial prompt and control hand-over", "scene": "OnScene00001",
                 "detail": "system text, control-mode choice (two answers), how-to movement and camera (HOWTO_MOVE_AND_CAMERA); after the last system line the player controls the character"},
                {"n": 5, "step": "closed ranges before the first quest is accepted", "ranges": {n: d for n, d in defs.items() if n.startswith("ERANGE_")},
                 "detail": "onLogin enables the outside ranges while sequence <= 1; entering an ALWAYS_CLOSED range runs OnScene00010 (NPC line, walk back to POS_ALWAYS_CLOSED_RETURN_n); entering a SEQ_1_CLOSED range runs OnScene00020 (quest NPC calls out and the character is moved to POS_SEQ_1_CLOSED_RETURN_n); onQuestAccepted disables the SEQ_1 ranges"},
                {"n": 6, "step": "how-to ranges", "detail": "OnPreWithinRange: ERANGE_HOWTO_ANN_AND_QUEST -> how-to announce-and-quest, ERANGE_HOWTO_QUEST_REWARD -> how-to quest reward (each once, IsHowTo)"},
                {"n": 7, "step": "first quest", "quest": op["firstQuest"], "name": fq["name"], "offeredBy": offer.get("npc"),
                 "detail": "all starting classes receive the same first quest; the class-specific second quests are listed in secondQuestByStartingClass"},
            ],
            "scriptDriven": ["opening cutscene order and the reroll variant", "tutorial text and control-mode prompt", "closed-range behaviour and return positions", "how-to triggers", "first-quest offer NPC and range ids"],
            "unknown": ["spawn position and camera at first login", "which server event calls onLogin/OnScene00001 and the sequence value passed", "cutscene content (CUTB not parsed)", "initial equipment mapping of CharaMakeClassEquip raw columns", "the player-facing control-mode choice result"],
        }
        (OUT / (city + ".json")).write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf8")
        print(city, offer.get("territory"), [(n, d.get("path"), d.get("bytes")) for n, d in ncuts])
    sysd = {"sysdef": [(n, v, item.get(v) if n.startswith("ITEM_") else None) for n, v in sysdef], "charaMakeType": charamake, "classes": classes}
    (OUT / "character-creation.json").write_text(json.dumps(sysd, ensure_ascii=False, indent=1), encoding="utf8")


if __name__ == "__main__":
    main()
