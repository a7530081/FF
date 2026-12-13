"""E27 open-chocobo data builder (read-only on the TC install and the repo; writes only to --out).

python -I -B -X utf8 tools/e27_open_chocobo/build.py --out <dir>
Reads: TC named_tables/exd (Quest, Buddy*, ChocoboTaxi*, ENpcResident, Level, PlaceName, Item, quest text sheets),
data/original-client/quests/{definitions-e25d,unlocks,playable,playable-blocked-e25d}.json, scenes/<id>.json,
data/territories/transports/*.json. Labels: MEASURED = a TC sheet value, DERIVED = joined from repo data, INFERRED/OPEN as stated.
"""
import argparse, glob, json, os, sys
from pathlib import Path

REPO = Path(os.environ.get("E27_REPO") or Path(__file__).resolve().parents[2])
sys.path.insert(0, str(REPO / 'tools' / 'story'))
sys.path.insert(0, str(REPO / 'tools' / 'job_audit'))
import _msq_schema as ms          # noqa: E402
import local_excel as le          # noqa: E402

_exd = os.environ.get('E27_TC_EXD') or os.environ.get('FFXIV_TC_EXD')
EXD = Path(_exd) if _exd else None
QSCHEMA = REPO / 'state' / 'test-work' / 'story-schemas' / '04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml'
NPCS = REPO / 'tools' / 'territory' / 'npcs' / 'schemas_src'
QUESTS = [66236, 66237, 66238, 66698, 67096]          # chocobo mount x3 (per grand company), companion (buddy), farming
ENLIST = {66219: ('雙蛇黨', 2), 66220: ('黑渦團', 1), 66221: ('不滅隊', 3)}   # quest -> (GC name from the issuer title, GrandCompany id read from 66236-38)


def sheet(name, rows=None, schema=None):
    return ms.read(EXD, name, schema if schema else (NPCS / (name + '.yml') if (NPCS / (name + '.yml')).exists() else None), rows=rows)


def load(rel):
    return json.load(open(REPO / rel, encoding='utf-8'))


def quest_rows():
    q = ms.read(EXD, 'Quest', QSCHEMA, rows=set(QUESTS))
    return q


