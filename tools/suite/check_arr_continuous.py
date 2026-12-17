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
          66498, 66499, 66503, 69406, 66511, 66055, 66056, 66514, 66516, 66517, 66518)


BRANCH = (66537, 66538, 69407)
FORT_FIRST = (66519, 66520, 66522)
FORT_AFTER = (66540, 66541, 66057, 66058)
FORT_WAVES = {62: (4, 6, 7), 63: (6, 3), 64: (4,), 65: (6, 15)}


def branch_quests(order):
    return BRANCH if order.index("g") < order.index("m") else (66538, 69407, 66537)


def post_cave_issue(text, labels):
    """Verify the ordered, per-character receipts. Worker diagnostics are not receipts."""
    remaining = set(labels)
    events = []
    posts = FORT_FIRST + BRANCH + FORT_AFTER
    soldiers = {55: 1809, 61: 1810, 62: 1811, 63: 1812, 64: 1813}
    roster = json.loads((Path(run.ROOT) / "data/original-client/spawns/156.json").read_text(encoding="utf-8-sig"))
    sites = {(g["bnpcBase"]["value"], g["bnpcName"]["id"]["value"], p["instanceId"])
             for g in roster["ambient"] for p in g["points"]}
    for line in text.splitlines():
        if not line.startswith("PASS route-complete "):
            if line.startswith("PASS disguise ") and " order=" in line:
                continue  # Separate, earlier interview quest.
            if line.startswith(("PASS cave ", "QB62 ", "QB63 ", "QB64 ", "QB65 ", "RETRY rescue62 ",
                                "RETRY fort", "PASS rescue62 ", "PASS marsh ", "PASS relays ",
                                "PASS disguise ", "PASS fort ", "PASS council ", "PASS continuous coast ")) or (
                    line.startswith("PASS saved report ") and any(f"report {q} " in line for q in posts)) or (
                    line.startswith("PASS coast death ") and any(f"quest={q} " in line for q in (66522, 66537, 66538))) or (
                    line.startswith("PASS forest ") and any(f"forest {b}/{n} " in line for b,n in soldiers.items())):
                events.append(line)
            continue
        label = line.removeprefix("PASS route-complete ")
        if label not in remaining:
            return "Unexpected post-cave route " + label
        remaining.remove(label)
        job, order = label.split()
        seen = set()
        for n, event in enumerate(events):
            if event.startswith("PASS forest "):
                match = re.fullmatch(r"PASS forest (\d+)/(\d+) grounded=[1-9]\d* site=(\d+) credit=1", event)
                if not match:
                    return label + " invalid soldier credit"
                base, name, site = map(int,match.groups())
                if site in seen or (base,name,site) not in sites:
                    return label + " wrong or repeated uniform soldier"
                seen.add(site)
                events[n] = f"soldier {base}/{name}"
            if event.startswith("QB"):
                match = re.fullmatch(
                    fr"QB(6[2-5]) {job} field=(won|lost) waves=(\d+)/(\d+) dead=(\d+)/(\d+) "
                    r"tick=[1-9]\d* companions=True kit=none target=.+", event)
                if not match:
                    return label + " missing field evidence"
                qb, result, wave, waves, dead, count = match.groups()
                sizes = FORT_WAVES[int(qb)]
                wave, waves, dead, count = map(int, (wave, waves, dead, count))
                if (waves != len(sizes) or count != sum(sizes) or not 1 <= wave <= waves or
                        (result == "won" and (wave != waves or dead != count)) or
                        (result == "lost" and not sum(sizes[:wave-1]) <= dead < sum(sizes[:wave]))):
                    return label + " invalid encounter counts for QB" + qb
                events[n] = f"QB{qb} {result}"
        def reward(q):
            return f"PASS saved report {q} choice=-1"
        def death(q, row):
            return f"PASS coast death {job} quest={q} zone=156 row={row}"
        expected = [f"PASS cave {label} kills=3 saved=3"]
        def battle(qb, seq):
            retry = "rescue62" if qb == 62 else f"fort{qb}"
            for attempt in (1, 2):
                if events[len(expected):len(expected)+1] != [f"QB{qb} lost"]:
                    break
                expected.extend([f"QB{qb} lost", f"RETRY {retry} {label} failed={attempt} saved={seq}"])
            expected.append(f"QB{qb} won")
        battle(62, 2)
        expected += [reward(66519), f"PASS rescue62 {label} rejected=lost,abandoned,timeout saved=255",
                     reward(66520), *(death(66522, dict(a=4301976,g=4301980,m=4301981,x=4301983)[ch])
                                      for ch in order+"x"), reward(66522), f"PASS marsh {label} kills=4 saved=4"]
        relay = [death(66537,row) for ch in order
                 for row in dict(a=(),g=(4300124,4300120,4300125),m=(4300128,))[ch]]
        relay += [reward(66537),f"PASS relays {label} scans=5 kills=4 handed=1"]
        salute = (4300144,4300145) if order.index("a") < order.index("m") else (4300145,4300144)
        uniform = [death(66538,row) for row in salute] + [reward(66538)]
        uniform += [f"soldier {base}/{soldiers[base]}" for base in [*(62+"agm".index(ch) for ch in order),55,61,55]]
        uniform += [reward(69407),f"PASS disguise {label} zone=156 coats=3 helmets=3 items=6223,6224"]
        first = "relay" if branch_quests(order)[0] == 66537 else "disguise"
        expected += (relay + uniform) if first == "relay" else (uniform + relay)
        expected.append(f"PASS fort {label} first={first} join=all")
        for qb, seq, quest in ((63, 2, 66540), (64, 10, 66541), (65, 5, 66057)):
            battle(qb, seq)
            expected.append(reward(quest))
        expected += [reward(66058), f"PASS council {label} ride=3 salutes=3 landing=130 restored=1"]
        company = dict(a=2, g=1, m=3)[order[0]]
        expected.append(f"PASS continuous coast {label} company={company} through={FORT_AFTER[-1]} reverse={order[0] > order[1]}")
        if events != expected:
            wanted = next((want for got,want in zip(events,expected) if got != want), f"{len(expected)} events")
            return label + " incomplete post-cave route, expected " + wanted
        events = []
    if remaining or events:
        return "Missing or trailing post-cave evidence"
    return None


