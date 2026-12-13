"""E27 lane gap-order-4: read-only checker. Exit 0 = no issue.

Usage:  python -I -B -X utf8 check_gap_order_4.py [repo_root [lane_folder]] [--no-sheet]

Checks every quest file of the lane against the local data, never against the lane's own claims:
  1. names: quest name == definitions-e25d == decoded script (TC text sheet); every ENpc named in a change == its ENpcResident sheet row
     (the sheet is read from the read-only install tables; --no-sheet or a missing install skips only that comparison and says so)
  2. every cited scene exists in the decoded script; e27gap4.checks (speaker keys, 'only' key lists, quest battle scenes, empty scenes,
     identical scenes) are re-verified against data/story/scenes/<id>.json
  3. 'join' bindings: a speaker key of the scene resolves (speakers table) to the actor's name
  4. the only differences from definitions-e25d / the shared scene map are the documented changes
  5. scene descriptors equal the port of the shared scene_doc rules; ascending-order invariants (per actor over sequences; per ACTOR define index inside one sequence)
  6. gates / readiness recomputed from the map equal the files; register.json is inert (enabled false, quests empty) and complete for the 29 selected quests
"""
import copy
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
NO_SHEET = '--no-sheet' in sys.argv
ROOT = os.path.abspath(ARGS[0]) if ARGS else os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
LANE_DIR = os.path.abspath(ARGS[1]) if len(ARGS) > 1 else HERE
QDIR = os.path.join(ROOT, 'data', 'original-client', 'quests')
LUA = os.path.join(ROOT, 'data', 'story', 'scenes')
TABLES = 'D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd'

spec = importlib.util.spec_from_file_location('build_gap_order_4', os.path.join(HERE, 'build_gap_order_4.py'))
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

issues, notes = [], []


def bad(msg):
    issues.append(msg)


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def sheet_names(ids, sheet='ENpcResident'):
    if NO_SHEET or not os.path.isdir(TABLES):
        notes.append('%s sheet not read (%s)' % (sheet, '--no-sheet' if NO_SHEET else 'install tables not found'))
        return None
    try:
        sys.path.insert(0, os.path.join(ROOT, 'tools', 'job_audit'))
        from local_excel import read_sheet
        from pathlib import Path
        r = read_sheet(Path(TABLES), sheet, row_ids=set(ids), source_columns={0})
        return {k: v.get('Column0') for k, v in r.rows.items()}
    except Exception as e:      # noqa: BLE001  (a reader problem is reported, never silently ignored)
        notes.append('%s sheet reader failed: %r' % (sheet, e))
        return None


def sig(sc):
    return json.dumps([(s.get('kind'), s.get('method'), s.get('args'), s.get('condition')) for s in sc['steps']], ensure_ascii=False, sort_keys=True)