def texts(native):
    serial = int(native.rsplit('_', 1)[1])
    name = 'quest/%03d/%s' % (serial // 100, native)
    if not (EXD / (name + '.exh')).exists():
        return None
    rows = ms.read(EXD, name)
    return {r.get('Column0', ''): r.get('Column1', '') for _, r in sorted(rows.items())}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', required=True); a = ap.parse_args()
    if EXD is None or not EXD.is_dir():
        raise SystemExit('Set E27_TC_EXD to the read-only named_tables/exd directory')
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    q = quest_rows()
    defs = {d['questId']: d for d in load('data/original-client/quests/definitions-e25d.json')['quests']}
    pb = load('data/original-client/quests/playable-blocked-e25d.json')
    pbl = pb if isinstance(pb, list) else next(v for v in pb.values() if isinstance(v, list))
    blocked = {d['questId']: d for d in pbl}
    playable = {d['questId'] for d in load('data/original-client/quests/playable.json')['quests']}
    ids = set()
    for r in q.values():
        for k in ('IssuerStart', 'TargetEnd'):
            ids.add(r[k])
    lv = {r['IssuerLocation'] for r in q.values()}
    lv |= {t for r in q.values() for k, t in r.items() if k.endswith('ToDoLocation[0]') and t}
    levels = ms.read(EXD, 'Level', NPCS / 'Level.yml', rows=lv)
    obj = {l['Object'] for l in levels.values() if l['Object']}
    enpc = ms.read(EXD, 'ENpcResident', NPCS / 'ENpcResident.yml', rows=ids | obj | {1006001, 1006002, 1006003})
    bn = ms.read(EXD, 'BNpcName', None, rows={221})
    place = ms.read(EXD, 'PlaceName', NPCS / 'PlaceName.yml')
    items = ms.read(EXD, 'Item', NPCS / 'Item.yml', rows={4868, 6001, 8165, 6017, 6018, 6019, 20, 21, 22})
    def lvl(row):
        l = levels.get(row)
        return None if not l else {'levelRow': row, 'territory': l['Territory'], 'position': [round(l['X'], 3), round(l['Y'], 3), round(l['Z'], 3)], 'type': l['Type'], 'object': l['Object'] or None}
    recs = []
    for qid in QUESTS:
        r = q[qid]
        params = []
        for i in range(30):
            ins = r.get('QuestParams[%d].ScriptInstruction' % i); arg = r.get('QuestParams[%d].ScriptArg' % i)
            if ins:
                params.append({'instruction': ins, 'arg': arg})
        todo = []
        for i in range(24):
            loc = r.get('TodoParams[%d].ToDoLocation[0]' % i); seq = r.get('TodoParams[%d].ToDoCompleteSeq' % i)
            if loc or seq:
                todo.append({'index': i, 'completeSeq': seq, 'locationRow': loc or None, 'location': lvl(loc) if loc else None})
        tx = texts(r['Id']) or {}
        keep = {k: v for k, v in tx.items() if ('_TODO_' in k.upper() or '_SEQ_' in k.upper()) and v}
        rec = {
            'questId': qid, 'name': r['Name'], 'nativeId': r['Id'], 'level': r['ClassJobLevel[0]'], 'label': 'MEASURED (TC Quest sheet)',
            'grandCompany': r['GrandCompany'] or None, 'grandCompanyRank': r.get('GrandCompanyRank') or None,
            'mountRequired': bool(r.get('MountRequired')),
            'previousQuests': [r['PreviousQuest[%d]' % i] for i in range(3) if r.get('PreviousQuest[%d]' % i)], 'previousQuestJoin': r['PreviousQuestJoin'],
            'questLock': [r['QuestLock[%d]' % i] for i in range(2) if r.get('QuestLock[%d]' % i)], 'questLockJoin': r['QuestLockJoin'],
            'issuer': {'enpc': r['IssuerStart'], 'name': enpc[r['IssuerStart']]['Singular'], **(lvl(r['IssuerLocation']) or {})},
            'target': {'enpc': r['TargetEnd'], 'name': enpc[r['TargetEnd']]['Singular']},
            'placeName': place[r['PlaceName']]['Name'] if r.get('PlaceName') in place else None,
            'rewardItems': [{'itemId': r['Reward[0]'], 'name': items[r['Reward[0]']]['Singular'] if r.get('Reward[0]') in items else None}] if r.get('Reward[0]') else [],
            'systemRewardOther': [r['SystemReward[1]']] if r.get('SystemReward[1]') else [],
            'expFactor': r['ExpFactor'], 'scriptInstructions': params, 'todo': todo, 'texts': keep,
            'inRepo': {'definitions-e25d': qid in defs, 'playable.json': qid in playable,
                       'blockedReasons': blocked.get(qid, {}).get('reasons'), 'capabilities': defs.get(qid, {}).get('capabilities')},
        }
        ri = next((p['arg'] for p in params if p['instruction'] == 'RITEM0'), None)
        if ri:
            rec['handOverItem'] = {'itemId': ri, 'name': items[ri]['Singular'] if ri in items else None, 'label': 'MEASURED (Quest script RITEM0 -> Item)' + ('; step text SEQ_01 (66236-38) says it is exchanged for 軍票 at the supply officer then handed to the stable NPC' if qid in (66236, 66237, 66238) else '')}
        en = next((p['arg'] for p in params if p['instruction'] == 'ENEMY0'), None)
        if en:
            for i in range(32):
                if r.get('QuestListenerParams[%d].Listener' % i) == en:
                    cv = r.get('QuestListenerParams[%d].ConditionValue' % i)
                    rec['enemy0'] = {'scriptConstant': en, 'listenerIndex': i, 'conditionValue': cv, 'bnpcName': (bn.get(cv) or {}).get('Column0'), 'counterMax': r.get('QuestListenerParams[%d].QuestUInt8A' % i),
                                     'label': 'MEASURED (QuestListenerParams ConditionValue -> BNpcName; the journal text names the same enemy); placement of the enemies (BNpcBase/Level row) is OPEN'}
        nc = next((p['arg'] for p in params if p['instruction'] == 'NCUT0'), None)
        if nc:
            rec['cutsceneNCUT0'] = nc
        scn = REPO / 'data' / 'original-client' / 'quests' / 'scenes' / ('%d.json' % qid)
        if scn.exists():
            sj = json.load(open(scn, encoding='utf-8'))
            rec['sceneMap'] = {'label': 'DERIVED (scenes/%d.json, alignment INFERRED)' % qid, 'readiness': sj['readiness'], 'unusedScenes': sj['unusedScenes'],
                               'interactions': [{'seq': i['sequence'], 'actor': i['actor']['id'], 'name': i['actor']['name'], 'confidence': i['confidence'],
                                                 'scenes': [{'scene': s['scene'], 'role': s['role'], 'talkLines': s['talkLines']} for s in i['scenes']],
                                                 'tradeItems': i.get('tradeItems')} for i in sj['interactions']]}
        recs.append(rec)
    # the quest chocobo actors (ENpcBase 1006001-3) from the definitions step data
    qchoco = []
    for qid in (66236, 66237, 66238):
        for st in defs[qid]['steps']:
            for t in st.get('targetEnpc', []):
                if t['name'] == '陸行鳥':
                    qchoco.append({'questId': qid, 'seq': st['seq'], **t, 'label': 'MEASURED (Quest ToDoLocation -> Level -> ENpcResident 陸行鳥)'})
    gcs = ms.read(EXD, 'GrandCompany') if False else le.read_sheet(EXD, 'GrandCompany').rows
    seals = {i: items[i]['Singular'] for i in (20, 21, 22)}
    enl = {}
    for qid, (name, gcid) in ENLIST.items():
        d = defs.get(qid)
        enl[qid] = {'name': d['name'] if d else None, 'gc': name, 'grandCompanyId': gcid, 'inPlayable': qid in playable,
                    'label': 'GC id MEASURED on 66236-38 (Quest.GrandCompany 2/1/3); the enlistment quest -> GC pairing is INFERRED from the issuer title 雙蛇黨/黑渦團/不滅隊人事負責人'}
    write(out / 'unlock-quests.json', {'schema': 'e27-open-chocobo/unlock-quests/1', 'enabled': False, 'quests': recs, 'questChocoboActors': qchoco, 'gcEnlistment': enl, 'grandCompanySheet': {str(k): v['Column0'] for k, v in gcs.items()}, 'sealItems': {str(k): v for k, v in seals.items()},
                                     'note': 'inert data; nothing registers or serves these quests'})

    # porters (ChocoboTaxi): joined from data/territories/transports/*.json, checked against the sheet rows
    stands = {}
    for f in sorted(glob.glob(str(REPO / 'data' / 'territories' / 'transports' / '*.json'))):
        if os.path.basename(f) in ('index.json', 'unbuilt.json'):
            continue
        d = json.load(open(f, encoding='utf-8'))
        for p in d.get('chocoboTaxi', []):
            src = p['source']
            for inst in src.get('instances', [{}]) or [{}]:
                key = (p['stand'], src['baseId'], inst.get('instanceId'))
                stands[key] = {'stand': p['stand'], 'standName': p['standName'], 'enpcBase': src['baseId'], 'enpcName': src['displayName'], 'territory': d['territory'],
                               'territoryName': d.get('territoryName'), 'position': inst.get('position'), 'layer': inst.get('layer'), 'layerSets': inst.get('layerSets'),
                               'festivalId': inst.get('festivalId'), 'targets': p['targets'], 'source': os.path.basename(f), 'label': 'DERIVED (transports/*.json from ChocoboTaxi/Stand + planevent LGB)'}
    rows = sorted(stands.values(), key=lambda s: (s['territory'], s['stand'], s['enpcBase']))
    taxi = ms.read(EXD, 'ChocoboTaxi', NPCS / 'ChocoboTaxi.yml')
    stand_rows = ms.read(EXD, 'ChocoboTaxiStand', NPCS / 'ChocoboTaxiStand.yml')
    write(out / 'porters.json', {'schema': 'e27-open-chocobo/porters/1', 'enabled': False,
        'sheet': {'ChocoboTaxiStand rows': len(stand_rows), 'ChocoboTaxi rows': len(taxi)},
        'sheetStands': [{'stand': k, 'name': v['PlaceName'], 'routes': [{'chocoboTaxiRow': t, 'to': (taxi.get(t) or {}).get('Location'), 'fare': (taxi.get(t) or {}).get('Fare'), 'minutes': (taxi.get(t) or {}).get('TimeRequired')}
                                                           for t in (v.get('TargetLocations[%d]' % i) for i in range(8)) if t], 'npcPlacedInRepo': any(x['stand'] == k for x in rows)}
                       for k, v in sorted(stand_rows.items()) if any(v.get('TargetLocations[%d]' % i) for i in range(8))],
        'unlockCondition': 'OPEN: neither sheet has an unlock column; whether a stand must be attuned/quest-gated is not stated locally',
        'standsWithNpc': rows, 'count': len(rows), 'placementAudit': placement_audit(rows)})

    # buddy (chocobo companion) sheets, raw columns + verbatim TC text
    b = {}
    for n in ('Buddy', 'BuddyAction', 'BuddyRank', 'BuddySkill', 'BuddyItem', 'BuddyEquip'):
        sh = le.read_sheet(EXD, n)
        rows_ = {}
        for rid, v in sh.rows.items():
            rows_[str(rid)] = {k: val for k, val in v.items() if not k.endswith('RawHex')}
        b[n] = {'rows': len(rows_), 'columns': [{'col': c['name'], 'sourceColumn': c['sourceColumn'], 'type': c['type'], 'offset': c['offset']} for c in sh.columns], 'data': rows_}
    item_ids = {int(v['Column0']) for v in b['BuddyItem']['data'].values() if v['Column0']}
    nm = ms.read(EXD, 'Item', NPCS / 'Item.yml', rows=item_ids)
    for v in b['BuddyItem']['data'].values():
        v['itemName'] = nm[v['Column0']]['Singular'] if v['Column0'] in nm else None
    write(out / 'buddy-sheets.json', {'schema': 'e27-open-chocobo/buddy-sheets/1', 'enabled': False,
        'label': 'MEASURED raw columns (no local EXDSchema for Buddy*; ColumnN = EXH index, names verbatim); column MEANINGS are OPEN except where stated',
        'meanings': {'BuddyAction.Column0/1': 'INFERRED name/description text (離開, 跟隨, 自由戰術...)', 'BuddyAction.Column5': 'INFERRED order 1..n', 'BuddyRank.Column0': 'INFERRED exp threshold per rank (21 rows)', 'BuddyItem.Column0': 'Item row id (name joined from Item sheet)'},
        'sheets': b})
    print('ok', len(recs), 'quests', len(rows), 'porter stands', {k: v['rows'] for k, v in b.items()})


def placement_audit(rows):
    """standsWithNpc lists the porter ENpc that transports/*.json references. Count separately (a) entries whose transport record has a
    layout instance and (b) entries whose stand ENpc carries the ChocoboTaxiStand handler in data/original-client/npcs/<territory>.json.
    (Codex takeover2/open-chocobo found 9 / 7 / 8; re-derived here from repo data, not copied.)"""
    unplaced, missing = [], []
    for r in rows:
        tr = load('data/territories/transports/' + r['source'])
        row = [t for t in tr['chocoboTaxi'] if t['stand'] == r['stand'] and t['source']['baseId'] == r['enpcBase']]
        if not row or not row[0]['source'].get('instances'):
            unplaced.append(r['stand'])
        npcs = REPO / 'data' / 'original-client' / 'npcs' / ('%d.json' % r['territory'])
        actors = load(npcs.relative_to(REPO).as_posix())['npcs'] if npcs.exists() else []
        if not any(a['enpcBaseId'] == r['enpcBase'] and a['name'] == r['enpcName'] and
                   any(h['kind'] == 'ChocoboTaxiStand' and h['handlerId'] == r['stand'] for h in a.get('handlers') or []) for a in actors):
            missing.append(r['stand'])
    return {'transportEntries': len(rows), 'transportInstances': len(rows) - len(unplaced), 'npcHandlers': len(rows) - len(missing),
            'missingNpcHandler': missing, 'missingTransportInstances': unplaced,
            'note': 'standsWithNpc records transport ENpc references only. OPEN: spawn and use.'}


def write(p, obj):
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=False)
        f.write('\n')


if __name__ == '__main__':
    main()
