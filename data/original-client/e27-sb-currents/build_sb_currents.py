"""E27 lane c5-sb-currents data builder (read-only on repo and sheets; writes only into --out). Python -I -B -X utf8.
Output: sb-currents.json = Stormblood (TerritoryType.ExVersion 2) AetherCurrent table from the local TC sheets plus quest facts from data/story.
No volatile repo state (served territories, defined quests) is written; check_sb_currents.py only prints that."""
import argparse, hashlib, json, os, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'work/codex/takeover3/sb-audit'))
from sb_profile import STATIC, OPT_IN, defaults, exd_path


def _root():
    if os.environ.get('REPO_ROOT'):
        return Path(os.environ['REPO_ROOT']).resolve()
    for p in Path(__file__).resolve().parents:
        if (p / 'tools' / 'store' / 'exdio.py').exists():
            return p
    raise SystemExit('repo root not found; set REPO_ROOT')


ROOT = _root()
sys.path.insert(0, str(ROOT / 'tools' / 'store'))
from exdio import Exh, load_page, read_col
EXD = exd_path()  # noqa: E402

BIT_BASE = 0x2B0000  # row 2818048 = bit 0 of PlayerSetup +0x99F (work/lane-flight/flight_packets.py PS_AETHER_CURRENTS; MEASURED-STATIC, exe)
HEADERS = ('TerritoryType', 'AetherCurrentCompFlgSet', 'AetherCurrent', 'EObj', 'EObjName', 'Level', 'Quest', 'PlaceName', 'TerritoryIntendedUse')


def scan(name, cols):
    h = Exh(name, EXD)
    for start, _ in h.pages:
        for key, _, _, _, body in load_page(name, start, root=EXD)[3]:
            yield key, [read_col(h, body, i) for i in cols]


def derive(root=ROOT):
    tt = dict(scan('TerritoryType', [29, 32, 5, 17, 9]))
    sets = dict(scan('AetherCurrentCompFlgSet', list(range(16))))
    cur = dict(scan('AetherCurrent', [0]))
    place = dict(scan('PlaceName', [0]))
    quest = dict(scan('Quest', [0]))
    use = dict(scan('TerritoryIntendedUse', [8, 11]))
    ename = dict(scan('EObjName', [0]))
    eobj = {k: v[0] for k, v in scan('EObj', [9])}
    in_set = {c for v in sets.values() for c in v[1:] if c}
    zones = []
    sb_zone = {}
    for group, (zone, *slots) in sorted(sets.items()):
        if any(slots) and tt[zone][0] == 2:
            sb_zone[zone] = group
    by_data = defaultdict(list)
    for o, d in eobj.items():
        if d in cur:
            by_data[d].append(o)
    cand = {o for v in by_data.values() for o in v}
    lv = defaultdict(list)
    for lid, (z, t, o, x, y, zz) in scan('Level', [9, 5, 6, 0, 1, 2]):
        if o in cand and z in sb_zone:
            lv[(z, o)].append((lid, t, [x, y, zz]))
    for zone, group in sb_zone.items():
        ver, back, pl, mount, iu = tt[zone]
        assert back == group and sets[group][0] == zone
        items = []
        for i, c in enumerate(sets[group][1:]):
            if not c:
                continue
            q = cur[c][0]
            r = {'slot': i, 'current': c, 'bit': c - BIT_BASE}
            if q:
                r.update(kind='quest', quest=q, questName=quest[q][0])
            else:
                assert len(by_data[c]) == 1, c
                o = by_data[c][0]
                assert len(lv[(zone, o)]) == 1, (c, o)
                lid, t, pt = lv[(zone, o)][0]
                assert t == 45
                r.update(kind='field', eobj=o, eobjName=ename[o][0], level=lid, levelType=t, position=pt)
            items.append(r)
        pillion, ret = use[iu]
        zones.append({'zone': zone, 'group': group, 'name': place[pl][0], 'placeName': pl, 'mountAllowed': bool(mount), 'intendedUse': iu,
                      'pillion': bool(pillion), 'canReturn': bool(ret), 'currents': items})
    # rows the sets do not list: NOT counted (an integrator must not spawn extra 風脈泉 from Level data)
    used = {c['current'] for z in zones for c in z['currents']}
    lo, hi = BIT_BASE, BIT_BASE + 448
    orphan_rows = sorted(c for c in cur if lo <= c < hi and c not in in_set)
    sbl = [{'eobj': o, 'data': eobj[o], 'zone': z, 'level': r[0]} for (z, o), rs in lv.items() for r in rs if eobj[o] not in used]
    nc = {'aetherCurrentRowsInNoSetAnyExpansion': len(orphan_rows), 'sbZoneLevelRowsForEObjWhoseDataIsNotASBSetCurrent': sorted(sbl, key=lambda r: (r['zone'], r['level']))}
    heads = {s: hashlib.sha256((EXD / (s + '.exh')).read_bytes()).hexdigest() for s in HEADERS}
    return zones, heads, nc


def story(qid, root=ROOT):
    p = Path(root) / 'data/story/quests/quests' / ('%d.json' % qid)
    return json.loads(p.read_text(encoding='utf8')) if p.exists() else None


def facts(c, root=ROOT):
    s = story(c['quest'], root)
    if s is None:
        return None
    return {'name': s['name'], 'expansionId': s['expansion']['id'], 'genreId': s['journal']['genreId'], 'genre': s['journal']['genre'],
            'inScenarioTree': bool(s['scenarioTree']), 'level': s['requirements']['classJobLevel'],
            'previous': [p['id'] for p in s['requirements']['previousQuests']], 'previousJoin': s['requirements']['previousQuestJoinMeaning'],
            'issuer': s['issuer'].get('name'), 'issuerTerritory': (s['issuer'].get('placement') or {}).get('territoryId')}


def build(root=ROOT):
    zones, heads, nc = derive(root)
    for z in zones:
        for c in z['currents']:
            if c['kind'] == 'quest':
                c['story'] = facts(c, root)
    return {'schema': 'e27-sb-currents/1', 'status': 'DATA ONLY - inert; nothing reads it until the integrator wires it',
            'rule': 'sheets only (MEASURED). Whether flight opens from all-currents, a milestone quest or an InitZone flag is OPEN; see STATUS.md',
            'bitBase': BIT_BASE, 'sheetHeaders': heads, 'zones': zones, 'notCounted': nc}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    d = build()
    (out / 'sb-currents.json').write_bytes((json.dumps(d, ensure_ascii=False, indent=1) + '\n').encode('utf8'))
    print('zones', len(d['zones']), 'quest', sum(c['kind'] == 'quest' for z in d['zones'] for c in z['currents']), 'field', sum(c['kind'] == 'field' for z in d['zones'] for c in z['currents']))
    print(json.dumps(d['notCounted'], ensure_ascii=False)[:600])


if __name__ == '__main__':
    main()