def check_quest(qid, defs, wanted_ids):
    q = jload(os.path.join(LANE_DIR, '%d.json' % qid))
    sm = jload(os.path.join(LANE_DIR, 'scenes', '%d.json' % qid))
    d = defs[qid]
    base_sm = jload(os.path.join(QDIR, 'scenes', '%d.json' % qid))
    lua = jload(os.path.join(LUA, '%d.json' % qid))
    defines = B.lua_defines(lua)
    raw = {sc['scene']: sc for sc in lua['scenes']}
    e = q['e27gap4']
    # 1 names
    if not (q['name'] == d['name'] == lua['name']):
        bad('%d: name %r / definitions %r / decoded script %r' % (qid, q['name'], d['name'], lua['name']))
    if q['questId'] != qid or sm['questId'] != qid:
        bad('%d: questId mismatch' % qid)
    # 2 cited scenes and machine-checked facts
    for c in e['changes']:
        for n in (c.get('after') or {}).get('scenes', []):
            if n not in raw:
                bad('%d: change cites scene %d that is not in the decoded script' % (qid, n))
    chk = e['checks']
    for n, key in chk.get('keys', {}).items():
        n = int(n)
        if n not in raw or key not in {s.get('speakerKey') for s in raw[n]['steps']}:
            bad('%d: scene %s does not carry speaker key %s in the decoded script' % (qid, n, key))
    for key, scenes in chk.get('only', {}).items():
        have = sorted(sc['scene'] for sc in lua['scenes'] if any(s.get('speakerKey') == key for s in sc['steps']))
        if have != sorted(scenes):
            bad('%d: speaker key %s is in scenes %s, the lane says %s' % (qid, key, have, scenes))
    for n in chk.get('battle', []):
        if n not in raw or not any(s.get('kind') == 'yes_no_battle' for s in raw[n]['steps']):
            bad('%d: scene %s is not a YesNoQuestBattle scene' % (qid, n))
    if chk.get('battleOnly'):       # the elimination / gap-row arguments need these to be the only quest battle scenes of the script
        have = sorted(sc['scene'] for sc in lua['scenes'] if any(s.get('kind') == 'yes_no_battle' for s in sc['steps']))
        if have != sorted(chk.get('battle', [])):
            bad('%d: the lane says the quest battle scenes are %s, the script has %s' % (qid, chk.get('battle'), have))
    for n in chk.get('empty', []):
        if n not in raw or B.scene_info(raw[n], defines)['empty'] is not True:
            bad('%d: scene %s is not an empty handler' % (qid, n))
    for grp in chk.get('identical', []):
        if len({sig(raw[n]) for n in grp}) != 1:
            bad('%d: scenes %s are not identical' % (qid, grp))
    # relabelled equivalence claims: every scene is empty, or identical to another scene of the script
    for c in e['changes']:
        if c['action'] == 'relabelled':
            for n in c['scenes']:
                if B.scene_info(raw[n], defines)['empty']:
                    continue
                if not any(m != n and sig(raw[m]) == sig(raw[n]) for m in raw):
                    bad('%d: relabelled scene %d is neither empty nor identical to another scene' % (qid, n))
    # 3 join bindings
    for c in e['changes']:
        if c['action'] in ('rebound', 'created') and c['after']['confidence'] == 'join':
            names = {lua['speakers'].get(s.get('speakerKey'), {}).get('name') for n in c['after']['scenes'] for s in raw[n]['steps'] if s.get('speakerKey')}
            if c['actorName'] not in names:
                bad('%d: join binding of %s (seq %s): no speaker key of scenes %s resolves to that name (%s)' % (qid, c['actorName'], c['seq'], c['after']['scenes'], sorted(x for x in names if x)))
    # 4 differences against the shared files
    changed = {(c['seq'], c['actorId']) for c in e['changes']}
    created = {(c['seq'], c['actorId']) for c in e['changes'] if c['action'] == 'created'}
    for k in d:
        if k in ('gates', 'sceneMapFile', 'steps'):
            continue
        if q.get(k) != d[k]:
            bad('%d: top-level field %s differs from definitions-e25d' % (qid, k))
    for k in q:
        if k not in d and k != 'e27gap4':
            bad('%d: unexpected extra field %s' % (qid, k))
    for st, st0 in zip(q['steps'], d['steps']):
        for k in st0:
            if k in ('interactions', 'scenes'):
                continue
            if st[k] != st0[k]:
                bad('%d: step %s field %s differs' % (qid, st['seq'], k))
        for i in st0['interactions']:
            if (st['seq'], i['actorId']) in changed:
                continue
            if i not in st['interactions']:
                bad('%d: step %s interaction of %s changed without a documented change' % (qid, st['seq'], i['actorId']))
        extra = [i for i in st['interactions'] if i not in st0['interactions']]
        for i in extra:
            if (st['seq'], i['actorId']) not in changed:
                bad('%d: step %s has an undocumented interaction %s' % (qid, st['seq'], i['actorId']))
        if len(st['interactions']) != len(st0['interactions']) + len([1 for (s, a) in created if s == st['seq']]):
            bad('%d: step %s interaction count differs from definitions + created' % (qid, st['seq']))
    for k in base_sm:
        if k in ('interactions', 'noScene', 'unusedScenes', 'readiness', 'method', 'e27gap4'):
            continue
        if sm.get(k) != base_sm[k]:
            bad('%d: scene map field %s differs from the shared map' % (qid, k))
    ch_keys = {(c['seq'], c['actorId']) for c in e['changes']}
    for i in base_sm['interactions']:
        k = (i['sequence'], i['actor']['id'])
        if k in ch_keys:
            continue
        if i not in sm['interactions']:
            bad('%d: shared interaction %s changed without a documented change' % (qid, k))
    if len(sm['interactions']) != len(base_sm['interactions']) + len(created):
        bad('%d: scene map interaction count differs' % qid)
    base_no = {(n['sequence'], n['actor']['id']) for n in base_sm['noScene']}
    now_no = {(n['sequence'], n['actor']['id']) for n in sm['noScene']}
    if now_no != base_no - created:
        bad('%d: noScene differs from shared minus created' % qid)
    # 5 descriptors and ordering invariants
    for it in sm['interactions']:
        for sd in it['scenes']:
            if sd['role'] == 'quest-battle-prompt':
                continue
            mine = B.scene_doc(raw[sd['scene']], defines)
            theirs = {k: v for k, v in sd.items() if k not in ('promptEvidence',)}
            if mine != theirs:
                bad('%d: scene %d descriptor differs from the scene_doc rules' % (qid, sd['scene']))
    bound = {}
    for it in sm['interactions']:
        for sd in it['scenes']:
            bound.setdefault(sd['scene'], []).append((it['sequence'], it['actor']['id']))
    cited = {n for c in e['changes'] for n in (c.get('after') or {}).get('scenes', [])}
    for n in sorted(cited):
        if n not in raw:
            continue
        if not B.scene_info(raw[n], defines)['empty'] and len(bound.get(n, [])) != 1:
            bad('%d: non-empty scene %d is bound to %s interactions %s (must be exactly one)' % (qid, n, len(bound.get(n, [])), bound.get(n)))
    unused = {u['scene'] for u in sm['unusedScenes']}
    if unused & set(bound) or (unused | set(bound)) != set(raw):
        bad('%d: used and unused scenes do not partition the script scenes (missing %s)' % (qid, sorted(set(raw) - unused - set(bound))))
    by_actor = {}
    for it in sm['interactions']:
        if it['actor']['listenerKind'] == 'npc' and it['sequence'] not in (0,) and not all(sd['empty'] for sd in it['scenes']):
            by_actor.setdefault(it['actor']['id'], []).append((999 if it['sequence'] == 255 else it['sequence'], it['headScene']))
    for aid, lst in by_actor.items():
        heads = [h for _, h in sorted(lst)]
        if heads != sorted(heads):
            bad('%d: actor %s heads %s are not ascending with the sequence' % (qid, aid, sorted(lst)))
    by_seq = {}
    for it in sm['interactions']:
        m = re.match(r'ACTOR(\d+)$', it['actor'].get('define') or '')
        if m and it['sequence'] != 0 and not all(sd['empty'] for sd in it['scenes']) and it['completesStep'] and it['confidence'] != 'order-dp':
            by_seq.setdefault(it['sequence'], []).append((int(m.group(1)), it['headScene'], it['actor']['id']))
    for seq, lst in by_seq.items():
        lst.sort()
        heads = [h for _, h, _ in lst]
        if len(set(a for _, _, a in lst)) == len(lst) and heads != sorted(heads):
            bad('%d: seq %s heads %s are not ascending in ACTOR define order' % (qid, seq, lst))
    # 6 gates and readiness recomputed
    weak = B.weak_seqs(sm)
    no_map = sm['readiness']['stepsWithoutMapping']
    if sm['readiness']['stepsWithOrderDpOnly'] != weak or e['orderDpStepsAfter'] != weak or e['stepsWithoutMappingAfter'] != no_map:
        bad('%d: readiness / e27gap4 do not match the recomputed order-dp steps %s' % (qid, weak))
    want = [g for g in d['gates'] if 'order alone' not in g and 'have no scene mapping' not in g and g not in e['clearedGates']]
    if no_map:
        want.append('steps %s have no scene mapping' % no_map)
    if weak:
        want.append('steps %s are mapped by order alone (order-dp): measure in the client first' % weak)
    if q['gates'] != want:
        bad('%d: gates %s differ from recomputed %s' % (qid, q['gates'], want))
    for g in e['clearedGates']:
        m = re.match(r'quest battle (\d+): entry only at order-dp', g)
        if not m or not any(it.get('startsQuestBattle') and it['startsQuestBattle']['questBattleId'] == int(m.group(1)) and it['confidence'] != 'order-dp'
                            for it in sm['interactions']):
            bad('%d: cleared gate %r has no pinned quest battle entry' % (qid, g))
    if q['sceneMapFile'] != 'e27-gap-order-4/scenes/%d.json' % qid:
        bad('%d: sceneMapFile %s' % (qid, q['sceneMapFile']))
    # capabilities stay as in the shared definition (the lane never grants one)
    if q['capabilities'] != d['capabilities']:
        bad('%d: capabilities changed' % qid)
    return q, sm


