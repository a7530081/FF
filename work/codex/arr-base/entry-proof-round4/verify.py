"""Run from this directory with py -3 -B -X utf8 verify.py. No listeners or live inputs."""
from collections import Counter
from copy import deepcopy
import json
import sys

from audit import build, HERE
from observe import compare


def sample(cfc, duty):
    # Deliberate synthetic landmark coordinates, never a claimed spawn.
    identity = dict(run=1, actor=2, instance=3, build="synthetic",
                    cfc=cfc, content=duty["content"], zone=duty["zone"])
    events = [dict(identity, ordinal=i, phase=phase) for i, phase in enumerate(
        ("freshAllocation", "initialZoneLoad", "firstPlayerPosition"))]
    events[-1].update(layerSet=duty["layerSet"], position=duty["landmarks"][0]["position"],
                      pop=None, beforeControl=True)
    return dict(binding=identity, events=events)


def check(name, data):
    path = HERE/name
    contents = (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False)+"\n").encode()
    if sys.argv[1:] == ["--generate"] and not path.exists():
        path.open("xb").write(contents)
    if path.read_bytes() != contents:
        raise ValueError("Recheck source data for "+name)


def verify():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    data = build()
    assert set(data["duties"]) == {58, 61, 830}
    check("verified.json",data)
    samples = [sample(k,v) for k,v in sorted(data["duties"].items())]
    check("synthetic.json",samples)
    cases = Counter()
    for row in json.loads((HERE/"synthetic.json").read_bytes()):
        binding,events = row["binding"],row["events"]
        duty = data["duties"][binding["cfc"]]
        for option in ({}, {"enabled": 1}, {"enabled": "False"}):
            assert compare(**row, **option) == {"result":"OFF", "entrance":"OPEN"}
            cases["disabled"] += 1
        valid = compare(**row, enabled=True)
        assert valid["result"]=="COMPARED" and valid["entrance"]=="OPEN"
        assert valid["reportedPop"]["reference"]=="NOT_RECORDED"
        assert valid["exit"] > 0 and valid["landmarks"][duty["landmarks"][0]["instance"]]==0
        assert len(valid["allPops"]) == (49 if binding["cfc"]==830 else 3)
        cases["synthetic"] += 1
        layout = data["layouts"][duty["background"]]
        for layer in layout["layers"]:
            expected = "OTHER_SET" if layer["territories"] else "INCLUDE_EMPTY"
            for obj in layer["pops"]:
                copy = deepcopy(row)
                copy["events"][-1].update(pop=obj["instance"],position=obj["position"])
                result = compare(**copy,enabled=True)
                assert result["entrance"]=="OPEN"
                assert result["reportedPop"]["reference"]==expected
                assert result["reportedPop"]["distance"]==0
                cases[expected]+=1
        copy = deepcopy(row)
        copy["events"][-1].update(pop=1,position=duty["exit"]["position"])
        result = compare(**copy,enabled=True)
        assert result["entrance"]=="OPEN" and result["exit"]==0
        assert result["reportedPop"]["reference"]=="UNLISTED"
        cases["unknown-at-exit"] += 1

        def reject(seq,reason,identity=binding):
            assert compare(identity,seq,enabled=True)=={
                "result":"REJECTED","reason":reason,"entrance":"OPEN"}
            cases["rejected"] += 1

        reject(events[1:],"incomplete-or-extra")
        reject(events + events[2:],"incomplete-or-extra")
        reject(events[:1]+events[:1]+events[2:],"not-first")
        reject(events,"identity",dict(binding,run=True))
        for field in binding:
            for i in range(3):
                altered = deepcopy(events)
                altered[i][field] = "other-build" if field=="build" else binding[field]+1
                reject(altered,"cross-allocation")
        for field in ("zone","content","cfc"):
            wrong = {field:binding[field]+1}
            reject([dict(e,**wrong) for e in events],"duty",dict(binding,**wrong))
        for n,field,replacements,reason in (
            (0,"phase",["reconnect","rejoin","transfer"],"not-first"),
            (1,"phase",["move","death","respawn","warp"],"not-first"),
            (2,"phase",["respawn","secondPosition","revive"],"not-first"),
            (2,"ordinal",[3,True,2.0],"not-first"),
            (2,"beforeControl",[False,1],"after-control"),
            (2,"position",[[1,2],None,[1,True,3],[1,2,float("nan")],[1,2,float("inf")]],"position"),
            (2,"layerSet",[None,0,264501,float(duty["layerSet"])],"layer-set"),
            (2,"pop",[False,-1,1.5],"pop"),
            (2,"moved",[True],"schema"),
        ):
            for replacement in replacements:
                altered = deepcopy(events)
                altered[n][field] = replacement
                reject(altered,reason)

    assert cases["OTHER_SET"]==38 and cases["INCLUDE_EMPTY"]==17
    print("Synthetic replay only / live entrances OPEN",dict(cases))


if __name__ == "__main__":
    verify()
