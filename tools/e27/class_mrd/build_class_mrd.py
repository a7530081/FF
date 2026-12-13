"""E27 lane class-MRD: generate data/original-client/quests/e27-class-MRD/<questId>.json and register.json.

Usage: python -I -B -X utf8 build_class_mrd.py --out <dir> [--root <repo>]
Reads repo data and the TC Level sheet (read-only). Writes ONLY into --out. Nothing here is loaded by the game, the front or the rules host:
the files are inert until a later change registers them.
"""
import argparse
import copy
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mrd_common as C   # noqa: E402

CAP_BLOCKER_KIND = {'eobj-interact': 'event object interaction', 'event-enemies': 'event enemy', 'quest-battle': 'quest battle'}

# Facts that differ between the e25d datasets / Codex round-2 rules and the local sheets. Each one is re-derived independently
# by check_class_mrd.py (audit_codex); a fact that stops being true there fails the checker.
CORRECTIONS = {
    65849: [
        {'id': 'MRD-65849-S3-TARGETS', 'label': 'MEASURED', 'text': 'Codex advance rule lists seq 3 targets [2001480,2001481,2001482,2001493] count 3. EObj 2001493 has the same three positions as 2001483-2001485 (npcs/134.json instances 4030763-65), i.e. the seq 5 rocks, and is only a "present" actor of seq 2/4/6 and seq 3 in the class sheet. Seq 3 area targets are 2001480-2001482 only.'},
        {'id': 'MRD-65849-S10-AREA', 'label': 'INFERRED', 'text': 'Codex advance rule uses Level row 4021393 (type 51 map-range marker, radius 203) as the seq 10 enter-area target. range-triggers.json holds the event range of this step: Level row 4021195, territory 135, cylinder centre [155.897,34.761,95.788] radius 8.496, eventType 10, serverEffect set-counter (INFERRED trial).'},
    ],
    65850: [
        {'id': 'MRD-65850-S1-QTY', 'label': 'MEASURED', 'text': 'Codex advance rule asks 3 kills of BNpcName 408 (嬰猴) in seq 1. The sheet ToDo quantity is 1 ("使用斧術打倒嬰猴") and the sheet gives no counter maximum for this step (luaCounterMax null). Count 3 has no source.'},
        {'id': 'MRD-65850-S3-ROWS', 'label': 'MEASURED', 'text': 'The seq 3 listener names four Level rows (3633023, 4087070, 4087071, 4087072; all territory 134 map 15 type 9 object BNpcBase 2). spawn-groups-e25d.json lists four placements but all with levelRow 3633023 (collapsed), and the Codex rule keeps only [3633023]. Whether all four or any one must die is OPEN (ToDo quantity is not stated for step 3).'},
    ],
    65851: [
        {'id': 'MRD-65851-S1-QTY', 'label': 'MEASURED', 'text': 'Same as 65850: sheet ToDo quantity 1, Codex count 3.'},
        {'id': 'MRD-65851-S3-ROWS', 'label': 'MEASURED', 'text': 'Four listener Level rows 3633026, 4087073, 4087074, 4087075 (territory 134, object BNpcBase 2); spawn-groups-e25d collapses them to 3633026, Codex keeps [3633026].'},
    ],
    65852: [
        {'id': 'MRD-65852-S5-ACTION', 'label': 'MEASURED', 'text': 'Codex advance rule has Action 0 for seq 5, but the ToDo text is "使用重劈破壞沉重的巨岩" (Heavy Swing, Action 31, as in 65849 seq 3 and 5). EObj 2001486 is placed in npcs/134.json (instance 4031426, [-225.313,42.198,-35.19]).'},
        {'id': 'MRD-65852-S2-WHISTLE', 'label': 'MEASURED', 'text': 'Codex advance rule has seq 2 as event-death of Level row 3633691 only. The step also has the interact-eobj type: ToDo "在指定地點吹口哨 打倒帕崔帕坦豹", target EObj 2000288 (指定地點, Level row 3633634 type 45, territory 138 [99.231,-14.297,141.886], npcs/138.json instance 3633634 with questUses 65852 seq 2). What the whistle is (emote, action or plain interaction) is OPEN.'},
    ],
    65853: [
        {'id': 'MRD-65853-S5-ROWS', 'label': 'MEASURED', 'text': 'Seq 5 listener names four Level rows (3633780, 3633781, 3633884, 3633885, object BNpcBase 12); spawn-groups-e25d lists four placements all with levelRow 3633780.'},
    ],
    65855: [
        {'id': 'MRD-65855-S345-ROWS', 'label': 'MEASURED', 'text': 'Seq 3, 4, 5 each spawn at their own Level row (3631814, 3631816, 3631818: Level objects 12, 2, 179), but the listener base id is 9 and spawn-groups-e25d unnamedPlacements binds all three seqs to row 3631814 with base 9. Base 9 has no BNpcName in our data and does not equal any of the three Level objects: the enemy identity is OPEN.'},
    ],
}