def verify(text):
    issue = run.route_issue(SimpleNamespace(name="ArrLimsaContinuous", tier="fast"), text)
    if issue:
        raise ValueError(issue)
    rows = []
    # Worker diagnostics can interleave on stderr. Only group buffered stdout records.
    saved, party, ice = [], [], []
    ambush = []
    indices = {run.route_label(i): i for i in range(12)}
    for line in text.splitlines():
        if line.startswith(("QB45 ", "RETRY ambush ", "PASS Ifrit ")):
            ambush.append(line)
        elif line.startswith("PASS saved report "):
            saved.append(line)
        elif line.startswith(("IC11 actual party ", "IC20003 actual party ")):
            party.append(line)
        elif line.startswith("PASS forest 132/114 "):
            ice.append(line)
        elif line.startswith("PASS route-complete "):
            label = line.removeprefix("PASS route-complete ")
            i = indices.pop(label)
            job, order = label.split()
            if len(ambush) not in (2, 4, 6) or ambush[-1] != f"PASS Ifrit {job} QB45, CFC56 and report":
                raise ValueError(label + " incomplete ambush")
            for attempt in range(len(ambush) // 2):
                last = 2 * attempt == len(ambush) - 2
                result = "won waves=4/4 dead=22/22" if last else r"lost waves=[1-4]/4 dead=([0-9]|1[0-9]|2[01])/22"
                if not re.fullmatch(f"QB45 {job} field=" + result + r" tick=[0-9]+ companions=False kit=none target=.+", ambush[2 * attempt]):
                    raise ValueError(label + " unexpected ambush result")
                if not last and ambush[2 * attempt + 1] != f"RETRY ambush {job} failed={attempt + 1} saved=2":
                    raise ValueError(label + " ambush retry progress")
            ambush.clear()
            picks = {66379: 0, 66055: 0, 66463: int(order[0] != "a")}
            picks.update(dict.fromkeys((66414, 66054, 66511, 66056, 66514), "agm".index(order[0])))
            picks.update(dict.fromkeys((66420, 66423, 66426), i % 4))
            picks.update(dict.fromkeys((66476, 66489, 66491, 66492, 66495, 66516),
                                       dict(agm=1, amg=2, gam=3).get(order, 0)))
            if saved != [f"PASS saved report {q} choice={picks.get(q, -1)}" for q in QUESTS + FORT_FIRST + branch_quests(order) + FORT_AFTER]:
                raise ValueError(label + " saved reward order or choice")
            allies = "ARC,CNJ,LNC" if job == "MRD" else "ARC,CNJ,GLA"
            if party != [f"IC11 actual party {job} {allies}", f"IC20003 actual party {job} {allies}"]:
                raise ValueError(label + " Stone Vigil or Garuda party mismatch")
            if ice != [f"PASS forest 132/114 grounded=97 site={site} credit=1"
                       for site in (4298917, 4298919, 4298921)]:
                raise ValueError(label + " ice placements changed; recheck territory 155")
            rows.append(label)
            saved, party, ice = [], [], []
    if indices or saved or party or ice or ambush:
        raise ValueError("Missing or trailing evidence")
    attempts = re.findall(r"^QB58 (\w+) field=(\w+) .* attempt=(\d+) .* issues=(\d+)$", text, re.M)
    wins = Counter(job for job, result, _, _ in attempts if result == "won")
    if wins != {"MRD": 6, "ACN": 6} or any(issues != "0" for *_, issues in attempts):
        raise ValueError("Incomplete QB58 victories or encounter issues")
    return dict(routes=len(rows), saved_rewards=len(rows) * (len(QUESTS)+len(FORT_FIRST)+len(BRANCH)+len(FORT_AFTER)),
                level_assists=Counter(re.findall(r"^ASSIST level job=\w+ quest=(\d+) ", text, re.M)),
                qb45_retries=text.count("RETRY ambush "), qb86_retries=text.count("RETRY campfire "), qb61_retries=text.count("RETRY dragon "),
                qb62_retries=text.count("RETRY rescue62 "), qb63_retries=text.count("RETRY fort63 "),
                qb64_retries=text.count("RETRY fort64 "), qb65_retries=text.count("RETRY fort65 "),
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
                   "\nQB61 ACN field=won", "4001014/1455/1680", "tools=2 surveys=2", "\nQB45 MRD field=won", "\nQB86 MRD field=won waves=6/6 dead=22/22", "saved=4 handover=1", "row=4300668", "PASS saved report 69406", "PASS saved report 66511", "IC20003 actual party MRD", "\nIC20003 isolated party defeat 4246177/239/1644", "PASS Wind58 MRD", "PASS saved report 66514",
                   "PASS saved report 66516", "PASS saved report 66517", "PASS footprints MRD", "row=4301775",
                   "row=4301776", "row=4301778", "PASS saved report 66518", "PASS cave MRD",
                   "\nQB62 MRD field=won", "PASS saved report 66519", "PASS saved report 66520", "row=4301983",
                   "PASS saved report 66522", "row=4300120", "PASS saved report 66537", "row=4300144",
                   "PASS saved report 66538", "PASS forest 62/1811", "PASS saved report 69407", "PASS fort ACN",
                   "\nQB63 MRD field=won", "PASS saved report 66540", "\nQB64 ACN field=won",
                   "PASS saved report 66541", "\nQB65 MRD field=won", "PASS saved report 66057",
                   "PASS saved report 66058", "PASS council ACN", "restored=1"):
        try:
            verify(text.replace(marker, "incorrect", 1))
        except ValueError:
            continue
        raise SystemExit("Mutation escaped detection: " + marker)
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
