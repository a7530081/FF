"""Compare installed escort stops against the local story table and receipt counts."""
import re
from collections import Counter
from paired import ROOT, msq_batch


def verify_escort(receipt, routes):
    text = (ROOT / "src/Reimagined.Runs/ChapterSolo.cs").read_text(encoding="utf-8-sig")
    pattern = r"\((\d+),(\d+)\) => new\((\d+),(\d+),(\d+),(\d+),(\d+),(\d+),new\(([^)]+)\),(true|false)\),"
    seen = set()
    counts = Counter()
    for match in re.finditer(pattern, text):
        quest, seq, zone, marker, npc, first, second, successor = map(int, match.groups()[:8])
        xyz = [float(x.removesuffix("f")) for x in match[9].split(",")]
        key = quest, seq
        if key in seen:
            raise ValueError(f"duplicate escort stop {key}")
        seen.add(key)
        steps = routes[quest]["steps"]
        index, = [i for i, s in enumerate(steps) if s["seq"] == seq and s["block"]]
        story = msq_batch.context(ROOT, quest)["story"]
        todo, = [s for s in story["objectives"]["todos"] if s["completesSeq"] == seq]
        names = {t["id"]:t["name"] for t in todo["targets"] if t["kind"] == "ENpcResident"}
        places = [p for p in todo["levelDetails"] if p["levelId"] == marker]
        if not places or not all(p["territoryId"] == zone and p["position"] == xyz and
                (p["levelType"] == 51 if match[10] == "true" else p["object"] == npc) for p in places):
            raise ValueError(f"escort position mismatch {key}")
        if not (npc in names and first in names and (not second or second in names and second != first)
                and successor == steps[index + 1]["seq"] and todo["qty"] == 1):
            raise ValueError(f"escort actor or sequence mismatch {key}")
        if "兩位同行者" in todo["text"] and (not second or names[npc] not in todo["text"]):
            raise ValueError(f"escort dialogue mismatch {key}")
        counts[quest] += 1
    results = receipt["results"]
    if not counts or len(counts) != len(results) or any(
            not r["paid"] or not r["replayDenied"] or r["denied"] != 10 * counts[r["id"]]
            for r in results) or {r["id"] for r in results} != set(counts):
        raise ValueError("escort receipts incomplete")
    return counts
