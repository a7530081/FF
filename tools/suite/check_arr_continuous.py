"""Read one completed fast result. Never run the game or open character saves."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from types import SimpleNamespace

import run

QUESTS = (69402, 66376, 66379, 66381, 66382, 66384, 66386, 66391, 66392, 66393,
          66053, 69403, 66412, 66414, 66054, 66419, 66420, 66422, 66423, 66425,
          66426, 66433, 66446, 66447, 66448, 69404, 66460, 66463, 69405, 66474,
          66475, 66476, 66477, 66488, 66489, 66491, 66492, 66495, 66496, 66497,
          66498, 66499)


def verify(text):
    issue = run.route_issue(SimpleNamespace(name="ArrLimsaContinuous", tier="fast"), text)
    if issue:
        raise ValueError(issue)
    rows = []
    # Worker diagnostics can interleave on stderr. Only group buffered stdout records.
    saved, party, ice = [], [], []
    indices = {run.route_label(i): i for i in range(12)}
    for line in text.splitlines():
        if line.startswith("PASS saved report "):
            saved.append(line)
        elif line.startswith("IC11 actual party "):
            party.append(line)
        elif line.startswith("PASS forest 132/114 "):
            ice.append(line)
        elif line.startswith("PASS route-complete "):
            label = line.removeprefix("PASS route-complete ")
            i = indices.pop(label)
            job, order = label.split()
            picks = {66379: 0, 66463: int(order[0] != "a")}
            picks.update(dict.fromkeys((66414, 66054), "agm".index(order[0])))
            picks.update(dict.fromkeys((66420, 66423, 66426), i % 4))
            picks.update(dict.fromkeys((66476, 66489, 66491, 66492, 66495),
                                       dict(agm=1, amg=2, gam=3).get(order, 0)))
            if saved != [f"PASS saved report {q} choice={picks.get(q, -1)}" for q in QUESTS]:
                raise ValueError(label + " saved reward order or choice")
            allies = "ARC,CNJ,LNC" if job == "MRD" else "ARC,CNJ,GLA"
            if party != [f"IC11 actual party {job} {allies}"]:
                raise ValueError(label + " Stone Vigil party mismatch")
            if ice != [f"PASS forest 132/114 grounded=97 site={site} credit=1"
                       for site in (4298917, 4298919, 4298921)]:
                raise ValueError(label + " ice placements changed; recheck territory 155")
            rows.append(label)
            saved, party, ice = [], [], []
    if indices or saved or party or ice:
        raise ValueError("Missing or trailing evidence")
    attempts = re.findall(r"^QB58 (\w+) field=(\w+) .* attempt=(\d+) .* issues=(\d+)$", text, re.M)
    wins = Counter(job for job, result, _, _ in attempts if result == "won")
    if wins != {"MRD": 6, "ACN": 6} or any(issues != "0" for *_, issues in attempts):
        raise ValueError("Incomplete QB58 victories or encounter issues")
    return dict(routes=len(rows), saved_rewards=len(rows) * len(QUESTS),
                level_assists=Counter(re.findall(r"^ASSIST level job=\w+ quest=(\d+) ", text, re.M)),
                qb61_retries=text.count("RETRY dragon "),
                qb58_retries=sum(int(n) > 1 for _, _, n, _ in attempts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result_dir", type=Path)
    args = parser.parse_args()
    report = json.loads((args.result_dir / "result.json").read_text(encoding="utf-8-sig"))
    if report["build"]["status"] != "pass" or report["background_errors"]:
        raise SystemExit("Build or background checks failed")
    for name in ("ArrLimsaContinuous", "ArrCities", "ArrLimsa", "suite-selection",
                 "arr-worker-errors", "arr-limsa-errors"):
        matches = [s for s in report["suites"] if s["name"] == name]
        if len(matches) != 1 or matches[0]["status"] != "pass" or matches[0]["exit"] != 0:
            raise SystemExit("Missing or failed " + name)
    log = args.result_dir / "logs/ArrLimsaContinuous.log"
    text = log.read_text(encoding="utf-8-sig")
    summary = verify(text)
    for marker in ("PASS saved report 69402", "IC11 actual party MRD", "site=4298917",
                   "\nQB61 ACN field=won", "4001014/1455/1680", "tools=2 surveys=2"):
        try:
            verify(text.replace(marker, "incorrect", 1))
        except ValueError:
            continue
        raise SystemExit("Mutation escaped detection: " + marker)
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