def step_blockers(data, qid, cls_q, d25, sheet_levels):
    out = []
    sc = data.scenes(qid)
    rd = sc.get('readiness', {})
    for s in cls_q['steps']:
        seq = s['seq']
        types = [s['type']] + list(s.get('alsoTypes') or [])
        if 'interact-eobj' in types:
            ids = sorted({a['id'] for a in s.get('actors', []) if a['kind'] == 'EObj' and a['role'] in ('area-target', 'target')})
            rows = []
            for i in ids:
                pl = C.eobj_placements(data, i)
                rows.append({'eobjBaseId': i, 'placements': pl or None, 'label': 'MEASURED client-layout (npcs/<terr>.json eobjs)' if pl else 'OPEN no placement in the local layout export'})
            out.append({'kind': 'event object interaction', 'capability': 'eobj-interact', 'seq': seq, 'todo': [t['text'] for t in s.get('todos', [])], 'eobj': rows,
                        'open': 'what the client sends on the click (Talk 766 target = layout instance id) and how a Heavy Swing on a rock is credited are not measured'})
        if s['type'] == 'enter-area':
            rr = [r for r in data.ranges['rows'] if r['questId'] == qid and r['seq'] == seq]
            out.append({'kind': 'wait at location (event range)', 'capability': 'none-in-served-list (range trigger)', 'seq': seq, 'ranges': rr,
                        'label': 'MEASURED-static (range-triggers.json); the C2S range packet and the server effect are OPEN'})
        if s['type'] == 'kill' and s.get('kill'):
            for k in s['kill']:
                rowsraw = C.listener_rows(k, seq)
                if rowsraw and any(o.get('kind') == 'event enemy' and o['seq'] == seq and [x['levelRow'] for x in o['levelRows']] == rowsraw for o in out):
                    continue
                if rowsraw:
                    rows = []
                    for r in rowsraw:
                        lv = sheet_levels.get(r)
                        rows.append({'levelRow': r, 'sheet': lv, 'label': 'MEASURED Level sheet' if lv else 'OPEN Level row not read'})
                    out.append({'kind': 'event enemy', 'capability': 'event-enemies', 'seq': seq, 'bnpcBaseId': k['bnpcBaseId'], 'spawnSeq': sorted({r['actorSpawnSeq'] for r in k['rawListenerRows']}),
                                'levelRows': rows, 'name': _event_name(data, qid, seq, k)})
                else:
                    out.append({'kind': 'ordinary kill (ambient)', 'capability': 'none (served kill credit exists for allow-listed starters only)', 'seq': seq, 'bnpcNameId': k.get('bnpcNameId'), 'name': k.get('bnpcName'),
                                'nameLabel': k.get('bnpcNameLabel'), 'toDoQty': k.get('toDoQty')})
    for b in cls_q.get('questBattles', []):
        out.append({'kind': 'quest battle', 'capability': 'quest-battle', 'questBattleId': b['questBattleId'], 'territoryIds': b['territoryIds'], 'entryScenes': b['entryScenes'],
                    'open': 'which sequence and actor plays the entry scene is not stated by any local source (placementCandidate is INFERRED); battle outcome and win/lose mapping still need verification'})
    if rd.get('stepsWithOrderDpOnly') or rd.get('stepsWithoutMapping'):
        out.append({'kind': 'scene order', 'capability': 'cutscene', 'stepsOrderDpOnly': rd.get('stepsWithOrderDpOnly'), 'stepsWithoutMapping': rd.get('stepsWithoutMapping'),
                    'label': 'INFERRED order alignment, not measured in the client (work/e26/ref/scene-order.md)'})
    return out


