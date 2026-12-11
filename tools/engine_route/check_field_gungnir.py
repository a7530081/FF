"""Check the manual Black Shroud spear drill and authoritative movement before and after Bind."""
import argparse
import json
import math
from pathlib import Path
import socket
import tempfile
import time

import check_field_play as host
from check_field_contact import Traveler


def actor(player, state):
    return next(a for a in state["combat"]["actors"] if a["id"] == player.id)


def point(row):
    return (row["position"]["x"], row["position"]["z"])


def bind(row):
    return next((status for status in row["statuses"] if status["id"] == "bind"), None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", type=Path)
    args = parser.parse_args()
    if args.server:
        host.DLL = args.server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url=f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=host.PROJECT/"state/test-work",prefix="gungnir-") as save, host.serve(url,save):
        player=Traveler(url,148,"CNJ")
        view=player.enter()["field"]
        practice=next(target for target in view["targets"] if target["manualOnly"])
        assert practice["preview"]["name"]=="神槍昆古尼爾" and not any(t["manualOnly"] for t in view["targets"][:3])
        player.cmd("field-hunt", {"index":practice["index"],"buildId":player.build}, "field-unavailable")
        at=player.walk(practice["x"], practice["z"])
        assert at["field"]["contact"] is None and at["field"]["autoBattle"] is True
        player.engage("field-unavailable")
        player.cmd("field-auto", {"enabled":False})
        entry=player.cmd("field-hunt", {"index":practice["index"],"buildId":player.build})
        assert entry["character"]["run"]["dungeonId"]=="field-hunt.148.gungnir"
        deadline=time.monotonic()+12
        while time.monotonic()<deadline:
            state=player.state()
            found=bind(actor(player,state))
            if found: break
            time.sleep(.08)
        assert found and found["sourceStatusId"]==13 and found["sourceId"]=="field-gungnir.148",found
        assert found["expiresAt"]-found["startedAt"]==300,found
        start=point(actor(player,state))
        player.cmd("move",{"x":1,"z":0})
        time.sleep(.24)
        still=player.cmd("move",{"x":0,"z":0})
        held=point(actor(player,still))
        assert math.dist(start,held)<.001 and bind(actor(player,still))
        while time.monotonic()<deadline+5:
            if not bind(actor(player,player.state())): break
            time.sleep(.07)
        player.cmd("move",{"x":1,"z":0})
        time.sleep(.24)
        released=player.cmd("move",{"x":0,"z":0})
        moved=point(actor(player,released))
        assert math.dist(held,moved)>.3 and not bind(actor(player,released))
        events=[e for e in still["combat"]["events"] if e["actorId"]=="field-gungnir.148" and e["abilityId"]=="field-action.786"]
        assert any(e["kind"]=="enemy-hit" and e["targetId"]==player.id for e in events)
        proof={"passed":True,"territory":148,"practice":practice,"enteredManually":True,"autoContact":None,
            "enemy":entry["combat"]["enemies"][0]["nativeModelPath"],"actionId":786,"bound":found,
            "movement":{"before":start,"during":held,"afterExpiry":moved},"events":events}
    (host.PROJECT/"evidence/field-gungnir-http.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2)+"\n","utf-8")
    print("PASS: optional spear encounter, native row 13, 300 ticks immobile, ordinary movement restored")


if __name__=="__main__":
    main()
