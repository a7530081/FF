"""Read-only comparison of ARR contracts and projected TC objectives. No server or game execution."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
ROOT = BASE.parents[2]
DUTIES = BASE / "round2-duties"


def load(path):
    return json.loads(path.read_bytes())


def evidence(q, territory):
    result = []
    for todo in q["objectives"]["todos"]:
        for target in todo["targets"]:
            if target["role"] != "content-result":
                continue
            zones = sorted({level["territoryId"] for level in todo["levelDetails"]})
            result.append(dict(seq=todo["completesSeq"], result=target["id"], territories=zones,
                               acceptsClear=target["id"] == 5010000 and zones == [territory]))
    return result


def verify():
    if not __debug__:
        raise RuntimeError("assertions required")
    story = ROOT / "data/story/msq/quests"
    q = load(story / "65899.json")
    assert [(d["cfcId"], d["instanceContentId"], d["territoryId"], d["instruction"])
            for d in q["content"]["instanceContent"]] == [
                (59, 20004, 292, "Quest.InstanceContent"),
                (60, 20005, 293, "Quest.InstanceContent"),
                (61, 20006, 294, "Quest.InstanceContent")]
    assert q["objectives"]["todoCount"] == 2
    expected = [(1, 1010844, 5580789, 351), (255, 1010845, 5572612, 145)]
    for todo, (seq, npc, level, zone) in zip(q["objectives"]["todos"], expected, strict=True):
        target, = todo["targets"]
        pos, = todo["levelDetails"]
        assert (todo["completesSeq"], target["role"], target["kind"], target["id"]) == (seq,"target","ENpcResident",npc)
        assert (pos["levelType"],pos["object"],pos["levelId"],pos["territoryId"]) == (8,npc,level,zone)
    arr = load(ROOT / "data/original-client/quests/msq-arr.json")
    projection, = (row for row in arr["quests"] if row["questId"] == 65899)
    assert [(s["seq"],s["type"]) for s in projection["steps"]] == [(0,"accept"),(1,"talk"),(255,"report")]
    for cfc, zone, quest, seq in [(59,292,65899,[]),(60,293,65899,[]),(61,294,65899,[]),
                                  (16,1044,70058,[2]),(830,1048,70058,[4]),(84,426,65905,[3])]:
        folder = DUTIES / f"cfc-{cfc}"
        contract = load(folder / "result.json")
        patch = (folder / f"cfc-{cfc}.patch").read_text(encoding="utf-8")
        tail = patch.split(f"+++ b/data/original-client/duties/result-contracts/{cfc}.json\n")
        assert len(tail) == 2
        assert json.loads("\n".join(line[1:] for line in tail[1].splitlines() if line.startswith("+"))) == contract
        assert (contract["quest"],contract["territory"],contract["cfc"]) == (quest,zone,cfc)
        assert contract["registered"] is False and contract["finalDeathBinding"] is None
        events = evidence(load(story / f"{quest}.json"),zone)
        assert events == contract["objectives"]
        assert [e["seq"] for e in events if e["acceptsClear"]] == contract["clearSequence"] == seq
        if quest == 65899:
            assert events == [] and contract["partySize"] == 8
        print(cfc, zone, quest, seq)


if __name__ == "__main__":
    verify()
