"""CUTB survey (WP02 round 2, item 5): no parser, header directory + string scan only.

Reads (read-only): data/story/msq/chain.json (route order), data/story/scenes/<questId>.json (PlayCutScene calls),
the Quest text sheets, the asset index + raw CUTB files. Writes evidence/story/cutb-survey.json.
"""
from __future__ import annotations
import json, re, sqlite3, struct, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_quest_scenes as B  # noqa: E402

P = B.PROJECT
STR = re.compile(rb"[\x20-\x7e]{4,}")
KEY = re.compile(r"TEXT_[A-Z0-9_]+")
JOURNAL = re.compile(r"_(SEQ|TODO|TALK_SCENE\d+)(_|$)")


CUT = {r[0]: r[1] for r in B.jload(B.PACK / "tables/Cutscene.json")["rows"]}


def walk(o, out):
    if isinstance(o, dict):
        if o.get("method") == "PlayCutScene":
            out.append(o)
        for v in o.values():
            walk(v, out)
    elif isinstance(o, list):
        for v in o:
            walk(v, out)


def cutscenes_of(qid, defs_out):
    d = B.jload(P / ("data/story/scenes/%d.json" % qid))
    calls = []
    walk(d["scenes"], calls)
    res = []
    for c in calls:
        a = (c.get("args") or [None])[0]
        v = d["defines"].get(a.get("define"), {}) if isinstance(a, dict) else {}
        if "cutscene" in v:
            res.append((a["define"], v["value"], v["cutscene"]))
        elif "value" in v and v["value"] in CUT:
            res.append((a["define"], v["value"], CUT[v["value"]]))
        else:
            res.append((json.dumps(a), None, None))
    return d, res


