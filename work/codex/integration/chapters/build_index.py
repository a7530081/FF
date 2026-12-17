"""Build only the compact chapter diagnostics from the reviewed project tables.

No text, saves, NPCs, coordinates or assets are exported. Defaults to verify.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
QUEST = ROOT / "data/original-client/quests"
MSQ = ROOT / "data/story/msq"
INDEX = HERE / "index.json"
CODE = ROOT / "src/Reimagined.Runs/ChapterReadiness.cs"
SIZES = [218, 80, 138, 162, 157, 155, 125]
BRANCHES = {"shared": 0, "uldah": 1, "gridania": 2, "limsa": 3}
LANES = {"hw": 2, "sb": 3, "shb": 4, "ew": 5, "dt": 6}


def check(ok, field):
    if not ok:
        raise ValueError(field)


def unique(pairs):
    row = {}
    for key, value in pairs:
        check(key not in row, "duplicate JSON property")
        row[key] = value
    return row


def numeric(values, limit):
    check(type(values) is list and len(values) == len(set(values)) and
          all(type(x) is int and 0 < x <= limit for x in values), "non-numeric key")
    return values


def build():
    sources = {}

    def read(path):
        check(path == path.resolve(strict=True) and path.is_relative_to(ROOT), "unexpected source")
        data = path.read_bytes().replace(b"\r\n", b"\n")
        sources[path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
        return json.loads(data, object_pairs_hook=unique)

    chain = read(MSQ / "chain.json")["quests"]
    coverage = read(HERE.parent / "story-coverage/counts.json")
    check(len(chain) == coverage["all"]["total"] == sum(SIZES), "coverage count")
    check([v["total"] for v in coverage["versions"].values()] == SIZES, "coverage version sizes")
    arr = {q["questId"]: q for q in read(QUEST / "msq-arr.json")["quests"]}
    post = {q["id"] for q in read(ROOT / "work/codex/arr-post/scope.json")["quests"]}
    check(len(arr) == 298 and len(post) == 80 and post <= arr.keys(), "ARR scope")
    by_id = {q["id"]: q for q in chain}
    check(len(by_id) == len(chain), "duplicate quest")
    sources_by_id = {}
    chapters = {}
    for path in sorted(QUEST.glob("e28-xdef-*/register.json")):
        version = LANES[path.parent.name.split("-")[2]]
        register = read(path)
        check(not any(register.get(k) for k in ("registered", "enabled", "live")), "changed lane")
        for rec in register["quests"]:
            n = rec.get("id", rec.get("questId"))
            check(n in by_id and n not in sources_by_id and n not in arr, "duplicate chapter")
            check(by_id[n]["prev"] == rec["previous"], "lane predecessor")
            sources_by_id[n] = path.parent
            chapters[n] = version
    check(set(chapters) | set(arr) == set(by_id), "partition")
    expansion = defaultdict(list)
    for link in read(HERE.parent / "expansion-duty/readiness.json")["rows"]:
        expansion[link["quest"]].append((link["cfc"], link["content"], link["zone"]))
    check(len(expansion) == 61 and sum(map(len, expansion.values())) == 72, "duty catalog")

    # Use only scene filenames. This is presence, never a claim of dispatch support.
    scene_ids = {}
    for path in [QUEST / "scenes", QUEST / "trial/scenes", *(d / "scenes" for d in set(sources_by_id.values()))]:
        scene_ids[path] = {int(p.stem) for p in path.glob("*.json") if p.stem.isascii() and
                           p.stem.isdigit() and p.name == f"{int(p.stem)}.json" and p.is_file() and not p.is_symlink()}
    rows = []
    seen = set()
    for position, q in enumerate(chain):
        n = q["id"]
        prev = numeric(q["prev"], 99999)
        check(type(n) is int and 65536 <= n <= 99999 and q["order"] == position and
              all(i in seen for i in prev) and q["prevJoin"] in ("all", "any"), "order")
        seen.add(n)
        if n in arr:
            v = int(n in post)
            req = arr[n]["requirements"]
            check(req["previousQuestJoin"] == q["prevJoin"] and
                  [r["id"] for r in req["previousQuests"]] == prev, "ARR previous")
            scene = n in scene_ids[QUEST / "scenes"] or n in scene_ids[QUEST / "trial/scenes"]
        else:
            v = chapters[n]
            scene = n in scene_ids[sources_by_id[n] / "scenes"]
        check(v == next(i for i in range(7) if position < sum(SIZES[:i+1])), "chapter order")
        instance = []
        if q["instances"]:
            quest = read(MSQ / "quests" / f"{n}.json")
            check(quest["id"] == n, "instance quest")
            entries = quest["content"]["instanceContent"]
            check(len(entries) == len(q["instances"]), "instance coverage")
            instance = [(x["cfcId"], x["instanceContentId"], x["territoryId"]) for x in entries]
        if n in arr:
            check(instance == [(x["cfcId"], x["instanceContentId"], x["territoryId"])
                               for x in arr[n]["instances"]], "ARR instance keys")
        links = expansion.get(n, [])
        check([e for e in instance if e in links] == links, f"expansion duty order {n}")
        if n in arr:
            for cfc, content, zone in instance:
                check(type(cfc) is int and cfc > 0, "ARR CFC number")
                entry = read(QUEST.parent / "duties" / f"cfc-{cfc}.json")["duty"]
                check((entry["cfc"], entry["instanceContentRow"], entry["territoryType"],
                       entry["unlock"]["msqQuest"]["id"]) == (cfc, content, zone, n), "ARR CFC identity")
            links = instance
        duties = numeric([r[0] for r in instance], 65535)
        check(q["issuer"]["territoryId"] in q["territories"] and 1 <= q["level"] <= 100, "issuer")
        rows.append(dict(id=n, v=v, level=q["level"], branch=BRANCHES[q["branch"]],
                         issuer=q["issuer"]["territoryId"], any=int(q["prevJoin"] == "any"),
                         prev=prev, scene=int(scene), zones=numeric(q["territories"], 65535),
                         duties=duties, linked=[r[0] for r in links], battles=numeric(q["questBattles"], 65535)))
    check([Counter(x["v"] for x in rows)[i] for i in range(7)] == SIZES, "versions")
    check(sum(x["scene"] for x in rows[:298]) == 298 and
          sum(x["scene"] for x in rows[298:]) == coverage["all"]["scene_index"], "scenes")
    check(sum(map(lambda r: len(r["duties"]), rows)) == 99 and
          sum(bool(x["battles"]) for x in rows) == 85, "duty and battle rows")
    check(sum(len(x["linked"]) for x in rows) == 95 and
          sum(bool(x["linked"]) for x in rows) == 81, "phase-matched CFC keys")
    digest = hashlib.sha256(json.dumps(sources, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"schema": 1, "sources": len(sources), "digest": digest, "rows": rows}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    doc = build()
    data = (json.dumps(doc, ensure_ascii=True, separators=(",", ":")) + "\n").encode()
    pin = hashlib.sha256(data).hexdigest()
    if args.write:
        INDEX.write_bytes(data)
    else:
        check(INDEX.read_bytes().replace(b"\r\n", b"\n") == data, "rebuild chapter index")
        check(re.findall(r'IndexHash = "([a-f0-9]{64})"', CODE.read_text(encoding="utf-8-sig")) == [pin],
              "review and pin new index explicitly")
    print(f"CHAPTERS {len(doc['rows'])} sources={doc['sources']} bytes={len(data)} sha256={pin}")


if __name__ == "__main__":
    main()