def main():
    defs = {x['questId']: x for x in jload(os.path.join(QDIR, 'definitions-e25d.json'))['quests']}
    reg = jload(os.path.join(LANE_DIR, 'register.json'))
    if reg.get('enabled') or reg.get('registered') or reg.get('live') or reg.get('quests'):
        bad('register.json is not inert (enabled/registered/live must be false and quests empty)')
    sel = reg['selection']['ids']
    names = []
    for qid in sorted(B.BINDINGS):
        if not os.path.isfile(os.path.join(LANE_DIR, '%d.json' % qid)):
            bad('missing %d.json' % qid)
            continue
        try:
            q, sm = check_quest(qid, defs, sel)
        except (KeyError, IndexError, TypeError, StopIteration) as ex:       # a corrupted lane file is an issue, not a crash
            bad('%d: lane file is inconsistent with the local data (%s: %s)' % (qid, type(ex).__name__, ex))
            continue
        names.extend((c['actorId'], c['actorName']) for c in q['e27gap4']['changes'])
        names.append((q['issuer']['enpcBaseId'], q['issuer']['name']))
        names.append((q['receiver']['enpcBaseId'], q['receiver']['name']))
        for st in q['steps']:
            names.extend((t['enpcBaseId'], t['name']) for t in st['targetEnpc'])
            names.extend((t['eobjId'], t['name']) for t in st['targetEobj'])
    for sname, pick in (('ENpcResident', lambda a: a < 2000000), ('EObjName', lambda a: a >= 2000000)):
        ids = {a for a, _ in names if pick(a)}
        sheet = sheet_names(ids, sname)
        if sheet is None:
            continue
        for a, n in sorted(set(names)):
            if not pick(a):
                continue
            if a not in sheet:
                bad('%s %d not found in the sheet' % (sname, a))
            elif n is not None and sheet[a] != n:
                bad('%s %d is %r in the sheet, the lane says %r' % (sname, a, sheet[a], n))
            elif n is None and sheet[a]:
                notes.append('%s %d has the sheet name %r, the shared definition leaves the name empty (kept as it is)' % (sname, a, sheet[a]))
    # the shipped files must be exactly what the generator rebuilds from the local data
    import tempfile
    B.QDIR, B.LUA = QDIR, LUA
    tmp = tempfile.mkdtemp(prefix='gap4-rebuild-')
    B.build(tmp)
    for dp, _, fs in os.walk(tmp):
        for fn in fs:
            rel = os.path.relpath(os.path.join(dp, fn), tmp)
            a, b = os.path.join(tmp, rel), os.path.join(LANE_DIR, rel)
            if not os.path.isfile(b):
                bad('rebuild: %s is missing in the lane folder' % rel)
            elif open(a, 'rb').read().replace(b'\r\n', b'\n') != open(b, 'rb').read().replace(b'\r\n', b'\n'):
                bad('rebuild: %s differs from the generator output' % rel)
    for dp, _, fs in os.walk(LANE_DIR):
        for fn in fs:
            if fn.endswith('.json'):
                rel = os.path.relpath(os.path.join(dp, fn), LANE_DIR)
                if not os.path.isfile(os.path.join(tmp, rel)):
                    bad('rebuild: %s is not produced by the generator' % rel)
    # register completeness: every selected quest is defined here, covered by another lane, or open with a measurement
    defined = {r['questId'] for r in reg['definitions']}
    covered = {r['questId'] for r in reg['covered']}
    opened = {r['questId'] for r in reg['open']}
    if defined != set(B.BINDINGS):
        bad('register definitions %s differ from the bindings %s' % (sorted(defined), sorted(B.BINDINGS)))
    if defined & covered or defined & opened or covered & opened:
        bad('a quest is listed in more than one register group')
    if (defined | covered | opened) != set(sel) or len(sel) != 29:
        bad('register groups do not cover exactly the 29 selected quests (missing %s, extra %s)' % (sorted(set(sel) - (defined | covered | opened)), sorted((defined | covered | opened) - set(sel))))
    # the selection itself, when the codex status list is present (local data, read only)
    qs = os.path.join(ROOT, 'work', 'codex', 'arr-base', 'quest-status.json')
    if os.path.isfile(qs):
        rows = jload(qs)
        grp = sorted({e['id'] for e in rows if e['status'] == 'OPEN' and 'order-dp' in (e.get('reason') or '')})
        if [x for i, x in enumerate(grp) if i % 6 == 3] != sel:
            bad('selection ids differ from index %% 6 == 3 of the %d order-dp entries' % len(grp))
    else:
        notes.append('work/codex/arr-base/quest-status.json not found: selection not re-derived')
    print('quests checked: %d, notes: %d, issues: %d' % (len(B.BINDINGS), len(notes), len(issues)))
    for n in notes:
        print('NOTE', n)
    for i in issues:
        print('ISSUE', i)
    return 1 if issues else 0


if __name__ == '__main__':
    sys.exit(main())
