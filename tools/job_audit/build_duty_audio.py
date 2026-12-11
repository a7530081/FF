"""Resolve duty music from the installed TC tables and decode each unique SCD once."""
from pathlib import Path
import json
import subprocess

from build_dungeon_audio import fingerprint, ogg_metadata, read_sheet, source_field
from build_job_trials import PROJECT, TABLES, fields

WORK = PROJECT / "work"
SCHEMAS = WORK / "asset_formats/audio-schemas"
AUDIO = PROJECT / "state/conversion-cache/audio"
CACHE = AUDIO / "duties"
DOTNET = WORK / "engine_route/dotnet10/dotnet.exe"
BRIDGE = PROJECT / "tools/audio_bridge/bin/Release/net10.0/AudioBridge.dll"
SQPACK = TABLES.parents[2] / "game/sqpack"


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def main():
    territories = read_sheet(TABLES, "TerritoryType")
    conditions = read_sheet(TABLES, "ContentFinderCondition")
    instances = read_sheet(TABLES, "InstanceContent")
    music = read_sheet(TABLES, "BGM", SCHEMAS)
    situations = read_sheet(TABLES, "BGMSituation", SCHEMAS)
    quests = read_sheet(TABLES, "QuestBattle", row_ids={66, 75, 112})
    cues, routes, tracks = {}, {}, {}
    for location in ("areas", "totorak"):
        for item in read(AUDIO / location / "music-bindings.json")["cues"].values():
            if item.get("available"):
                tracks[item["nativePath"].lower()] = item

    def cue(track):
        if not track or music.rows[track]["File"].lower().endswith("bgm_null.scd"):
            return ""
        key = f"duty.bgm.{track}"
        if key in cues:
            return key
        native = music.rows[track]["File"]
        existing = tracks.get(native.lower())
        if existing:
            output = PROJECT / existing["output"]
            if not output.is_file() or fingerprint(output)["sha256"] != existing["sha256"]:
                raise ValueError("Cached audio source mismatch: " + native)
            item = {k: existing[k] for k in ("output", "sha256", "sourceSha256", "audio")}
        else:
            folder = CACHE / str(track)
            subprocess.run([DOTNET, BRIDGE, SQPACK, native, folder], check=True, stdout=subprocess.DEVNULL)
            source = read(folder / "audio-evidence.json")
            decoded = [o for o in source["outputs"] if o["status"] == "container-decoded"]
            if len(decoded) != 1 or source["nativePath"].lower() != native.lower():
                raise ValueError("Expected one decoded SCD stream: " + native)
            output = Path(decoded[0]["output"])
            if fingerprint(output)["sha256"] != decoded[0]["sha256"]:
                raise ValueError("Decoded hash mismatch: " + native)
            item = {"output": output.relative_to(PROJECT).as_posix(), "sha256": decoded[0]["sha256"],
                    "sourceSha256": source["sourceSha256"], "audio": ogg_metadata(output)}
        cues[key] = dict(item, bgmId=track, nativePath=native, available=True)
        return key

    def territory_route(tid):
        link = source_field(territories, tid, 19, 5)
        music_id = link["value"]
        if music_id in situations.rows:
            situation = situations.rows[music_id]
            return {"territoryId": tid, "musicField": link, "situation": situation,
                    "exploration": cue(situation["DaytimeID"]), "battle": cue(situation["BattleID"]), "victory": ""}
        return {"territoryId": tid, "musicField": link, "exploration": cue(music_id), "battle": cue(music_id), "victory": ""}

    def content(tid, cid, table_type, row_id):
        if [source_field(conditions, cid, col, typ)["value"] for col, typ in ((1,5),(2,3),(3,5))] != [tid, table_type, row_id]:
            raise ValueError(f"Wrong duty reference for territory {tid}, CFC {cid}")
        return {"contentFinderConditionId": cid, "contentType": table_type, "contentId": row_id}

    def instance(route, cid, iid):
        route.update(content(route["territoryId"], cid, 1, iid))
        opening = source_field(instances, iid, 4, 5)
        cleared = source_field(instances, iid, 5, 5)
        route.update(instanceBgm=opening, instanceWinBgm=cleared, victory=cue(cleared["value"]))
        if opening["value"]:
            route["battle"] = cue(opening["value"])

    story = read(PROJECT / "config/story/battles.json")["trials"]
    jobs = read(PROJECT / "evidence/jobs/promotion-trials.json")["trials"]
    for trial in story + jobs:
        tid = trial["territoryId"]
        route = territory_route(tid)
        routes[trial["routeId"]] = route
        route["questId"] = trial["questId"]
        if trial.get("instanceContentId"):
            instance(route, trial["contentFinderConditionId"], trial["instanceContentId"])
            route["scope"] = "InstanceContent duty BGM and explicit WinBGM. Later scripted music phases have no matched event in this adapted encounter."
        elif trial.get("sourceQuestBattleId"):
            qb = trial["sourceQuestBattleId"]
            matches = [cid for cid in conditions.rows if source_field(conditions, cid, 1, 5)["value"] == tid
                       and source_field(conditions, cid, 2, 3)["value"] == 5 and source_field(conditions, cid, 3, 5)["value"] == qb]
            if len(matches) != 1:
                raise ValueError(f"Expected one QuestBattle reference for {tid}")
            route.update(content(tid, matches[0], 5, qb))
            script = fields(quests, qb)
            for col in range(4,224):
                if script[col] == "LOC_BGM0":
                    route["scriptBgm"] = {"questBattleId": qb, "instruction": script[col], "value": script[col+220]}
                    route["battle"] = cue(script[col+220])
            route["scope"] = "QuestBattle territory score. No verified win jingle."
        else:
            route["scope"] = "Native open-field quest encounter uses this territory's BattleID. No verified quest-event replacement or win cue."

    quarry = territory_route(1038)
    instance(quarry, 3, 3)
    routes["windcut.quarry"] = quarry
    quarry["bossByStage"] = {"windcut.forecourt": {"enemyId": "quarry-forewatch", "cue": cue(37)},
                             "windcut.ridge": {"enemyId": "quarry-ridgeback", "cue": cue(38)}}
    stages = read(PROJECT / "config/dungeons/windcut-quarry.json")["stages"]
    for stage in stages:
        boss = quarry["bossByStage"][stage["id"]]
        if not any(e["id"] == boss["enemyId"] and e.get("isBoss") for e in stage["enemies"]):
            raise ValueError("Windcut boss and stage mismatch: " + stage["id"])
    quarry["scope"] = "Copperbell Mines exploration, ordinary battle and victory are TC table references. Original Copperbell mid/final boss music is adapted to Windcut's own two bosses."
    quarry["bossReferences"] = [
        "https://www.youtube.com/watch?v=nSSPqzuT_rI",
        "https://www.youtube.com/watch?v=r_CQmx5Qc5g",
        "https://raw.githubusercontent.com/ff-meli/OrchestrionPlugin/master/Data/xiv_bgm.csv"]
    result = {"cues":cues, "routes":routes}
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "music-bindings.json").write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", "utf-8")
    result["sourceTables"] = {s.name:s.sources for s in (territories, conditions, instances, music, situations, quests)}
    (PROJECT / "data/jobs/duty-audio-sources.json").write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", "utf-8")
    print(f"{len(routes)} routes, {len(cues)} decoded native tracks")


if __name__=="__main__":
    main()
