"""Exercise the town duty route with generated Level 1 careers and the regular loopback authority."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import socket
import tempfile
import time

from verify_polyglot_http import Character, host


def exercise(url, second_player):
    owner = Character(url, "full party", name="雙塔")
    guest = Character(url, "human participant", name="分攤") if second_player else None
    assert any(r["routeId"] == "party.eight-drill" for r in host.req(url,"/api/adventure",token=owner.token)["routes"])
    initial = owner.command("enter", routeId="party.eight-drill", buildId="thm.foundation")
    if guest:
        guest.command("party-join", partyId=initial["partyId"], buildId="thm.foundation")
    state = owner.state()
    members = state["members"]
    assert len(members) == 8 and sum(not m["isAi"] for m in members) == 1 + second_player
    jobs = Counter(m["jobId"] for m in members)
    # CompanionPlanner (2026-12-05): AI fill the missing full-party roles (2 tanks, 2 healers, 4 damage).
    role_of = {"MRD": "tank", "GLA": "tank", "WAR": "tank", "PLD": "tank", "CNJ": "healer", "WHM": "healer"}
    assert Counter(role_of.get(j, "dps") for j in [m["jobId"] for m in members]) == {"tank": 2, "healer": 2, "dps": 4}, jobs
    events, warnings = {}, {}
    deadline = time.monotonic() + 100
    while time.monotonic() < deadline:
        combat = state["combat"]
        for item in combat.get("partyMechanics") or []:
            if item["id"] not in warnings:
                warnings[item["id"]] = item
        for e in combat["events"]:
            if e["kind"].startswith("party-mechanic-"):
                events[e["sequence"]] = {key:e[key] for key in
                    ("kind","tick","abilityId","instanceId","targetId","amount","detail")}
        if guest and 710 < combat["tick"] < 920:
            guest.command("move", x=1, z=0)
        if state["character"]["run"]["phase"] != "active":
            break
        time.sleep(.12)
        state = owner.state()
    assert state["character"]["run"]["phase"] == "completed", state["combat"]["tick"]
    result = [e for e in events.values() if e["kind"] == "party-mechanic-resolved"]
    assert len(result) == 3, result
    stack = next(e for e in result if e["abilityId"] == "drill-stack")
    if guest:
        assert stack["detail"] == "underfilled" and stack["amount"] == 7, stack
        assert any(e["kind"] == "party-mechanic-failure-hit" and e["abilityId"] == "drill-stack"
                   for e in events.values())
    else:
        assert [e["amount"] for e in result] == [3,3,8] and all(e["detail"]=="success" for e in result), result
        hits = [e for e in events.values() if e["kind"]=="party-mechanic-hit"]
        assert len(hits)==8 and all(e["amount"]==105 for e in hits), hits
        assert set(warnings["drill-west"]["excludedActorIds"]) == set(warnings["drill-east"]["excludedActorIds"])
        assert owner.id in warnings["drill-west"]["excludedActorIds"]
    run_id = state["character"]["run"]["id"]
    settled = owner.command("settle", runId=run_id)
    assert settled["location"]=="town" and not settled["character"]["run"], settled["location"]
    return {"mode":"two humans and six companions" if guest else "one human and seven companions",
            "members":members,"warnings":warnings,"events":list(events.values()),"returnedTo":settled["location"]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server",type=Path)
    arguments=parser.parse_args()
    if arguments.server: host.DLL=arguments.server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        url="http://127.0.0.1:"+str(sock.getsockname()[1])
    with tempfile.TemporaryDirectory(dir=host.PROJECT/"state/test-work",prefix="eight-party-") as save, host.serve(url,save):
        with ThreadPoolExecutor(max_workers=2) as pool:
            cases=list(pool.map(lambda guest:exercise(url,guest),[False,True]))
    path=host.PROJECT/"evidence/encounters/eight-party-http.json"
    path.write_text(json.dumps({"passed":True,"route":"party.eight-drill","cases":cases},ensure_ascii=False,indent=2),encoding="utf8")
    for case in cases:
        print(case["mode"],[(e["abilityId"],e["amount"],e["detail"]) for e in case["events"] if e["kind"]=="party-mechanic-resolved"])


if __name__=="__main__":
    main()