def _event_name(data, qid, seq, k):
    for b in data.kill25['bindings']:
        if b['questId'] == qid and b['seq'] == seq:
            return {'bnpcNameId': b['bnpcNameId'], 'name': b['name'], 'label': 'MEASURED step text names it + INFERRED base-to-name pairing', 'evidence': b['evidence']}
    return {'bnpcNameId': None, 'label': 'OPEN no BNpcName evidence recorded for this base (see corrections)'}


def read_levels(root, rows):
    read_sheet, ok = C.sheets(root)
    if not ok or read_sheet is None:
        return {}
    L = read_sheet(C.SHEET_ROOT, 'Level', row_ids=set(rows))
    return {k: {'territoryId': v['Column8'], 'mapId': v['Column7'], 'position': [round(v['Column0'], 3), round(v['Column1'], 3), round(v['Column2'], 3)], 'yaw': round(v['Column3'], 4),
                'radius': round(v['Column4'], 3), 'object': v['Column5'], 'type': v['Column9']} for k, v in L.rows.items()}


def build(root, out):
    data = C.Data(root)
    served = C.served_capabilities(root)
    all_rows = set()
    for qid in C.QUESTS:
        for s in data.quest(qid)['steps']:
            for k in s.get('kill', []) or []:
                all_rows.update(C.listener_rows(k, s['seq']))
    levels = read_levels(root, all_rows)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    reg = {'schema': 'e27-class-register/1', 'lane': 'class-MRD', 'enabled': False,
           'note': 'INERT: nothing reads this file. register[] lists quests that could be added to playable.json with the capabilities served by default; blocked[] gives the exact blockers.',
           'servedCapabilities': served, 'register': [], 'blocked': []}
    for qid in C.QUESTS:
        cq = data.quest(qid)
        d = copy.deepcopy(data.def25(qid))
        caps = d['capabilities']
        closed = sorted(set(caps) - set(served))
        blockers = step_blockers(data, qid, cq, d, levels)
        # kill steps that wait for an ambient spawn dataset: spawn availability
        e27 = {'schema': 'e27-class-quest-def/1', 'lane': 'class-MRD', 'enabled': False, 'registered': False, 'live': False,
               'servedCapabilities': served, 'closedCapabilities': closed, 'servedOnly': not closed and not any(b['kind'] in ('scene order', 'wait at location (event range)', 'quest battle') for b in blockers),
               'source': 'definitions-e25d.json entry (unchanged below) + class-MRD-WAR.json + npcs/*.json + range-triggers.json + Level sheet',
               'blockers': blockers, 'corrections': CORRECTIONS.get(qid, [])}
        d['e27'] = e27
        (out / f'{qid}.json').write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', 'utf-8', newline='\n')
        reg['blocked'].append({'questId': qid, 'name': cq['name'], 'level': cq['level'], 'closedCapabilities': closed,
                               'blockerKinds': sorted({b['kind'] for b in blockers}), 'servedOnly': e27['servedOnly']})
        if e27['servedOnly']:
            reg['register'].append(qid)
    (out / 'register.json').write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', 'utf-8', newline='\n')
    return reg


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--root', default=str(C.DEFAULT_ROOT))
    a = ap.parse_args()
    r = build(a.root, a.out)
    print(json.dumps({'register': r['register'], 'blocked': [(b['questId'], b['closedCapabilities']) for b in r['blocked']]}, ensure_ascii=False))
