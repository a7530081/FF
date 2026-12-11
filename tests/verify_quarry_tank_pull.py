"""Play both Windcut rooms over HTTP and measure the tank and the fissure adds."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import socket
import tempfile
import time

from verify_polyglot_http import Character, edit_fixture, host
from verify_tank_pull_field import choose, position


CONFIG = host.PROJECT / "config/dungeons/windcut-quarry.json"
WEST, EAST = ("quarry-shardling-west", "quarry-shardling-east")
BOSS = "quarry-ridgeback"
ORIGINAL_SHA = "2ef79429ae93846b76d79e5a2fd7811207d449f029f1f5d35d5dadd7830e881b"
ORIGINAL_CONTENT = "446b0a9d94902813a47f8c032a119490a80ed6b380a0cb42182d18eccf119316"
ORIGINAL_WITHOUT_ENEMY_LABELS = "79b02269860385041ac7a130007cdd176dfe1c9346619d314544cd162349b0a3"


def config_evidence():
    raw = CONFIG.read_bytes()
    config = json.loads(raw)
    baseline = copy.deepcopy(config)
    spawns = baseline["stages"][1]["enemies"][0]["phases"][0]["spawns"]
    assert {enemy["id"] for enemy in spawns} == {WEST, EAST}
    for enemy in spawns:
        assert (enemy.pop("pursuitSpeed"), enemy.pop("meleeReach")) == (1.55, 1.15)
    # Display names and their governing TC rows were corrected after the original two runs.
    # Keep mechanics comparable without pinning the old translated labels.
    for enemy in [e for stage in baseline["stages"] for e in stage["enemies"]] + spawns:
        for field in ("name","bnpcName","bnpcBase"): enemy.pop(field,None)
    canonical = json.dumps(baseline, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    assert hashlib.sha256(canonical.encode()).hexdigest() == ORIGINAL_WITHOUT_ENEMY_LABELS
    return config, dict(previousFileSha256=ORIGINAL_SHA, fileSha256=hashlib.sha256(raw).hexdigest(),
        previousCanonicalSha256=ORIGINAL_CONTENT, withoutEnemyLabelsSha256=ORIGINAL_WITHOUT_ENEMY_LABELS,
        pursuitSpeed=1.55, meleeReach=1.15)


def prepare_party(player):
    state = player.command("field-horde-teleport", buildId="thm.foundation")
    until = time.monotonic() + 155
    while state["character"]["run"]["phase"] == "active" and time.monotonic() < until:
        choose(player, state)
        time.sleep(.18)
        state = player.state()
    assert state["character"]["run"]["phase"] == "completed"
    assert player.command("settle")["lastSettlement"]["cleared"]


def set_levels(store):
    for career in store["careers"].values():
        career["progress"][career["selectedJobId"]]["level"] = 10


def fight(player, config, targeting):
    state = player.command("enter", routeId="windcut.quarry", buildId="thm.foundation")
    members = state["members"]
    tank = next(m["actorId"] for m in members if m["isAi"] and m["jobId"] == "MRD")
    healer = next(m["actorId"] for m in members if m["isAi"] and m["jobId"] == "CNJ")
    assert any(m["actorId"] == player.id and not m["isAi"] and m["jobId"] == "THM" for m in members)
    assert "mrd.overpower" in next(a for a in state["combat"]["actors"] if a["id"] == tank)["abilities"]
    rooms, frames, events = [], [], {}
    fixed = {e["id"]: position(e) for stage in config["stages"] for e in stage["enemies"]}
    seen_fixed = set()
    until = time.monotonic() + 190
    while time.monotonic() < until:
        combat = state["combat"]
        room = combat["encounterId"]
        if room not in rooms:
            rooms.append(room)
            print(room, flush=True)
            if room == "windcut.ridge" and targeting == "boss-focus":
                player.command("target", targetId=BOSS)
        enemies = {e["id"]: e for e in combat["enemies"]}
        for key in fixed.keys() & enemies.keys():
            assert position(enemies[key]) == fixed[key], (key, position(enemies[key]), fixed[key])
            seen_fixed.add(key)
        for e in combat["events"]:
            if e["kind"] in ("encounter-started", "enemy-defeated", "enemy-spawned", "enemy-phase") or (
                    e["actorId"] == BOSS and e["kind"] in ("enemy-telegraph", "enemy-attack-resolved")) or (
                    e["actorId"] == tank and (e["kind"].startswith("tank-pull-") or
                    e["kind"] == "damage" and e["sourceActionId"] == 41)):
                events[e["sequence"]] = {k: e[k] for k in ("tick", "kind", "actorId", "targetId", "abilityId",
                    "instanceId", "amount", "sourceActionId", "origin", "targetPosition")}
        if WEST in enemies and EAST in enemies:
            actors = {a["id"]: a for a in combat["actors"]}
            frames.append(dict(tick=combat["tick"], tank=position(actors[tank]), healer=position(actors[healer]),
                tankHp=actors[tank]["health"], healerHp=actors[healer]["health"], bossHp=enemies[BOSS]["health"],
                adds={key: dict(at=position(enemies[key]), hp=enemies[key]["health"],
                    target=enemies[key]["enmityTargetId"], tankEnmity=(enemies[key].get("enmityByActor") or {}).get(tank,0))
                    for key in (WEST, EAST)}))
        run = state["character"]["run"]
        if run["phase"] != "active":
            break
        choose(player, state)
        time.sleep(.065)
        state = player.state()
    assert run["phase"] == "completed" and seen_fixed == fixed.keys() and len(rooms) == 2
    bosses = sorted(run["defeatedBosses"])
    assert bosses == sorted(config["dungeon"]["requiredBossIds"])
    receipt = player.command("settle")["lastSettlement"]
    assert receipt["cleared"] and receipt["dungeonId"] == "windcut.quarry" and receipt["runId"] == run["id"]
    assert receipt["careerExperienceAwarded"] >= config["dungeon"]["clearCareerExperience"]
    return measure(tank, members, rooms, fixed, bosses, frames, list(events.values()), receipt, config)


def measure(tank, members, rooms, fixed, bosses, frames, events, receipt, config):
    spawns = config["stages"][1]["enemies"][0]["phases"][0]["spawns"]
    origins = {e["id"]: position(e) for e in spawns}
    live = [s for s in frames if all(row["hp"] > 0 for row in s["adds"].values())]
    assert live, "No live fissure pair sampled"
    separation = lambda s: math.dist(s["adds"][WEST]["at"], s["adds"][EAST]["at"])
    held = [s for s in live if all(e["target"] == tank and e["tankEnmity"] > 0 for e in s["adds"].values())]
    multi = {}
    for event in events:
        if event["kind"] == "damage" and event["sourceActionId"] == 41:
            multi.setdefault(event["instanceId"], []).append(event)
    area = [es for es in multi.values() if {WEST,EAST} <= {e["targetId"] for e in es}]
    casts = sorted({e["abilityId"] for e in events if e["actorId"] == BOSS and e["kind"] == "enemy-attack-resolved"})
    travel = {key: round(max(math.dist(f["adds"][key]["at"], origins[key]) for f in frames),3) for key in origins}
    closest = min(live,key=separation)
    result = dict(members=[{k:m[k] for k in ("actorId","jobId","isAi")} for m in members],
        rooms=rooms, fixedEnemyPositions=fixed, defeatedBosses=bosses, bossResolvedAbilities=casts,
        addsOrigin=origins, maxDisplacement=travel, initialSeparation=round(math.dist(origins[WEST],origins[EAST]),3),
        closestLiveSeparation=round(separation(closest),3), closest=closest,
        bothHeldWhileAlive=held[0] if held else None, overpowerOnBoth=area,
        tankPullEvents=[e for e in events if e["kind"].startswith("tank-pull-")],
        defeats=[e for e in events if e["kind"]=="enemy-defeated"], settlement=receipt,
        samples=[s for i,s in enumerate(live) if i%4==0], bossAbilities=[e for e in events if e["actorId"]==BOSS])
    result["doubleCapture"] = bool(held and area)
    pulls = result["tankPullEvents"]
    result["tankMovedToPickup"] = any(
        start["kind"] == "tank-pull-started" and end["kind"] == "tank-pull-stopped"
        and end["targetId"] == start["targetId"] and end["tick"] > start["tick"]
        and math.dist([start["origin"][axis] for axis in ("x","z")],
                      [end["origin"][axis] for axis in ("x","z")]) > .2
        for start in pulls for end in pulls)
    result["passed"] = bool(min(travel.values()) > .1 and separation(closest) < 5
        and "quarry-resonance" in casts and set(casts) <= {"quarry-resonance", "quarry-falling-slate", "quarry-crosswind"}
        and {WEST,EAST} <= {e["targetId"] for e in result["defeats"]}
        and (result["tankMovedToPickup"] or result["doubleCapture"]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", type=Path)
    parser.add_argument("--leader-target", choices=("free-selection","boss-focus"), default="boss-focus")
    args = parser.parse_args()
    if args.server: host.DLL = args.server.resolve()
    config, source = config_evidence()
    with socket.socket() as port:
        port.bind(("127.0.0.1",0))
        url = f"http://127.0.0.1:{port.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=host.PROJECT/"state/test-work", prefix="quarry-tank-") as tmp:
        with host.serve(url,tmp):
            player = Character(url, "quarry-tank")
            prepare_party(player)
        edit_fixture(Path(tmp), set_levels)
        with host.serve(url,tmp):
            result = fight(player, config, args.leader_target)
    result.update(config=source, leaderTargeting=args.leader_target, fixture="A normal level-one horde created the companions. Only the four permanent job levels were then set to 10 in an isolated save. The THM human slot and three AI entered through the dungeon command.")
    target = host.PROJECT / "state/test-work/quarry-pull" / (args.leader_target + ".json")
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print({k:result[k] for k in ("passed","closestLiveSeparation","maxDisplacement","bossResolvedAbilities")})
    print("pull events", [(e["kind"], e["targetId"]) for e in result["tankPullEvents"]], flush=True)
    assert result["passed"], target


if __name__ == "__main__":
    main()
