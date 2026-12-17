"""Test multiplication and truncation separately from prediction. No game I/O.

Each level has three unique hunting-mark HP inputs (the minimum published
value at each of B/A/S), then controls from the same page. The split was
chosen after reading the table. A matching grid never identifies the coefficient,
the duty, the expansion or the health of another actor.
"""
from functools import lru_cache

from check_references import DATA, PROFILE, SPAWNS, read

SOURCE = "https://wikiwiki.jp/ff14n/%E3%83%A2%E3%83%96%E3%83%8F%E3%83%B3%E3%83%88#mob_HP"
# Numeric observations only. Published current table, excluding its explicitly
# historical section, placeholders, malformed thousands separator and SS in fit.
# Holdout controls use three per tier where possible; all 63 distinct numeric
# non-training values were checked at review time without copying the full list.
MARKS = {
    50: ((19055, 234899, 1673788), (19158, 265760, 1703070)),
    60: ((32650, 586493, 2862848), (38738, 639177, 2954159)),
    70: ((93150, 3153913, 7884447), (8761093,)),
    80: ((162210, 10226524, 27740146), (166479, 170748, 7158183, 31516238)),
    90: ((321780, 11048472, 29830736), (7733792, 34029100)),
    100: ((992341, 32956266, 87885259), (10985422, 96933074)),
}
# Additional controls, grouped by the last URL component. Pair = table row
# identifier, HP. Mixed ranks and publication periods, one check per distinct HP.
# Exclude all HP used for the original hypothesis and known overlaps with MARKS.
PAGES = "https://finalfantasy.fandom.com/wiki/Final_Fantasy_XIV_enemies/"
CONTROLS = {
    'Forgekin': ((2020, 54602), (2018, 13980), (2017, 11262), (2037, 1035), (2031, 19080),
                 (2249, 24077), (1884, 81631), (1972, 64725), (2362, 3546), (1973, 776),
                 (2256, 258), (3097, 150000), (2248, 9628), (2254, 24207), (2019, 12271),
                 (1879, 12037), (2255, 27236), (1974, 244919),),
    'Ashkin': ((2414, 7945), (2349, 4737), (2306, 5536), (2301, 7948), (2288, 1579),
                 (2338, 7542), (1704, 129), (2342, 8748),),
    'Spoken': ((2287, 71171), (3214, 1861491),),
    'Chimeras': ((2026, 9786),),
    'Disciples_of_Magic': ((1871, 4011), (1496, 2728), (1489, 24802), (1955, 1294),),
    'Beastkin': ((3221, 1894241), (1052, 51262), (1878, 8025),),
    'Dragons': ((3326, 7016), (2021, 448518), (3224, 1870112), (3330, 696156), (2023, 17682),),
}


def positive(value):
    if type(value) is not int or value < 1:
        raise ValueError("integer > 0 required")
    return value


def percent(base, hp):
    """Return the smallest integer p for which floor(base*p/100)==hp, or None."""
    positive(hp)
    positive(base)
    p = (100 * hp + base - 1) // base
    return p if base * p // 100 == hp else None


def nearest(base, target):
    """Nearest scenario on an assumed grid, ties go down. Not for observed HP."""
    positive(base)
    if isinstance(target, bool) or not 1 <= target < 2**31:
        raise ValueError("bad target")
    p = max(1, int(100 * target // base))
    return min((base * p // 100, base * (p + 1) // 100), key=lambda x: abs(x - target))


@lru_cache(None)
def candidates(training):
    if len(training) < 3 or len(set(training)) != len(training):
        raise ValueError("expected distinct measurements")
    values = tuple(positive(n) * 100 for n in training)
    # Use the smallest percent yielding HP or higher; accept only exact matches.
    return tuple(b for b in range(1000, min(training) + 1)
                 if all(b * ((n + b - 1) // b) < n + 100 for n in values))


def marks():
    result = {}
    for lv, (training, check) in MARKS.items():
        fits = candidates(training)
        if not fits or not check or set(training).intersection(check):
            raise ValueError(f'invalid or mixed controls for {lv}')
        base = max(fits)
        result[lv] = (base, len(fits), sum(percent(base, x) is not None for x in check), len(check))
    return result


def contrast(base):
    controls = [h for rows in CONTROLS.values() for _, h in rows]
    if len(set(controls)) != len(controls):
        raise ValueError('duplicate controls')
    return {b: sum(percent(b, h) is not None for h in controls)
            for b in (base-1, base, base+1)}


def local():
    """Unique raw values, not weighted by how often an actor is placed."""
    base = {row['level']: row['baseObserved'] for row in read(DATA / 'monster-hp-v3.json')['maxHpByLevel']}
    profile = read(PROFILE)
    sets = {}
    for key in ('rows', 'historicalRows'):
        for row in profile[key]:
            if not row.get('estimated'):
                sets.setdefault((row['level'], key), set()).add(row['hp'])
    doc = read(SPAWNS / '1036.json')
    levels = {str(p['instanceId']): p['level'] for g in doc['ambient'] for p in g['points']}
    for instance, hp in read(SPAWNS / '1036.hp.json')['hp'].items():
        sets.setdefault((levels[instance], 'layout'), set()).add(hp)
    for zone in read(SPAWNS / 'duty-hp-cohorts.json')['zones']:
        for row in zone['groups']:
            if row['method'] == 'mapped' and row['level'] == 50:
                sets.setdefault((50, 'mapped'), set()).add(row['hp'])
    return {(lv, key): (base[lv], len(values), sorted(h for h in values if percent(base[lv], h) is None))
            for (lv, key), values in sorted(sets.items())}


if __name__ == '__main__':
    print('Level: grid, solutions, controls fitting, controls tested', marks())
    print('Mixed 50 controls, counts fitting', contrast(marks()[50][0]))
    print('Level/source: base, count, outside grid', local())
