"""Equip two different native starter weapons on one Archer in a disposable local save."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import uuid

import check_field_play as field


def record_bow_sources():
    from prepare_mounts import SQPACK, Source
    cache=field.PROJECT/"state/conversion-cache/quest-gear"
    def read(path): return json.loads(path.read_text("utf-8-sig"))
    native=Source(SQPACK)
    lookups=[read(cache/"manifest.json")]+[read(cache/"races"/str(row)/"manifest.json") for row in range(1,32)]
    items={i["id"]:i for i in read(field.PROJECT/"data/jobs/quest-rewards.json")["nativeItems"]}
    sources={}
    for part in read(cache/"source-parts.json"):
        id=part["id"]
        if id not in ("item.1907","item.31424"): continue
        model=Path(part["model"])
        mesh=read(model)
        material_hashes={}
        for material in mesh["materials"]:
            texture=mesh["textures"][material["pbrMetallicRoughness"]["baseColorTexture"]["index"]]
            albedo=model.parent/mesh["images"][texture["source"]]["uri"]
            material_hashes[material["name"]]={"sourceSha256":hashlib.sha256(native.read(material["name"])).hexdigest(),
                "albedoSha256":hashlib.sha256(albedo.read_bytes()).hexdigest()}
        assert all(m[id]["attachment"]["bone"]=="n_buki_l" and m[id]["secondaryAttachment"]["bone"]=="j_buki_sebo_r" for m in lookups)
        sources[id]={"name":part["name"],"itemModelMain":items[id]["modelMain"],"itemModelSub":items[id]["modelSub"],
            "model":part["native"],"modelSha256":hashlib.sha256(native.read(part["native"])).hexdigest(),
            "quiverModel":part["quiver"]["native"],"quiverVariant":part["quiver"]["materialVariant"],
            "imcVariant":part["sourceImcVariant"],"materialVariant":part["materialVariant"],"sourceMaterials":material_hashes,
            "conditionedGeometry":read(model.parent/"weapon-visibility.json"),"arrowAttribute":part["arrow"]["attribute"],
            "preparedCharacterMenus":len(lookups)}
    result=field.PROJECT/"evidence/client/dungeon-bows/source.json"
    result.write_text(json.dumps(sources,indent=2,ensure_ascii=False),"utf-8")


def check_mana_spell(url, token, character):
    def command(kind, args):
        return field.req(url, "/api/command", {"requestId": uuid.uuid4().hex,
            "characterId": character, "kind": kind, "args": args}, token)
    def costs(state):
        actor = next(a for a in state["combat"]["actors"] if a["id"] == character)
        assert actor["jobWeaponReady"] is False
        return {k: actor[k] for k in ("mana", "cast", "nextCastAt", "abilityCooldowns", "skillRecasts")}

    ability = "cnj.stone"
    source = next(a for a in field.req(url, "/api/catalog", token=token)["abilities"] if a["id"] == ability)
    assert source["gameplay"]["manaCost"] > 0
    assert command("equip", {"slot": "weapon", "itemId": "item.1889"})["accepted"]
    assert command("field-enter", {"zoneId": 148})["accepted"]
    field_state = command("field-hunt", {"index": 0, "buildId": "cnj.foundation"})["state"]
    target = field_state["combat"]["enemies"][0]["id"]
    denied = command("ability", {"abilityId": ability, "targetId": target})
    before, after = costs(field_state), costs(denied["state"])
    assert not denied["accepted"] and denied["reason"] == "weapon-job-mismatch" and before == after
    return {"job": "CNJ", "action": ability, "sourceActionId": source["sourceActionIds"][0],
        "normalManaCost": source["gameplay"]["manaCost"], "reason": denied["reason"], "before": before, "after": after}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--server", type=Path)
    parser.add_argument("--dungeon-bows",action="store_true",help="Exercise equipment and collection appearances for the two original dungeon bows")
    args = parser.parse_args()
    if args.server:
        field.DLL = args.server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(prefix="weapon-hud-", dir=field.PROJECT/"state/test-work") as temp:
        with field.serve(url, temp):
            token = field.req(url, "/api/session", {})["token"]
            profile = field.req(url, "/api/characters", {"requestId": uuid.uuid4().hex,
                "name": "弓術見習生", "jobId": "ARC"}, token)
            character = profile["career"]["characterId"]
            mage = field.req(url, "/api/characters", {"requestId": uuid.uuid4().hex,
                "name": "幻術見習生", "jobId": "CNJ"}, token)["career"]["characterId"]
        # Grant ownership so the player can use the normal town gear UI to equip either weapon.
        # No equipment slots, jobs, active runs, skill state or rewards are preconfigured.
        save = Path(temp)/"careers.json"
        envelope = json.loads(save.read_text("utf-8-sig"))
        assert hashlib.sha256(envelope["payload"].encode()).hexdigest().upper() == envelope["sha256"]
        profiles = json.loads(envelope["payload"])
        profiles["careers"][character]["ownedEquipment"].append("starter.cnj.cane")
        profiles["careers"][mage]["ownedEquipment"].append("item.1889")
        if args.dungeon_bows:
            archer=profiles["careers"][character]
            archer["progress"]["ARC"]["level"]=24
            for key in ("ownedEquipment","wardrobe"):
                archer[key].extend(["item.1907","item.31424"])
        envelope["payload"] = json.dumps(profiles, ensure_ascii=False)
        envelope["sha256"] = hashlib.sha256(envelope["payload"].encode()).hexdigest().upper()
        save.write_text(json.dumps(envelope, ensure_ascii=False), "utf-8")
        setup = Path(temp)/"settings.json"
        setup.write_text(json.dumps({"url": url, "token": token, "character": character}), "utf-8")
        with field.serve(url, temp):
            mana_spell = None if args.dungeon_bows else check_mana_spell(url, token, mage)
            script = Path(__file__).with_name("check_dungeon_bows.gd") if args.dungeon_bows else Path(__file__).with_suffix(".gd")
            display = ["--position", "-1750,-920"] if args.render else ["--headless"]
            result = subprocess.run([field.ENGINE/"godot/Godot_v4.7.2-stable_win64_console.exe", *display,
                "--path", field.PROJECT/"src/Reimagined.Client", "--audio-driver", "Dummy",
                "--script", script, "--", setup], capture_output=True, timeout=290,
                env={**os.environ,"APPDATA": str(field.WORK/"client-user")}, creationflags=subprocess.CREATE_NO_WINDOW)
            output = (result.stdout+result.stderr).decode("utf-8", errors="replace")
            if result.returncode or "SCRIPT ERROR:" in output:
                raise RuntimeError(output[-3500:])
            if args.dungeon_bows:
                record_bow_sources()
                print(output.strip())
                return
            report = field.PROJECT/"evidence/client/weapon-requirement/check.json"
            evidence = json.loads(report.read_text("utf-8"))
            evidence["manaSpell"] = mana_spell
            report.write_text(json.dumps(evidence, indent=2, ensure_ascii=False), "utf-8")
            print(output.strip())


if __name__ == "__main__":
    main()
