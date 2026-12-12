"""Build hw-currents.json: Heavensward (3.x, TerritoryType.ExVersion 1) aether currents from the LOCAL TC sheets.
Read-only. python -I -B -X utf8 build_hw_currents.py [--write]   (REPO_ROOT env overrides the repo root)
Sheets: AetherCurrentCompFlgSet (set -> territory + 15 slots), AetherCurrent (row -> Quest), EObj.Data (-> AetherCurrent row),
Level (Object/Zone/XYZ), Quest (name/Expansion/Id), TerritoryType, PlaceName. Existing data compared: travel/flight.json.
Codex native.json is a CLUE: compared, never used as a value source."""
import json, os, re, sys, hashlib
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('REPO_ROOT') or HERE.parents[2])
sys.path.insert(0, str(ROOT / 'tools/store'))
from exdio import Exh, load_page, read_col, EXD

def scan(name, cols):
    h = Exh(name)
    for start, _ in h.pages:
        for key, _o, _s, _sub, body in load_page(name, start)[3]:
            yield key, [read_col(h, body, i) for i in cols]

def sha(name):
    return hashlib.sha256((Path(EXD) / (name + '.exh')).read_bytes()).hexdigest()

def qcols():
    h = Exh('Quest'); f = json.load(open(ROOT / 'tools/story/tc-layout.json', encoding='utf8'))['sheets']['Quest']
    assert sha('Quest') == f['headerSha256']
    idx = {k: next(i for i, c in enumerate(h.cols) if list(c) == f['fields'][k]) for k in ('Name', 'Id', 'Expansion', 'JournalGenre')}
    return idx

# MEASURED by text search of work/e27/lanes/x-hw-*/ on 2026-12-12 (patch/inventory/STATUS mention the id); 0 of the 20 side quests appear in any lane.
LANE_OF_MSQ = {67144: 'x-hw-1', 67153: 'x-hw-2', 67170: 'x-hw-2', 67196: 'x-hw-3', 67183: 'x-hw-3', 67204: 'x-hw-3',
               67200: 'x-hw-3', 67201: 'x-hw-3', 67202: 'x-hw-3', 67203: 'x-hw-3'}

def ownership(quests):
    chain = {q['id'] for q in json.load(open(ROOT / 'data/story/msq/chain.json', encoding='utf8'))['quests']}
    playable = json.dumps(json.load(open(ROOT / 'data/original-client/quests/playable.json', encoding='utf8')))
    out = []
    for q, (name, genre) in sorted(quests.items()):
        out.append({'quest': q, 'name': name, 'journalGenre': genre, 'inMsqChain': q in chain,
                    'decodedScript': (ROOT / ('data/story/quests/quests/%d.json' % q)).exists(),
                    'inPlayableJson': re.search(r'(?<!\d)%d(?!\d)' % q, playable) is not None,
                    'definedByLane': LANE_OF_MSQ.get(q), 'definedByAnyLane': q in LANE_OF_MSQ})
    return out

def qname(q, qi):
    h = Exh('Quest')
    for start, _ in h.pages:
        for key, _o, _s, _sub, body in load_page('Quest', start)[3]:
            if key == q: return {'quest': q, 'name': read_col(h, body, qi['Name']), 'expansion': read_col(h, body, qi['Expansion'])}

def arr_group19(comp, cur, terr, qi):
    c = comp[19][1]
    h = Exh('MountFlyingCondition')
    mfc = {key: read_col(h, body, 0) for key, _o, _s, _sub, body in load_page('MountFlyingCondition', 0)[3]}
    back = sorted(k for k, v in terr.items() if v[1] == 19)
    return {'compFlgSet': 19, 'representativeTerritory': comp[19][0], 'currents': [c], 'currentQuest': cur[c],
            'currentQuestInfo': qname(cur[c], qi), 'territoriesWithBackColumn19': back,
            'mountFlyingConditionQuestByRow': mfc, 'mountFlyingConditionRow2Quest': mfc.get(2), 'mountQuestInfo': qname(mfc.get(2), qi),
            'note': 'zone gate (AetherCurrent quest) and mount gate (MountFlyingCondition row 2) are DIFFERENT quest ids with the same displayed name'}

