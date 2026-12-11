"""Custom-talk scripts (game_script/custom/*.luab) -> data/story/scenes/custom/<label>.json (WP02 item 3).

Joins each script to its CustomTalk sheet row (label, 30 ScriptInstruction/ScriptArg defines) and to the ENpcs of
data/territories/npcs/<bg>.json whose links name that row. Territories w1t1 (130), w1t2 (131), w1f1 (140), w1f2 (141)
are the reachable set; every other script is exported too, flagged reachable=false.
"""
from __future__ import annotations
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_quest_scenes as B  # noqa: E402

PROJECT = B.PROJECT
OUT = PROJECT / "data/story/scenes/custom"
BGS = ["w1t1", "w1t2", "w1f1", "w1f2"]


def main():
    data = B.Data()
    OUT.mkdir(parents=True, exist_ok=True)
    ct = B.jload(B.PACK / "tables/CustomTalk.json")["rows"]
    rows = {}
    for r in ct:
        if r[3]:
            rows[r[3].lower()] = {"row": r[0], "label": r[3], "defs": [(a, b) for a, b in zip(r[4:34], r[34:64]) if a]}
    qname = {q["id"]: q["name"] for q in data.quest_by_native.values()}
    npcs = collections.defaultdict(list)
    for bg in BGS:
        n = B.jload(PROJECT / ("data/territories/npcs/%s.json" % bg))
        byrow = collections.defaultdict(list)
        for base, v in n["bases"].items():
            for l in v["links"]:
                if l["sheet"] == "CustomTalk":
                    byrow[l["row"]].append((base, v.get("name")))
        for m in n["npcs"]:
            for base, nm in byrow.get(0, []):
                pass
        # instance -> base
        inst = collections.defaultdict(list)
        for m in n["npcs"]:
            inst[str(m["baseId"])].append(m)
        for row, bases in byrow.items():
            for base, nm in bases:
                ms = inst.get(str(base), [])
                npcs[row].append({"territory": n["territoryId"], "bg": bg, "baseId": int(base), "name": nm, "instances": len(ms),
                                  "first": ms[0]["position"] if ms else None})
    corpus = data.corpus("game_script/custom/%")
    index = []
    stats = collections.Counter()
    for gp, raw in corpus:
        label = gp.split("/")[-1].replace(".luab", "")
        row = rows.get(label)
        defs = {a: b for a, b in row["defs"]} if row else None
        try:
            r = B.build_script(data, gp, raw, row["label"] if row else label, "custom", defines=defs)
        except Exception as e:  # noqa: BLE001
            stats["fail"] += 1
            index.append({"label": label, "error": repr(e)})
            continue
        reach = npcs.get(row["row"], []) if row else []
        dd = {}
        for a, b in (row["defs"] if row else []):
            e = {"value": b}
            if a.startswith("QUEST") and b in qname:
                e["quest"] = qname[b]
            if a.startswith(("ACTOR", "NPC", "ENPC")) and b in data.enpc:
                e["name"] = data.enpc[b]
            dd[a] = e
        doc = {"schemaVersion": 1, "label": row["label"] if row else label, "customTalkRow": row["row"] if row else None,
               "source": {"gamePath": gp, "raw": raw}, "reachable": bool(reach), "npcs": reach, "defines": dd,
               "scenes": r["scenes"], "hooks": r["hooks"], "helperFunctions": r["helperFunctions"],
               "decode": {"stats": r["stats"]}}
        (OUT / (label + ".json")).write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
        stats["scripts"] += 1
        stats["withRow"] += 1 if row else 0
        stats["reachable"] += 1 if reach else 0
        stats["reachableNpcs"] += len(reach)
        stats["textKeys"] += sum(1 for sc in r["scenes"] for st in sc["steps"] if st.get("textKey"))
        stats["textResolved"] += sum(1 for sc in r["scenes"] for st in sc["steps"] if st.get("text"))
        index.append({"label": label, "row": doc["customTalkRow"], "reachable": bool(reach), "npcs": len(reach),
                      "scenes": len(r["scenes"]), "hooks": sorted(r["hooks"])})
    (OUT / "index.json").write_text(json.dumps({"schemaVersion": 1, "stats": dict(stats), "scripts": index}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(json.dumps(dict(stats)))


if __name__ == "__main__":
    main()
