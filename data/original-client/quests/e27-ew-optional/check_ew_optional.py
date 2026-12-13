"""E27 lane c5-ew-optional checker (read-only). Re-derives the id set and per-quest facts from the TC sheets and validates the lane data.
Usage: python -I -B -X utf8 check_ew_optional.py [--selftest]
Env: EWO_ROOT = repo root (default: four levels above this folder), EWO_DIR = data folder (default: this file's folder).
Exit 0 = no failures."""
import copy
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(os.environ.get('EWO_DIR') or Path(__file__).resolve().parent)
ROOT = Path(os.environ.get('EWO_ROOT') or Path(__file__).resolve().parents[4])
sys.path.insert(0, str(ROOT / 'tools' / 'story'))
import _msq_schema as sheets  # noqa: E402

EXD = ROOT.parent / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'
from e27_defaults import snapshot
SERVED, DEFAULT_NPCS = snapshot(ROOT)
TAKE = [0, 22, 28, 29, 30, 76, 79, 83, 84, 95, 100, 103, 105, 106, 107, 108, 202, 203, 204, 205, 206, 207]
# role quests (genres 219-224) are owned by c5-ew-jobs (WAVE5-SUMMARY 0.4); never defined here
NOT_TAKEN_OWNED = {67, 68, 69, 70, 71, 72, 191, 192, 219, 220, 221, 222, 223, 224}
ZONE = {130, 135, 138, 139, 140, 141, 142, 143, 144, 145}


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def derive():
    layout = load(ROOT / 'tools' / 'story' / 'tc-layout.json')['sheets']['Quest']
    assert hashlib.sha256(open(EXD / 'Quest.exh', 'rb').read()).hexdigest() == layout['headerSha256'], 'Quest.exh hash differs from tc-layout.json'
    physical = {(k, o): n for n, k, o, _ in sheets.named_columns(EXD, 'Quest', None)[1]}
    col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
    quest = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(EXD, 'Quest', want=set(col)).items()}
    tree = sheets.read(EXD, 'ScenarioTree', want={'Column0'})
    enpc = sheets.read(EXD, 'ENpcResident', want={'Column0'})
    genre = sheets.read(EXD, 'JournalGenre', want={'Column3'})
    ids = sorted(i for i, q in quest.items() if q['Expansion'] == 4 and q['Name'] and i not in tree and q['JournalGenre'] in TAKE)
    return quest, enpc, genre, ids


def npc_keys(t, cache={}):
    if t not in cache:
        p = ROOT / 'data' / 'original-client' / 'npcs' / ('%d.json' % t)
        cache[t] = None if t not in DEFAULT_NPCS else {(n['enpcBaseId'], n['instanceId']) for n in load(p).get('npcs', [])}
    return cache[t]