def build():
    comp = dict(scan('AetherCurrentCompFlgSet', list(range(16))))        # set -> [territory, slot1..15]
    cur = {k: v[0] for k, v in scan('AetherCurrent', [0])}              # current -> quest
    terr = {k: v for k, v in scan('TerritoryType', [29, 32, 5])}         # ex, back(set), placename
    place = {k: v[0] for k, v in scan('PlaceName', [0])}
    qi = qcols()
    wanted = [k for k, v in comp.items() if v[0] and terr[v[0]][0] == 1]
    allcur = {c for k in wanted for c in comp[k][1:] if c}
    eobj = {}
    for k, (d,) in scan('EObj', [9]):
        if d in allcur: eobj.setdefault(d, []).append(k)
    objids = {o for v in eobj.values() for o in v}
    he = Exh('EObj'); en = Exh('EObjName')
    eraw = {k: [read_col(he, b, i) for i in (8, 10, 11)] for k, _o, _s, _sub, b in load_page('EObj', 2000000)[3] if k in objids}
    ename = {k: read_col(en, b, 0) for k, _o, _s, _sub, b in load_page('EObjName', 2000000)[3] if k in objids}
    lv = {}
    lvall = {}
    for k, (z, kind, obj, x, y, zz) in scan('Level', [9, 5, 6, 0, 1, 2]):
        if obj in objids: lvall[obj] = lvall.get(obj, 0) + 1
        if obj in objids: lv.setdefault((z, obj), []).append({'levelRow': k, 'type': kind, 'x': round(x, 1), 'y': round(y, 1), 'z': round(zz, 1)})
    qrows = {}
    need = {q for q in cur.values() if q and q != 65536}
    names = {}
    h = Exh('Quest')
    for start, _ in h.pages:
        for key, _o, _s, _sub, body in load_page('Quest', start)[3]:
            if key in need:
                names[key] = {'name': read_col(h, body, qi['Name']), 'expansion': read_col(h, body, qi['Expansion']), 'genre': read_col(h, body, qi['JournalGenre'])}
    zones = []
    for g in sorted(wanted):
        z = comp[g][0]
        slots = []
        for i, c in enumerate(comp[g][1:]):
            if not c: continue
            q = cur[c]
            s = {'slot': i, 'current': c, 'kind': 'quest' if q else 'field'}
            if q:
                s['quest'] = q; s.update({'questName': names[q]['name'], 'questExpansion': names[q]['expansion'], 'questGenre': names[q]['genre']})
            else:
                objs = eobj.get(c, [])
                s['eobj'] = sorted(objs)
                s['eobjName'] = sorted({ename.get(o) for o in objs})
                s['eobjCols8_10_11'] = [eraw[o] for o in sorted(objs)]
                s['levelRowsAnyZone'] = [lvall.get(o, 0) for o in sorted(objs)]
                s['placements'] = [dict(eobj=o, **p) for o in sorted(objs) for p in lv.get((z, o), [])]
            slots.append(s)
        zones.append({'compFlgSet': g, 'territory': z, 'name': place[terr[z][2]], 'placeNameRow': terr[z][2], 'exVersion': terr[z][0],
                      'questCurrents': sum(1 for s in slots if s['kind'] == 'quest'), 'fieldCurrents': sum(1 for s in slots if s['kind'] == 'field'), 'slots': slots})
    qown = ownership({s['quest']: (s['questName'], s['questGenre']) for z in zones for s in z['slots'] if s['kind'] == 'quest'})
    arr = arr_group19(comp, cur, terr, qi)
    return {'schema': 'e27-hw-currents/1', 'status': 'DATA ONLY - inert; nothing reads it until the integrator wires it',
            'source': {k: sha(k) for k in ('AetherCurrentCompFlgSet', 'AetherCurrent', 'EObj', 'Level', 'Quest', 'TerritoryType', 'PlaceName')},
            'rule': 'MEASURED sheets only. Whether the client/server unlock flight from (a) all quest currents complete + all field currents attuned, (b) a milestone quest or (c) InitZone flag is OPEN (see STATUS.md).',
            'arrGroup19': arr, 'questOwnership': qown, 'zones': zones}

if __name__ == '__main__':
    t = build()
    if '--write' in sys.argv:
        (HERE / 'hw-currents.json').write_text(json.dumps(t, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
    print(json.dumps({z['territory']: (z['name'], z['questCurrents'], z['fieldCurrents']) for z in t['zones']}, ensure_ascii=False))
