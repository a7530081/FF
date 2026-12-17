"""Read-only scenarios for the four separate second-boss opponents, CFC 1028."""
from statistics import median

import hp_grid as grid
from check_references import DATA, read

# Published numbers converted to HP. Date of comment, not a recorded session.
# Source, assumed rounding unit, healer, tank, each damage dealer.
REPORTS = (
    ("2025-08-09", "https://www.reddit.com/r/ffxiv/comments/1ml9cb2",
     10_000, 1_970_000, 2_580_000, 3_410_000),
    ("2025-09-03", "https://www.reddit.com/r/ffxivdiscussion/comments/1n7pxrx",
     100_000, 2_000_000, 2_500_000, 3_300_000),
    ("2026-10-08", "https://umadori-ff14.com/archives/63534199.html",
     100_000, 1_900_000, 2_400_000, 3_200_000),
)
OPPONENTS = {"healer": ("Bloody",), "tank": ("Pale",), "damage": ("Ravenous", "Pestilent")}


def band(base, hp, unit):
    """Inclusive integer HP bounds, assuming half-up rounding. Never a confidence interval."""
    for value in (base, hp, unit):
        grid.positive(value)
    if hp % unit or unit % 2:
        raise ValueError("expected a multiple of an even rounding unit")
    lo, hi = hp - unit // 2, hp + unit // 2 - 1
    first, last = (100 * lo + base - 1) // base, (100 * (hi + 1) - 1) // base
    return (lo, hi), (first, last) if first <= last else None


def report():
    duty = read(DATA / "duties/e27-dt/cfc-1028.json")
    if (duty["cfc"], duty["territoryType"], duty["dutyClass"], duty["levelRequired"],
            duty["levelSync"], duty["itemLevelRequired"], duty["itemLevelSync"],
            duty["party"]["total"], duty["party"]["parties"]) != (1028, 1292, "dungeon", 100, 100, 720, 0, 4, 1):
        raise ValueError("review the patch and party before reusing these scenarios")
    base = grid.marks()[100][0]
    rows = {}
    for index, (role, opponents) in enumerate(OPPONENTS.items(), start=3):
        samples = [row[index] for row in REPORTS]
        center = median(samples)
        rows[role] = dict(opponents=opponents, center=center, nearest=grid.nearest(base, center),
                          samples=samples, bounds=[band(base, row[index], row[2]) for row in REPORTS])
    return dict(cfc=1028, encounter=2, includes_hellmaker=False, base=base, roles=rows,
                total=sum(len(r["opponents"]) * r["center"] for r in rows.values()))


if __name__ == "__main__":
    import json
    print(json.dumps(report(), indent=2))
