"""E27 lane c5-ew-currents builder: Endwalker (TerritoryType.ExVersion 4) aether currents from LOCAL TC sheets only.
Read-only on repo and sheets; python -I -B -X utf8 build_ew_currents.py [--out DIR]   (default: stage/data/original-client/e27-ew-currents)
Same derivation as lane c5-shb-currents (ExVersion 3), c5-sb-currents (2) and c5-hw-currents (1) so that the three expansions share one schema.
Codex flight-currents/native.json is compared (clue only), never a value source."""
import argparse, hashlib, json, re, sys
from collections import defaultdict
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / 'tools' / 'store'))
from exdio import EXD, Exh, load_page, read_col  # noqa: E402
EXV = 4
BIT_BASE = 0x2B0000  # AetherCurrent row 2818048 = bit 0 (docs/original-client-play.md flight section; flight_packets PS_AETHER_CURRENTS, MEASURED-STATIC)

def scan(name, cols):
    h = Exh(name)
    for start, _ in h.pages:
        for key, _o, _s, _sub, body in load_page(name, start)[3]:
            yield key, [read_col(h, body, i) for i in cols]

def sha(n):
    return hashlib.sha256((Path(EXD) / (n + '.exh')).read_bytes()).hexdigest()

def lane_mentions(ids):
    """text search of the other lanes for quest ids (INFERRED ownership: mention is not definition)."""
    pat = re.compile(r'(?<![\d.])(%s)(?![\d])' % '|'.join(str(i) for i in sorted(ids)))
    out = defaultdict(lambda: defaultdict(set))
    lanes = HERE.parent
    for p in lanes.rglob('*'):
        if not p.is_file() or HERE in p.parents or p.suffix.lower() not in ('.md', '.patch', '.json', '.py', '.txt', '.cs'):
            continue
        if p.stat().st_size > 6_000_000:
            continue
        lane = p.relative_to(lanes).parts[0]
        try:
            t = p.read_text(encoding='utf8', errors='ignore')
        except OSError:
            continue
        for m in pat.finditer(t):
            out[int(m.group(1))][lane].add('patch' if p.suffix == '.patch' else 'text')
    return out

