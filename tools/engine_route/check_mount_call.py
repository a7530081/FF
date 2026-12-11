"""Observe summon start, walking, boarding, cancellation and completion through the field authority."""
import json
from pathlib import Path
import socket
import tempfile

import check_field_play as host
from check_field_contact import Traveler
from check_field_flight import setup_career


def main():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        url=f"http://127.0.0.1:{sock.getsockname()[1]}"
    checks={}
    with tempfile.TemporaryDirectory(dir=host.PROJECT/"state/test-work") as temp:
        with host.serve(url,temp):
            driver=Traveler(url,140,"THM")
            rider=Traveler(url,140,"THM")
        setup_career(Path(temp),driver.id,lambda c:c["mainScenario"]["completedQuestIds"].extend([66049,67895]))
        with host.serve(url,temp):
            driver.enter()
            rider.enter()
            start=driver.cmd("field-mount",{"mountId":247})
            person=driver.person(start)
            call=person["mountCall"]
            checks["startsOnFoot"]=person["mountId"]==0 and call["mountId"]==247
            checks["sixtyTicks"]=call["completesAt"]-call["startedAt"]==60
            observed=next(p for p in rider.state()["field"]["people"] if p["id"]==driver.id)
            checks["peerObservesSameCall"]=observed["mountCall"]==call and observed["mountId"]==0
            repeat=driver.cmd("field-mount",{"mountId":247})
            checks["repeatKeepsDeadline"]=driver.person(repeat)["mountCall"]==call
            rider.cmd("field-board",{"driverId":driver.id},"field-unavailable")
            driver.cmd("field-move",{"x":1})
            end=host.wait_mounted(driver.state,driver.id,247)
            mounted=driver.person(end)
            checks["completedWhileWalking"]=mounted["x"]>person["x"] and mounted["mountCall"] is None
            checks["finishedOnTimeOrLater"]=end["field"]["snapshotTick"]>=call["completesAt"]
            driver.cmd("field-boarding",{"open":True})
            passenger=rider.person(rider.cmd("field-board",{"driverId":driver.id}))
            checks["passengerNoDriverCall"]=passenger["mountCall"] is None and passenger["driver"]==driver.id and passenger["seat"]==1
            driver.cmd("field-dismount")
            driver.cmd("field-mount",{"mountId":15})
            after=driver.person(driver.cmd("field-dismount"))
            checks["cancelledOnFoot"]=after["mountCall"] is None and after["mountId"]==0
            driver.cmd("field-mount",{"mountId":15})
            driver.cmd("field-leave")
            again=driver.person(driver.enter())
            checks["exitClearsCall"]=again["mountCall"] is None and again["mountId"]==0
    assert all(checks.values()),checks
    evidence={"checks":checks,"call":call,"startedX":person["x"],"finishedX":mounted["x"],
              "firstObservedMountedTick":end["field"]["snapshotTick"],"passengerSeat":passenger["seat"]}
    (host.PROJECT/"evidence/travel/mount-call-authority.json").write_text(json.dumps(evidence,indent=2),"utf-8")
    print(checks)


if __name__=="__main__":
    main()
