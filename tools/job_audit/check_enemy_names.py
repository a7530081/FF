"""Check playable enemy names against the installed TC BNpcName sheet, including spawned adds."""
import json
from pathlib import Path

from build_job_trials import PROJECT, TABLES
from local_excel import read_sheet


def read(path):
    return json.loads((PROJECT / path).read_text("utf-8"))


def creatures(node):
    if isinstance(node, list):
        for item in node:
            yield from creatures(item)
    elif isinstance(node, dict):
        for key, item in node.items():
            if key in {"enemies", "spawns", "spawnOnResolve"} and item:
                yield from (item if isinstance(item, list) else [item])
            yield from creatures(item)


def main():
    names = read_sheet(TABLES, "BNpcName", source_columns={0})
    bases = read_sheet(TABLES, "BNpcBase")
    models = read_sheet(TABLES, "ModelChara")
    bindings = read("tools/engine_route/evidence/enemies/enemy-bindings.json")
    scorpions = {row["bnpcNameId"]: row for row in bindings["bindings"]}
    checked = []
    issues = []

    def check(route, key, entry, label):
        row = entry.get("bnpcName")
        candidates = entry.get("bnpcNameCandidates", [])
        record = dict(route=route, id=key, bnpcName=row, display=label)
        if row is None and candidates:
            record["bnpcNameCandidates"] = candidates
            native_labels = [names.rows.get(candidate, {}).get("Column0") for candidate in candidates]
            if len(set(candidates)) < 2 or not label or any(text != label for text in native_labels):
                issues.append(dict(**record, expected=native_labels))
        else:
            native = names.rows.get(row, {}).get("Column0")
            if not native or native != label:
                issues.append(dict(**record, expected=native))
        if route.startswith("field-"):
            model_id = bases.rows.get(entry.get("bnpcBase"), {}).get("Column3")
            model = models.rows.get(model_id)
            if model is None:
                issues.append(dict(route=route, id=key, missingModelForBase=entry.get("bnpcBase")))
            else:
                monster = f"m{model['Column3']:04}"
                body = f"b{model['Column6']:04}"
                expected = {
                    "modelChara": model_id,
                    "nativeMaterialVariant": model["Column7"] or 1,
                    "nativeModelPath": f"chara/monster/{monster}/obj/body/{body}/model/{monster}{body}.mdl",
                }
                for field, value in expected.items():
                    if entry.get(field) != value:
                        issues.append(dict(route=route, id=key, field=field, expected=value))
        checked.append(record)

    paths = [
        *sorted((PROJECT / "config/dungeons").glob("*.json")),
        PROJECT / "config/travel/field-hunts.json",
        PROJECT / "config/job-trials.json",
        PROJECT / "config/story/battle-routes.json",
    ]
    for path in paths:
        data = read(path)
        for route in data if isinstance(data, list) else [data]:
            route_id = route["dungeon"]["id"]
            for enemy in creatures(route["stages"]):
                check(route_id, enemy["id"], enemy, enemy["name"])
                if route_id in {"windcut.quarry", "party.eight-drill"}:
                    source = scorpions.get(enemy.get("bnpcName"))
                    if source is None:
                        issues.append(dict(route=route_id, id=enemy["id"], missingQuarryBinding=True))
                        continue
                    for field, source_key in [("bnpcBase","bnpcBaseId"), ("nativeModelPath","nativePath"),
                                              ("nativeMaterialVariant","materialVariant")]:
                        if enemy[field] != source[source_key]:
                            issues.append(dict(route=route_id, id=enemy["id"], field=field, expected=source[source_key]))

    for zone in read("config/travel/fields.json"):
        check(zone["routeId"], "field preview", zone["model"], zone["species"])
        spots = list(zone["encounters"])
        if zone.get("practice"):
            spots.append(zone["practice"]["enemy"])
        for spot in spots:
            check(spot["routeId"], "field encounter preview", spot["model"], spot["name"])

    # Territory spawn tables (tools/territory/build_spawns.py). Monster-type models also get the field model check.
    skipped_unnamed = []
    for spawn_file in sorted((PROJECT / "state/conversion-cache/territories").glob("*/spawns/spawns.json")):
        table = read(spawn_file.relative_to(PROJECT))
        territory = table["territory"]["territoryType"]
        for group in table["groups"]:
            if group["category"] != "ambient" and not group["bnpcName"]["tcName"]:
                # FATE/quest placements whose BNpcName row (0, 1, 2908 ...) has no TC text. The field world spawns
                # ambient groups only (FieldWorld.cs), so no name is displayed; kept as reference data and listed in the report.
                skipped_unnamed.append(group["groupId"])
                continue
            identity = group["identitySource"]
            paths = identity.get("nativePaths") or {}
            entry = {"bnpcName": group["bnpcName"]["id"], "bnpcBase": group["bnpcBase"]["id"],
                     "modelChara": identity["modelChara"]["row"], "nativeMaterialVariant": paths.get("variant"),
                     "nativeModelPath": paths.get("mdl")}
            route = f"field-spawn.{territory}" if paths.get("type") == "monster" else f"territory-spawn.{territory}"
            check(route, group["groupId"], entry, group["bnpcName"]["tcName"])

    # Adapted quest battles (data/story/msq/quest-battle-adaptations.json, qb-adapt-v1): every placement's displayed name
    # against its carried BNpcName row (name status kept in the record), BNpcBase -> ModelChara against the Level identity,
    # and the party NPC against its candidate rows (all must read the displayed text).
    quest_battle_status = []
    adaptations = PROJECT / "data/story/msq/quest-battle-adaptations.json"
    if adaptations.exists():
        research = {b["questBattleId"]: b for b in read("data/story/msq/quest-battles.json")["battles"] if b.get("questBattleId")}
        for battle in read(adaptations.relative_to(PROJECT))["battles"]:
            route = f"quest-battle.{battle['questBattleId']}"
            for enemy in battle["enemies"]:
                check(route, enemy["param"], {"bnpcName": enemy["bNpcNameId"] or None}, enemy["displayName"])
                quest_battle_status.append(dict(route=route, id=enemy["param"], bnpcName=enemy["bNpcNameId"],
                                                display=enemy["displayName"], nameStatus=enemy["nameStatus"]))
                model_id = bases.rows.get(enemy["bNpcBaseId"], {}).get("Column3")
                if enemy["modelChara"] and model_id != enemy["modelChara"]:
                    issues.append(dict(route=route, id=enemy["param"], field="modelChara", expected=model_id))
            # Party NPCs: the old single `ally` (candidate rows from the research file) and the `allies` list of the generic battles
            # (own bNpcNameId, with candidate rows when the identity names a known NPC). Each displayed text must equal its row(s).
            listed = battle.get("allies") or ([battle["ally"]] if battle.get("ally") else [])
            for ally in listed:
                if ally.get("bNpcNameId"):
                    check(route, ally["param"], {"bnpcName": ally["bNpcNameId"]}, ally["displayName"])
                    for candidate in ally.get("bNpcNameCandidates") or []:
                        if names.rows.get(candidate, {}).get("Column0") != ally["displayName"]:
                            issues.append(dict(route=route, id=ally["param"], candidate=candidate, expected=ally["displayName"]))
                    quest_battle_status.append(dict(route=route, id=ally["param"], bnpcName=ally["bNpcNameId"], display=ally["displayName"],
                                                    nameStatus=ally.get("nameStatus", "presumed-candidates"), party=True))
                else:
                    found = next(a for a in research[battle["questBattleId"]]["allies"] if a["param"] == ally["param"])
                    check(route, ally["param"], {"bnpcName": None, "bnpcNameCandidates": [c["bNpcNameId"] for c in found["bNpcNameCandidates"]]},
                          ally["displayName"])

    # E28 build-2: the solo instanced quest battles (data/original-client/quest-battles/instance-bindings.json, OF_QUEST_BATTLE=instance):
    # every enemy the host spawns under its bound name (status bound, bindingLevel data = blk-qb-enemies, nameplate check OPEN) against
    # its BNpcName row; candidate rows (shown only under the test token names=candidate) against their candidate row.
    instance = PROJECT / "data/original-client/quest-battles/instance-bindings.json"
    if instance.exists():
        for battle in read(instance.relative_to(PROJECT))["battles"]:
            route = f"quest-battle-instance.{battle['questBattleId']}"
            for enemy in battle["enemies"]:
                if enemy.get("status") == "bound":
                    check(route, enemy["param"], {"bnpcName": enemy["bnpcNameId"]}, enemy.get("name"))
                elif enemy.get("candidate"):
                    check(route, enemy["param"], {"bnpcName": enemy["candidate"]["bnpcNameId"]}, enemy["candidate"].get("name"))
                quest_battle_status.append(dict(route=route, id=enemy["param"], bnpcName=enemy.get("bnpcNameId"), display=enemy.get("name"),
                                                nameStatus=enemy.get("status") + ("/" + enemy["bindingLevel"] if enemy.get("bindingLevel") else "")))

    report = dict(
        passed=not issues, questBattleNameStatus=quest_battle_status, nativeSheet="BNpcName", sources=names.sources,
        fieldModelSources=bases.sources + models.sources,
        routeCount=len({item["route"] for item in checked}),
        checkedCount=len(checked), distinctNameRows=len({item["bnpcName"] for item in checked} - {None}),
        nonAmbientUnnamedGroupsNotSpawned=skipped_unnamed,
        unresolvedExactRows=[item for item in checked if "bnpcNameCandidates" in item],
        checks=checked, issues=issues,
    )
    output = PROJECT / "evidence/enemies/tc-display-names.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print(f"{len(checked)} names checked. {len(issues)} issues.")
    for issue in issues:
        print(issue)
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