def sheet_keys(native):
    num = int(native.split("_")[-1])
    f = B.PACK / "tables/quest" / ("%03d" % (num // 100)) / (native + ".json")
    if not f.exists():
        return {}
    return {r[1]: r[2] for r in B.jload(f)["rows"] if len(r) > 2 and r[1]}


def scan(b):
    ents = []
    off = 12
    while b[off:off + 2] == b"CT":
        t, h, o, s = struct.unpack("<4sIII", b[off:off + 16])
        ents.append((t.decode(), o, s))
        off += 16
    cats = collections.Counter()
    keys, snd, quests, cams, anims, level = [], [], [], set(), set(), []
    for m in STR.finditer(b):
        s = m.group().decode()
        if s.startswith("TEXT_"):
            keys.append(s)
        elif s.endswith(".scd"):
            snd.append(s)
        elif re.fullmatch(r"quest/\d+/\w+", s):
            quests.append(s)
        elif s.startswith("Camera"):
            cams.add(s)
        elif re.fullmatch(r"c[bf][a-z]{2}_\w+", s):
            anims.add(s)
        elif "/level/" in s and not s.startswith("bg/"):
            level.append(s)
        elif "/" in s and s.split("/")[0] in ("bg", "bgcommon", "chara", "vfx", "cut", "event", "sound"):
            cats[s.split("/")[0] + "/*." + s.rsplit(".", 1)[-1] if "." in s else s.split("/")[0]] += 1
    tm = collections.Counter(m.group().decode() for m in re.finditer(rb"TM(?:LB|DH|AL|AC|TR|FC)\b", b))
    return {"sections": dict(collections.Counter(e[0] for e in ents)), "keys": keys, "sound": snd, "questRef": quests,
            "cameras": sorted(cams), "animTags": sorted(anims), "level": level,
            "assetStrings": dict(cats.most_common(12)), "timelineTags": dict(tm)}


def main():
    chain = B.jload(P / "data/story/msq/chain.json")
    route = chain["routes"]["uldah"][:60]
    db = sqlite3.connect("file:%s?mode=ro" % (B.PACK / "index/assets.sqlite").as_posix(), uri=True)
    cache = {}

    def cutb(path):
        if path not in cache:
            row = db.execute("select raw from assets where kind='cutb' and game_path=?", ("cut/" + path + ".cutb",)).fetchone()
            cache[path] = scan((B.PACK / row[0]).read_bytes()) | {"bytes": (B.PACK / row[0]).stat().st_size, "raw": row[0]} if row else None
        return cache[path]

    per_quest, totals = [], collections.Counter()
    for qid in route:
        d, cs = cutscenes_of(qid, None)
        sk = sheet_keys(d["nativeId"])
        script_keys = set(KEY.findall(json.dumps(d["scenes"]) + json.dumps(d["hooks"])))
        unref = {k for k in sk if k.startswith("TEXT_") and k not in script_keys and not JOURNAL.search(k)}
        entry = {"questId": qid, "name": d["name"], "nativeId": d["nativeId"], "cutscenes": [], "sheetTextKeys": sum(1 for k in sk if k.startswith("TEXT_")), "unreferencedByScript": len(unref)}
        found = set()
        for define, cid, path in cs:
            info = cutb(path) if cid is not None else None
            if not info:
                entry["cutscenes"].append({"define": define, "path": path, "cutb": None})
                totals["cutscenes_without_file"] += 1
                continue
            ks = set(info["keys"])
            found |= ks
            entry["cutscenes"].append({"define": define, "cutsceneId": cid, "path": path, "bytes": info["bytes"], "sections": info["sections"],
                                       "textKeys": len(ks), "textKeysInSheet": len(ks & set(sk)), "unreferencedKeysFound": len(ks & unref),
                                       "sound": info["sound"], "questRef": info["questRef"], "cameras": len(info["cameras"]),
                                       "animTags": len(info["animTags"]), "timelineTags": info["timelineTags"], "level": info["level"][:1],
                                       "assetStrings": info["assetStrings"]})
        entry["unreferencedFoundInCutb"] = len(unref & found)
        entry["cutbKeysNotInSheet"] = len(found - set(sk))
        per_quest.append(entry)
        totals["unref"] += len(unref)
        totals["unref_found"] += len(unref & found)
        totals["cutb_keys_not_in_sheet"] += len(found - set(sk))
    allc = {c["path"]: c for e in per_quest for c in e["cutscenes"] if c.get("cutb", 1) is not None and "bytes" in c}
    sizes = sorted(c["bytes"] for c in allc.values())
    summary = {"quests": len(route), "questsWithCutscene": sum(1 for e in per_quest if e["cutscenes"]),
               "playCutSceneCalls": sum(len(e["cutscenes"]) for e in per_quest), "distinctCutb": len(allc),
               "bytesTotal": sum(sizes), "bytesMin": sizes[0], "bytesMedian": sizes[len(sizes) // 2], "bytesMax": sizes[-1],
               "withSound": sum(1 for c in allc.values() if c["sound"]), "withTextKeys": sum(1 for c in allc.values() if c["textKeys"]),
               "textKeysTotal": sum(c["textKeys"] for c in allc.values()),
               "sheetRowsUnreferencedByScripts": totals["unref"], "ofThoseFoundInCutbOfSameQuest": totals["unref_found"],
               "cutbKeysNotInQuestSheet": totals["cutb_keys_not_in_sheet"], "cutscenesWithoutFile": totals["cutscenes_without_file"],
               "sectionKinds": dict(collections.Counter(k for c in allc.values() for k in c["sections"])),
               "timelineTagKinds": dict(collections.Counter(k for c in allc.values() for k in c["timelineTags"]))}
    out = {"schemaVersion": 1, "note": "String scan only; no CUTB parser. Keys are matched as ASCII 'TEXT_*' strings. 'Unreferenced by script' = sheet row key starting TEXT_ that does not occur in the decoded scenes/hooks of the quest.", "route": "uldah first 60 of chain.json routes.uldah", "summary": summary, "quests": per_quest}
    (P / "evidence/story/cutb-survey.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