def check_all(reg, defs, quest, enpc, genre, ids, scene_map, fails):
    def chk(ok, msg):
        if not ok:
            fails.append(msg)
    chk(reg['enabled'] is False and reg['live'] is False, 'register must be inert (enabled/live false)')
    chk(set(reg['servedCapabilities']) == SERVED, 'servedCapabilities differ from the host set')
    chk(reg['takeGenres'] == TAKE, 'takeGenres differ')
    chk(sorted(defs) == ids, 'definition id set differs from the sheet-derived set (%d vs %d)' % (len(defs), len(ids)))
    chk(reg['count'] == len(ids), 'register count')
    chk(not [q for q, d in defs.items() if d['genreId'] in NOT_TAKEN_OWNED], 'a definition belongs to a genre owned by another lane (beast tribes / job lanes / c5-ew-jobs)')
    regs = {r['questId'] for r in reg['register']}
    notreg = {r['questId'] for r in reg['notRegistered']}
    chk(not (regs & notreg) and regs | notreg == set(ids), 'register + notRegistered must partition the ids')
    for qid, d in sorted(defs.items()):
        q = quest.get(qid)
        if q is None:
            fails.append('%d not in Quest sheet' % qid)
            continue
        e = d['e27ewo']
        chk(d['name'] == q['Name'], '%d name %r != sheet %r' % (qid, d['name'], q['Name']))
        chk(d['level'] == q['ClassJobLevel.0'], '%d level differs' % qid)
        chk(d['genreId'] == q['JournalGenre'] and d['genre'] == genre[q['JournalGenre']]['Column3'], '%d genre differs' % qid)
        prev = [q['PreviousQuest.%d' % j] for j in range(3) if q['PreviousQuest.%d' % j]]
        chk(d['requirements']['previous'] == prev, '%d previous differs' % qid)
        chk(d['enabled'] is False and d['clientEvidenceComplete'] is False, '%d definition must be inert' % qid)
        for who in ('issuer', 'receiver'):
            x = d[who]
            if x['kind'] == 'ENpcResident':
                chk(x['name'] == enpc[x['id']]['Column0'], '%d %s name %r != ENpcResident %d' % (qid, who, x['name'], x['id']))
        chk(set(e['closedCapabilities']) == set(d['capabilities']) - SERVED, '%d closedCapabilities inconsistent' % qid)
        chk(e['registrable'] == (not e['blockers']) and e['registrable'] == (e['decision'] == '接'), '%d registrable/blockers/decision inconsistent' % qid)
        chk((qid in regs) == e['registrable'], '%d register membership differs from registrable' % qid)
        for t in e['territories']:
            has = npc_keys(t) is not None
            chk((t in e['unservedTerritories']) == (not has), '%d territory %d served claim differs from default placement visibility' % (qid, t))
        m = scene_map[str(qid)]
        chk(d['sceneDispatch']['complete'] == m['complete'] and d['sceneDispatch']['basis'] == m['basis'], '%d scene-dispatch facts differ from scene-map.json' % qid)
        if e['registrable']:
            chk(not e['closedCapabilities'] and not e['unservedTerritories'] and not d['questBattles'] and not d['instances'], '%d registered with a closed capability, QB or duty' % qid)
            chk(m['complete'] and m['basis'] != 'inferred-order', '%d registered without a determined scene dispatch' % qid)
            for s in d['steps']:
                chk(s['type'] in ('accept', 'talk', 'report'), '%d registered with step type %s' % (qid, s['type']))
                for t in s['targetEnpc']:
                    for pl in t['placements']:
                        chk(pl['exactInstance'] and (t['enpcBaseId'], pl['levelRow']) in (npc_keys(pl['territoryId']) or set()), '%d NPC %s not an exact instance in the NPC data' % (qid, t['name']))
        else:
            chk(e['blockers'] or e['unservedTerritories'], '%d not registrable but lists no blocker' % qid)
    pl = ROOT / 'data' / 'original-client' / 'quests' / 'playable.json'
    if pl.is_file():
        have = {q['questId'] for q in load(pl)['quests']}
        chk(not (have & set(ids)), 'quests already in playable.json: %s' % sorted(have & set(ids)))
    for t in reg['territories']:
        chk(isinstance(t['bg'], str) and t['placeName'], 'territory %s lacks TerritoryType bg/PlaceName' % t['id'])
    zs = reg['zoneSideSummary']
    chk(not (set(zs['registrable']) & set(ids)) and all(quest[i]['JournalGenre'] in ZONE and quest[i]['Expansion'] == 4 for i in zs['registrable'] + zs['territoryOnlyBlocked']), 'zoneSideSummary ids outside zone genres')
    allz = [i for i, q in quest.items() if q['Expansion'] == 4 and q['Name'] and q['JournalGenre'] in ZONE and i not in ids]
    chk(zs['count'] == len(allz) and zs['count'] >= len(zs['registrable']), 'zoneSideSummary count differs from the sheet')


def main():
    quest, enpc, genre, ids = derive()
    reg = load(HERE / 'register.json')
    defs = {int(p.stem): load(p) for p in HERE.glob('[0-9]*.json')}
    scene_map = load(ROOT / 'data' / 'story' / 'quests' / 'scene-map.json')['quests']
    fails = []
    check_all(reg, defs, quest, enpc, genre, ids, scene_map, fails)
    npass = 0
    if '--selftest' in sys.argv:
        first = sorted(defs)[0]
        reg_id = reg['register'][0]['questId'] if reg['register'] else None
        blocked = next(i for i in sorted(defs) if not defs[i]['e27ewo']['registrable'])

        def planted(mut, needle):
            nonlocal npass
            r2, d2 = copy.deepcopy(reg), copy.deepcopy(defs)
            mut(r2, d2)
            f = []
            check_all(r2, d2, quest, enpc, genre, ids, scene_map, f)
            if any(needle in x for x in f):
                npass += 1
            else:
                fails.append('selftest: mistake not caught: ' + needle)
        planted(lambda r, d: d[first].__setitem__('name', 'X'), 'name')
        planted(lambda r, d: d[first].__setitem__('level', 1), 'level differs')
        planted(lambda r, d: d[first].__setitem__('genreId', 1), 'genre differs')
        planted(lambda r, d: r.__setitem__('enabled', True), 'inert')
        planted(lambda r, d: d[first].__setitem__('enabled', True), 'definition must be inert')
        planted(lambda r, d: d.pop(first), 'id set differs')
        planted(lambda r, d: r['register'].append(dict(questId=blocked)), 'partition')
        planted(lambda r, d: d[blocked]['e27ewo'].__setitem__('decision', '接'), 'inconsistent')
        planted(lambda r, d: d[reg_id]['issuer'].__setitem__('name', 'X'), 'issuer name')
        planted(lambda r, d: d[reg_id]['e27ewo'].__setitem__('closedCapabilities', ['emote']), 'closedCapabilities inconsistent')
        planted(lambda r, d: d[reg_id]['sceneDispatch'].__setitem__('complete', False), 'scene-dispatch facts')
        planted(lambda r, d: d[reg_id]['e27ewo'].__setitem__('unservedTerritories', [d[reg_id]['e27ewo']['territories'][0]]), 'served claim')
    print('check_ew_optional: %d failures%s' % (len(fails), (', %d selftests caught' % npass) if npass else ''))
    for f in fails:
        print('  FAIL', f)
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