def build():
    tt = dict(scan('TerritoryType', [29, 32, 5, 17, 9]))
    sets = dict(scan('AetherCurrentCompFlgSet', list(range(16))))
    cur = {k: v[0] for k, v in scan('AetherCurrent', [0])}
    place = {k: v[0] for k, v in scan('PlaceName', [0])}
    quest = {k: v[0] for k, v in scan('Quest', [0])}
    use = dict(scan('TerritoryIntendedUse', [8, 11]))
    wanted = {g: v for g, v in sets.items() if v[0] and any(v[1:]) and tt[v[0]][0] == EXV}
    allc = {c for v in wanted.values() for c in v[1:] if c}
    eobj = defaultdict(list)
    for o, (d,) in scan('EObj', [9]):
        if d in allc:
            eobj[d].append(o)
    objs = {o for v in eobj.values() for o in v}
    en = Exh('EObjName')
    ename = {k: read_col(en, b, 0) for k, _o, _s, _sub, b in load_page('EObjName', 2000000)[3] if k in objs}
    lv = defaultdict(list)
    for lid, (z, t, o, x, y, zz) in scan('Level', [9, 5, 6, 0, 1, 2]):
        if o in objs:
            lv[(z, o)].append((lid, t, [round(x, 3), round(y, 3), round(zz, 3)]))
    # flying gate of the mount (client sheet): MountFlyingCondition rows -> Quest
    mfc = {k: v[0] for k, v in scan('MountFlyingCondition', [0])}
    qids = {cur[c] for v in wanted.values() for c in v[1:] if c and cur[c]}
    men = lane_mentions(qids)
    chain = {q['id'] for q in json.loads((ROOT / 'data/story/msq/chain.json').read_text(encoding='utf8'))['quests']}
    defined = set()
    for f in ('definitions-e25c.json', 'definitions-e25d.json'):
        d = json.loads((ROOT / 'data/original-client/quests' / f).read_text(encoding='utf8'))['quests']
        defined |= {int(k) for k in d} if isinstance(d, dict) else {q['questId'] for q in d}
    cat = {t['territory'] for t in json.loads((ROOT / 'data/original-client/travel/territories.json').read_text(encoding='utf8'))['territories']}
    zones = []
    for g, (zone, *slots) in sorted(wanted.items()):
        ver, back, pl, mount, iu = tt[zone]
        assert back == g
        items = []
        for i, c in enumerate(slots):
            if not c:
                continue
            r = {'slot': i, 'current': c, 'bit': c - BIT_BASE}
            q = cur[c]
            if q:
                sp = ROOT / ('data/story/quests/quests/%d.json' % q)
                r.update(kind='quest', quest=q, questName=quest[q], decodedScript=sp.exists(), inMsqChain=q in chain,
                         inDefinitionsE25=q in defined,
                         laneMentions={l: sorted(v) for l, v in sorted(men.get(q, {}).items())})
            else:
                os_ = sorted(eobj[c]); assert len(os_) == 1, c
                o = os_[0]; assert len(lv[(zone, o)]) == 1, (c, o)
                lid, t, pt = lv[(zone, o)][0]
                assert t == 45
                r.update(kind='field', eobj=o, eobjName=ename.get(o), level=lid, levelType=t, position=pt)
            items.append(r)
        pillion, back_ok = use[iu]
        zones.append({'compFlgSet': g, 'territory': zone, 'name': place[pl], 'placeName': pl, 'mountAllowed': bool(mount),
                      'intendedUse': iu, 'pillion': bool(pillion), 'canReturn': bool(back_ok),
                      'questCurrents': sum(1 for x in items if x['kind'] == 'quest'),
                      'fieldCurrents': sum(1 for x in items if x['kind'] == 'field'),
                      'inTravelCatalog369': zone in cat, 'currents': items})
    # other territories whose back column (AetherCurrentCompFlgSet) points at these sets (mount/instance copies)
    extra = defaultdict(list)
    for k, v in tt.items():
        if v[1] in wanted and k != wanted[v[1]][0]:
            extra[v[1]].append(k)
    for z in zones:
        z['otherTerritoriesUsingSet'] = sorted(extra.get(z['compFlgSet'], []))
    heads = {s: sha(s) for s in ('TerritoryType', 'AetherCurrentCompFlgSet', 'AetherCurrent', 'EObj', 'EObjName', 'Level', 'Quest', 'PlaceName', 'TerritoryIntendedUse', 'MountFlyingCondition')}
    return {'schema': 'e27-ew-currents/1',
            'status': 'DATA ONLY - inert; nothing reads it until the integrator registers it (see STATUS.md)',
            'rule': 'MEASURED sheets only. Which condition unlocks flight (all quest currents + all field currents attuned in the zone, a milestone quest, or the InitZone flag) is OPEN for the original client; Codex proposes per-zone all-of.',
            'exVersion': EXV, 'bitBase': BIT_BASE, 'sheetHeaders': heads,
            'mountFlyingConditionQuestByRow': {str(k): v for k, v in sorted(mfc.items())},
            # FINAL fix (WAVE5-SUMMARY 0.4, c5-hw-currents H1): the sheet's only mount quest 66060 is a retired version
            # (WAVE3: never offered, successor 70058); the ARR set-19 current 2818308 names 70058. Proposal only, owner confirms.
            'mountGateProposal': {'sheetRowQuest': mfc[2], 'sheetRowQuestInMsqChain': mfc[2] in chain,
                                  'proposedQuest': cur[2818308], 'proposedQuestInMsqChain': cur[2818308] in chain,
                                  'proposedQuestName': quest[cur[2818308]], 'source': 'AetherCurrent 2818308 Quest (ARR set 19)',
                                  'label': 'INFERRED: use 70058 as the flying-mount gate instead of retired 66060 (same displayed name); OPEN for the client'},
            'zones': zones}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(HERE / 'stage/data/original-client/e27-ew-currents'))
    a = ap.parse_args()
    d = build()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / 'ew-currents.json').write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
    print({z['territory']: (z['name'], z['questCurrents'], z['fieldCurrents']) for z in d['zones']})

if __name__ == '__main__':
    main()
