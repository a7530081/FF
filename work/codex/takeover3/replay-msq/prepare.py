"""Read-only projection of the three E28 replay patches and current ARR data."""
from pathlib import Path
import json
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from project import build_fixture

ROOT = HERE.parents[3]
Q = ROOT / "data/original-client/quests"
ARCHIVE = ROOT / "work/e27/lanes"
TMP = ROOT / "work/e27/suite/tmp"
PARTS = {"msq-1": (1, 72), "msq-2": (73, 145), "msq-gap": (146, 199), "msq-3": (200, 298)}
EXTRAS = {66280: "blk-msq-missing", 66282: "blk-msq-missing", 66284: "b", 66053: "blk-msq-missing"}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read(p):
    return json.loads(p.read_bytes())


def patches():
    # Never import a script or materialize a path from a patch.
    old = {}
    for n, size in [(1, 72), (2, 73), (3, 99)]:
        lane = f"replay-msq-{n}"
        text = (ARCHIVE / lane / (lane + ".patch")).read_text("utf8")
        matches = re.finditer(r"^\+\+\+ b/tests/fixtures/e28-replay/(?:msq-[12]/)?(\d+)\.json\n@@ -0,0 \+1,(\d+) @@\n(.*?)(?=^diff --git |\Z)", text, re.M | re.S)
        rows = []
        for m in matches:
            added = m[3].splitlines()[:int(m[2])]
            require(len(added) == int(m[2]) and all(x.startswith("+") for x in added), m[1])
            fixture = json.loads("\n".join(x[1:] for x in added))
            qid = int(m[1])
            require(fixture["questId"] == qid and qid not in old, m[1])
            old[qid] = fixture
            rows.append(fixture["order"])
        start, end = PARTS[f"msq-{n}"]
        require(sorted(rows) == list(range(start, end + 1)) and len(rows) == size, lane)
    return old


def source(c, base, prev):
    qid = c["id"]
    overlay = EXTRAS.get(qid)
    if c["order"] >= 200:
        ref = prev["source"]["definitions"]
        if ref.startswith("lane "):
            overlay = ref.split()[1]
            if overlay == "msq-c":
                overlay = "c"
            require(re.fullmatch(r"(c|gap-(?:cap|order|data)-[1-6]|msq2x-(?:21-23|24-25|255)|blk-msq-missing)", overlay), ref)
    if overlay:
        p = Q / f"e27-{overlay}/{qid}.json"
        obj = read(p)
        q = obj if "steps" in obj else obj["definition"]
        return q, p.relative_to(ROOT).as_posix() + ("" if q is obj else "#definition")
    return base[qid], "data/original-client/quests/definitions-e25d.json"


def records():
    rows = [q for q in read(Q.parent / "catalogue/msq.json")["quests"] if q["expansion"] == 0]
    require([c["order"] for c in rows] == list(range(1, 299)) and len(set(c["id"] for c in rows)) == 298, "catalogue")
    old = patches()
    base = {q["questId"]: q for q in read(Q / "definitions-e25d.json")["quests"]}
    pl = {q["questId"]: q for q in read(Q / "playable.json")["quests"]}
    require([c["id"] for c in rows[145:199] if c["id"] not in base] == [66053], "recheck bridge")
    for c in rows:
        qid = c["id"]
        prev = old.get(qid)
        part = next(k for k, (a,b) in PARTS.items() if a <= c["order"] <= b)
        if part != "msq-gap":
            require(all(prev[k] == c[k] for k in ("order", "name", "level", "patch")), qid)
        story = read(ROOT / f"data/story/msq/quests/{qid}.json")
        q, path = source(c, base, prev)
        require(qid == story["id"] == q["questId"] and c["name"] == q["name"] == story["name"], qid)
        f = build_fixture(c, q, path, qid in pl, story, pl.get(qid))
        f.update(lane="replay-" + part, status="steps-listed")
        yield part, f, c, q, story, prev


def enrich(f, q, story, prev):
    """Added evidence never credits a step or a completion."""
    if f["order"] >= 200:
        require([s["seq"] for s in f["steps"]] == [s["seq"] for s in prev["steps"]], f["questId"])
        f["laneEvidence"] = {
            "note": "Archive only. Completion candidates are not credit or executable actions.",
            "source": prev["source"],
            "walkability": prev["walkability"],
            "steps": [{"seq": s["seq"], "complete": s["complete"]} for s in prev["steps"]]
        }
        for item in prev["walkability"]["gaps"]:
            f["open"].append(f"OPEN seq {item['seq']}: {item['gap']}")
    for step, src in zip(f["steps"], q["steps"]):
        seq = step["seq"]
        if step["type"] == "quest-battle" and not any(a["op"] == "quest-battle" for a in step["actions"]):
            candidates = story["content"].get("questBattles") or []
            if candidates:
                step["battleEvidence"] = candidates
                f["open"].append(f"OPEN seq {seq}: Quest parameters only, no verified step-to-battle mapping")
        for it in src["interactions"]:
            if it["playPlan"] is None:
                f["open"].append(f"OPEN seq {seq}: actor {it['actorId']} has no confirmed playPlan")
        if not any(ref["seq"] == seq for ref in f["path"]):
            f["open"].append(f"OPEN seq {seq}: no projected progression action")
    if f["playableStepsMatch"] is False:
        f["open"].append("OPEN: playable steps differ from this definition")
    f["replayStatus"] = "OPEN"


def index(part, entries):
    return {"schema": "e28-replay-index/1", "lane": "replay-" + part,
            "selection": "Expansion 0 catalogue order. Interleaved city branches, not a single run.",
            "orderFirst": entries[0]["order"], "orderLast": entries[-1]["order"],
            "count": len(entries), "quests": entries}


def expected():
    result, all_rows = {}, []
    groups = {k: [] for k in PARTS}
    for part, f, c, q, story, prev in records():
        enrich(f, q, story, prev)
        name = f"{part}/{c['id']}.json"
        result[name] = f
        row = {"questId": c["id"], "order": c["order"], "name": c["name"],
               "level": c["level"], "status": f["status"], "source": f["definitionSource"],
               "ops": f["ops"], "steps": len(f["steps"]), "gates": len(f["gates"])}
        groups[part].append(row)
        all_rows.append(dict(row, file=name))
    for part, group in groups.items():
        result[part + "/index.json"] = index(part, group)
    result["index.json"] = index("msq-arr", all_rows)
    return result


def main():
    data = expected()
    TMP.mkdir(exist_ok=True, parents=True)
    output = Path(tempfile.mkdtemp(prefix="replay-msq-", dir=TMP)) / "tests/fixtures/e28-replay"
    for name, obj in data.items():
        file = output / name
        file.parent.mkdir(parents=True, exist_ok=True)
        with file.open("x", encoding="utf8", newline="\n") as stream:
            json.dump(obj, stream, indent=1, ensure_ascii=False)
            stream.write("\n")
    print(output.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
