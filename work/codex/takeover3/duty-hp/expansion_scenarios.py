"""Offline HP scenarios only. No host export, downloads or character data."""
from fractions import Fraction
from statistics import median

from check_references import DATA, read
import hp_grid

# Distinct (pre-squish, current) numerical pairs for matching hunt marks.
# hp_grid.SOURCE, old and current tables. Ignore missing cells and '21.048'.
PAIRS = {
    50: (
        (22335, 19055), (22446, 19158), (22779, 19443), (23335, 19909), (24113, 20582),
        (24307, 20737), (24418, 20841), (25224, 21540), (25335, 21618), (25668, 21902),
        (25835, 22058), (26502, 22627), (27224, 23249), (28613, 24440), (29030, 24776),
        (30002, 25605), (275022, 234899), (277244, 236815), (277800, 237281), (280578, 239663),
        (283356, 242019), (286134, 244401), (291690, 249139), (297246, 253903), (300024, 256259),
        (305580, 261022), (308913, 263870), (311136, 265760), (327804, 280000), (344472, 294239),
        (1959517, 1673788), (1993770, 1703070), (2015994, 1722047), (2066359, 1765076), (2076443, 1773672),
        (2132920, 1821931), (2161117, 1846008),
    ),
    60: (
        (49600, 32650), (53600, 35306), (55840, 36745), (56320, 37077), (56480, 37188),
        (57280, 37741), (57440, 37852), (58880, 38738), (909600, 586493), (916800, 591141),
        (933600, 601988), (937920, 604755), (948000, 611285), (950400, 612835), (964320, 621800),
        (964800, 622132), (979200, 631429), (990240, 638512), (991200, 639177), (4439520, 2862848),
        (4474880, 2885648), (4498560, 2900922), (4581120, 2954159),
    ),
    70: (
        (250750, 93150), (8471855, 3153913), (21178492, 7884447), (23533185, 8761093),
    ),
    80: (
        (562400, 162210), (577200, 166479), (592000, 170748), (35369040, 10226524), (95939520, 27740146),
        (108999040, 31516238),
    ),
}
# Old grids are hypotheses, not measurements. Keep even the 70 outlier.
OLD = {50: 2778, 60: 16000, 70: 57250, 80: 148000}
# CFC: (level, territory, expansion, (name ID, base ID, published body HP)...).
# See expansion-scenarios.md for the separate, version-uncertain duty sources.
CASES = {
    59: (50, 292, None, ((1185, 209, 321831),)),
    60: (50, 293, None, ((1801, 247, 386308),)),
    61: (50, 294, None, ((1644, 242, 250020),)),
    182: (60, 1113, 'hw', ((5265, 6043, 320000), (5269, 6047, 544000), (5272, 6050, 864000))),
    279: (70, 1172, 'sb', ((6907, 8107, 1381442), (6908, 8108, 1006455), (6910, 8110, 2229315))),
    652: (80, 838, 'shb', ((8201, 10166, 4321600), (8202, 10168, 1480000), (8210, 10177, 6423200))),
}


def ratio(pairs):
    return median(Fraction(hp_grid.positive(new), hp_grid.positive(old)) for old, new in set(pairs))


def transfer(hp, level, base):
    p = hp_grid.percent(OLD[level], hp)
    if p is None or hp_grid.percent(base, hp) is not None:
        raise ValueError('review historical reading')
    scaled = int(hp * ratio(PAIRS[level]) + Fraction(1, 2))
    same_p = base * p // 100
    return scaled, same_p, (scaled + same_p + 1) // 2


def identities(cfc, expansion):
    if expansion:
        d = read(DATA / 'duties' / f'e27-{expansion}' / f'cfc-{cfc}.json')
        party = d['party']['total'], d['party']['parties']
        boss = d['boss']
        keys = [(r['bnpcNameId'], r['bnpcBase']) for r in (*boss['midBosses'], boss['finalBody'])]
    else:
        d = read(DATA / 'duties' / f'cfc-{cfc}.json')['duty']
        party = d['totalPlayers'], d['parties']
        doc = read(DATA / 'encounters/e28-arr-d4' / f'{cfc}.json')
        if (doc['duty']['cfc'], doc['duty']['territoryType']) != (cfc, d['territoryType']):
            raise ValueError('foreign encounter')
        keys = [(b['bnpcNameId'], x['bnpcBase']) for b in doc['bosses'] for x in b['creditBases']]
    return d, party, keys


def scenarios():
    grids = hp_grid.marks()
    for cfc, (level, zone, expansion, actors) in CASES.items():
        d, party, keys = identities(cfc, expansion)
        expected = ('dungeon', (4, 1)) if expansion else ('trial', (8, 1))
        if ((d['cfc'], d['territoryType'], d['levelRequired'], d['levelSync']) != (cfc, zone, level, level)
                or (d['dutyClass'], party) != expected or keys != [(n, b) for n, b, _ in actors]):
            raise ValueError(f'review duty or actor mapping {cfc}')
        for name, body, hp in actors:
            yield (cfc, name, body, hp, *transfer(hp, level, grids[level][0]))


def titan_control():
    """Only compare after estimation. Do not use this candidate to fit other trials."""
    doc = read(DATA / 'encounters/e28-arr-d4/60.json')
    boss, = doc['bosses']
    body, = boss['creditBases']
    evidence = boss['hp']['observedMaxHp']
    if (doc['duty']['cfc'], doc['duty']['territoryType'], boss['bnpcNameId'],
            body['bnpcBase'], evidence['evidence']) != (60, 293, 1801, 247, 'INFERRED'):
        raise ValueError('review Titan control')
    return hp_grid.positive(evidence['value'])


if __name__ == '__main__':
    print('Offline only. CFC, name ID, base, published HP, ratio, same percent, midpoint')
    for row in scenarios():
        print(*row)
    print('Titan global 2024 inferred entry HP (held out):', titan_control())
