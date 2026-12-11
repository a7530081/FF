"""Verify field proximity, manual engagement and persisted auto battle on the loopback authority."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import socket
import tempfile
import time
from uuid import uuid4

import check_field_play as host


class Traveler:
    def __init__(self, base, zone, job, appearance=None):
        self.base = base
        self.zone = zone
        self.token = host.req(base, "/api/session", {})["token"]
        request = {"requestId": uuid4().hex, "name": job + " 接觸測試", "jobId": job}
        if appearance is not None:
            request["appearance"] = appearance
        career = host.req(base, "/api/characters", request, self.token)["career"]
        self.id = career["characterId"]
        catalog = host.req(base, "/api/catalog", token=self.token)
        self.build = next(b["id"] for b in catalog["builds"] if job in b["jobIds"])

    def state(self):
        return host.req(self.base, "/api/state?characterId=" + self.id, token=self.token)

    def cmd(self, kind, args=None, deny=None):
        reply = host.req(self.base, "/api/command", {
            "characterId": self.id, "requestId": uuid4().hex, "kind": kind, "args": args or {}
        }, self.token)
        if deny:
            assert reply.get("accepted") is False and reply["reason"] == deny, (kind, reply.get("reason"), reply.get("detail"))
            return
        assert reply.get("accepted") is True, (kind, reply.get("reason"), reply.get("detail"))
        return reply["state"]

    def enter(self):
        return self.cmd("field-enter", {"zoneId": self.zone})

    def mount(self, mount_id):
        self.cmd("field-mount", {"mountId":mount_id})
        return host.wait_mounted(self.state,self.id,mount_id)

    def person(self, state):
        return next(p for p in state["field"]["people"] if p["id"] == self.id)

    def walk(self, x, z):
        # Read the server's actual position after each pulse and slow on approach.
        limit = time.monotonic() + 11
        while time.monotonic() < limit:
            snapshot = self.state()
            person = self.person(snapshot)
            dx, dz = x - person["x"], z - person["z"]
            distance = math.hypot(dx, dz)
            if distance < .035:
                stopped = self.cmd("field-move", {"x": 0, "z": 0, "y": 0})
                actual = self.person(stopped)
                if math.hypot(x - actual["x"], z - actual["z"]) < .04:
                    return stopped
                continue
            speed = 6 if person["mountId"] else 3.7
            divisor = max(distance, speed * .27)
            self.cmd("field-move", {"x": dx / divisor, "z": dz / divisor, "y": 0})
            time.sleep(.085)
        raise AssertionError(("unreachable", self.zone, (x, z), (person["x"], person["z"])))

    def engage(self, deny=None):
        return self.cmd("field-engage", {"buildId": self.build}, deny)

    def auto_actor(self, state):
        return next(a["autoCast"] for a in state["combat"]["actors"] if a["id"] == self.id)


def pack_approach(player):
    zone = player.zone
    nav = json.loads((host.PROJECT / "state/conversion-cache/field-hunts" / str(zone) / "navigation.json").read_text("utf-8"))
    half = nav["halfWidth"]
    cells = [(round(3 - t / 100) + half) * (2 * half + 1) + round(-6 * t / 100) + half for t in range(101)]
    assert all(nav["walkable"][i] for i in cells)
    max_step = max(abs(nav["heights"][i] - nav["heights"][j]) for i, j in zip(cells, cells[1:]))
    assert max_step <= 1.6
    entry = player.enter()["field"]
    assert entry["autoBattle"] is True and entry["contact"] is None
    assert entry["pack"] == {"x": -6, "z": 2, "radius": 2.4}
    player.engage("field-unavailable")
    at_pack = player.walk(-6, 2)
    assert at_pack["field"]["contact"] == -1 and at_pack["location"] == "field"
    actual = player.person(at_pack)
    player.cmd("field-leave")
    return {"territoryId": zone, "arrival": [round(actual["x"], 3), round(actual["z"], 3)],
            "maxSourceGridStepM": round(max_step, 3), "contact": -1}


def distance_to(player, state, x, z):
    p = player.person(state)
    return round(math.hypot(x - p["x"], z - p["z"]), 3)


def complete(player):
    waves = set()
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        state = player.state()
        run = state["character"]["run"]
        waves.add(state["combat"]["encounterId"])
        if run["phase"] != "active":
            assert run["phase"] == "completed", (run["phase"], waves)
            return player.cmd("settle", {"runId": run["id"]}), sorted(waves)
        offer = run.get("offers")
        if offer:
            option = next((o for o in offer["options"] if not o["replacementRequired"]), offer["options"][0])
            choice = {"offerId": offer["id"], "abilityId": option["abilityId"]}
            if option["replacementRequired"]:
                choice["replacementAbilityId"] = option["replaceableAbilityIds"][0]
            player.cmd("select", choice)
        time.sleep(.14)
    raise AssertionError(("fight timed out", waves))


def seed_mount_only(temp, character_id):
    save = Path(temp) / "careers.json"
    envelope = json.loads(save.read_text("utf-8-sig"))
    assert hashlib.sha256(envelope["payload"].encode()).hexdigest().upper() == envelope["sha256"]
    payload = json.loads(envelope["payload"])
    career = payload["careers"][character_id]
    assert career["autoBattle"] is False
    career["mainScenario"]["completedQuestIds"].append(66049)
    envelope["payload"] = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    envelope["sha256"] = hashlib.sha256(envelope["payload"].encode()).hexdigest().upper()
    save.write_text(json.dumps(envelope, ensure_ascii=False), "utf-8")


def run(base, temp):
    with host.serve(base, temp):
        players = [Traveler(base, zone, job) for zone, job in ((134, "MRD"), (140, "THM"), (148, "CNJ"))]
        with ThreadPoolExecutor(max_workers=3) as pool:
            approaches = list(pool.map(pack_approach, players))
        player = players[1]
        print("PASS: entered all three field packs on foot", flush=True)
        player.enter()
        outside = player.walk(0, .22)
        far = distance_to(player, outside, 0, -2)
        assert 2.15 < far < 2.27 and outside["field"]["contact"] is None, (far, outside["field"])
        player.engage("field-unavailable")
        inside = player.walk(0, .09)
        near = distance_to(player, inside, 0, -2)
        assert 2.05 < near <= 2.15 and inside["field"]["contact"] == 0, near
        player.cmd("field-auto", {"enabled": False})
        player.engage("auto-battle-off")
        crossing = player.walk(0, -2)
        assert crossing["location"] == "field" and crossing["field"]["autoBattle"] is False
        assert crossing["character"]["run"] is None and crossing["field"]["contact"] == 0
        through = player.walk(0, -5)
        assert through["field"]["contact"] is None and through["location"] == "field"
        player.cmd("field-leave")
        assert player.enter()["field"]["autoBattle"] is False
        print("PASS: regular contact boundary and disabled walk-through", flush=True)
        # A different owner checks the normal automatic route without disturbing the manual trial.
        other = players[0]
        other.enter()
        ready = other.walk(0, .08)
        accepted_distance = distance_to(other, ready, 0, -2)
        assert ready["field"]["contact"] == 0 and accepted_distance <= 2.15
        wild = other.engage()
        assert wild["location"] == "dungeon" and len(wild["combat"]["enemies"]) == 1
        assert other.auto_actor(wild) is True

    seed_mount_only(temp, player.id)

    with host.serve(base, temp):
        assert player.state()["character"]["career"]["autoBattle"] is False
        assert player.enter()["field"]["autoBattle"] is False
        player.walk(0, .05)
        player.engage("auto-battle-off")
        manual = player.cmd("field-hunt", {"index": 0, "buildId": player.build})
        assert manual["location"] == "dungeon" and player.auto_actor(manual) is False
        time.sleep(.6)
        assert player.auto_actor(player.state()) is False
        assert player.auto_actor(player.cmd("autocast", {"enabled": True})) is True
        returned, _ = complete(player)
        assert returned["field"]["autoBattle"] is True
        player.cmd("field-leave")
        assert player.enter()["field"]["autoBattle"] is True
        print("PASS: manual battle inherits OFF and battle toggle survives field re-entry", flush=True)

    with host.serve(base, temp):
        assert player.enter()["field"]["autoBattle"] is True
        player.mount(15)
        mounted_single = player.walk(0, -2)
        assert player.person(mounted_single)["mountId"] == 15 and mounted_single["field"]["contact"] is None
        assert mounted_single["field"]["targets"][0]["available"]
        player.engage("field-unavailable")
        mounted_pack = player.walk(-6, 2)
        assert player.person(mounted_pack)["mountId"] == 15 and mounted_pack["field"]["contact"] is None
        player.engage("field-unavailable")
        assert player.cmd("field-dismount")["field"]["contact"] == -1
        pack_start = player.engage()
        run_id = pack_start["character"]["run"]["id"]
        assert pack_start["character"]["run"]["dungeonId"] == "field-horde.140" and player.auto_actor(pack_start)
        print("PASS: mounted contact suppressed at both single enemy and pack", flush=True)
        returned, waves = complete(player)
        assert len(waves) == 3 and returned["field"]["contact"] is None
        assert distance_to(player, returned, -6, 2) < .06
        player.engage("field-unavailable")
        still_locked = player.walk(-3, 2)
        mid = distance_to(player, still_locked, -6, 2)
        assert 2.4 < mid < 3.5
        assert player.walk(-6, 2)["field"]["contact"] is None
        player.engage("field-unavailable")
        beyond = player.walk(-2.18, 2)
        clear = distance_to(player, beyond, -6, 2)
        assert clear > 3.5 and beyond["field"]["contact"] is None
        new_contact = player.walk(-3.75, 2)
        assert new_contact["field"]["contact"] == -1
        repeat = player.engage()
        assert repeat["character"]["run"]["id"] != run_id
        assert repeat["character"]["run"]["dungeonId"] == "field-horde.140"
    return {
        "passed": True, "threeApproaches": approaches,
        "wildContact": {"thresholdM": 2.15, "outsideRejectedM": far, "insideNotifiedM": near,
                        "automaticSingleBattleStartedM": accepted_distance},
        "autoOff": {"canWalkThroughWildEnemy": True, "automaticCommandDenied": "auto-battle-off",
                    "manualBattleAutoCast": False, "offPersistedAfterReentryAndRestart": True,
                    "combatOnPersistedAfterReentryAndRestart": True},
        "mounted": {"mountId": 15, "readySingleEnemySuppressed": True, "packSuppressed": True},
        "pack": {"engageRadiusM": 2.4, "wavesDefeated": waves, "postSettlementEngageRejected": True,
                 "insufficientRetreatM": mid, "successfulRetreatM": clear, "secondDistinctRun": True},
        "fixture": "Only mount prerequisite quest 66049 was seeded, on one disposable character. All movement, combat, choices and settlement used the authority API."
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", type=Path, help="Path to a compiled server DLL.")
    args = parser.parse_args()
    if args.server:
        host.DLL = args.server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        base = f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=host.PROJECT / "state/test-work", prefix="field-contact-") as temp:
        report = run(base, temp)
    out = host.PROJECT / "evidence/client/field/contact-http.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", "utf-8")
    print("PASS: three field approaches, radius, manual combat, restart, mounts and post-settlement hysteresis", flush=True)


if __name__ == "__main__":
    main()

