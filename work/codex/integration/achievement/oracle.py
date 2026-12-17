"""Offline oracle for the registered rules. Pure E27 module and the supplied static table only."""
import collections
import importlib.util
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SPEC = importlib.util.spec_from_file_location(
    "e27_achievements_rules", ROOT / "work/original-client-run/e27_achievements_rules.py"
)
rules = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rules)


def create():
    with (ROOT / "data/original-client/e27-sys-achievements/achievements.json").open(encoding="utf8") as stream:
        table = {row["id"]: row for row in json.load(stream)["achievements"]}
    book = rules.AchievementBook(table, enabled=True)
    conditions = [r["rule"] for r in table.values() if r["rule"] and r["rule"]["armed"]]
    kinds = collections.Counter(r["rule"] for r in conditions)
    if len(table) != 3824 or kinds != {
        "counter": 8, "classjob-level": 262, "quest-complete": 361, "quest-any": 10,
        "all-achievements": 66, "duty-clear": 1,
    }:
        raise ValueError("Review the new achievement source before replacing the baseline.")
    trials = []

    def apply(kind, x, y=0):
        event = {"eventId": str(len(trials) + 1), "kind": kind}
        if kind == "kill":
            book.counters[11] = x - 1  # Seed the precursor only. No 200,000-event scan.
        elif kind == "quest-complete":
            event["quest"] = x
        elif kind == "classjob-level":
            event.update(classJob=x, level=y)
        else:
            raise ValueError(kind)
        fresh = sorted(row["id"] for row in book.apply(event))
        trials.append({"kind": kind, "key": x, "level": y, "earned": fresh, "points": book.points})

    for n in sorted(r["threshold"] for r in conditions if r["rule"] == "counter"):
        for count in (n - 1, n, n + 1):
            apply("kill", count)
    for job, level in sorted((r["classJob"], r["level"]) for r in conditions if r["rule"] == "classjob-level"):
        for observed in (level - 1, level, level):
            apply("classjob-level", job, observed)
    quests = {r["quest"] for r in conditions if r["rule"] == "quest-complete"}
    quests.update(q for r in conditions if r["rule"] == "quest-any" for q in r["quests"])
    for q in sorted(quests):
        apply("quest-complete", q)
        apply("quest-complete", q)
    apply("quest-complete", 9999999)
    apply("classjob-level", 99999, 100)
    # No authoritative non-test duty 84 settlement event is available here.
    possible = {row["id"] for row in table.values() if row["rule"] and row["rule"]["armed"]
                and row["rule"]["rule"] not in ("all-achievements", "duty-clear")}
    composites = {row["id"]: set(row["rule"]["achievements"]) for row in table.values()
                  if row["rule"] and row["rule"]["armed"] and row["rule"]["rule"] == "all-achievements"}
    while additions := {aid for aid, needs in composites.items() if needs <= possible} - possible:
        possible.update(additions)
    if possible.intersection(composites) != {136, 318, 414} or set(book.done) != possible or 1067 in book.done:
        raise ValueError(f"Review {len(book.done)} outcomes against the {len(possible)} reachable rules.")
    out = {"trials": trials, "titles": sorted(book.titles), "pending": sorted(book.pending_items.items())}
    scratch = HERE / ".scratch"
    scratch.mkdir(exist_ok=True)
    (scratch / "expected.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf8")


if __name__ == "__main__":
    create()
