"""Checker for data/original-client/quest-battles/blk-qb-enemies/enemy-bindings.json (lane blk-qb-enemies).

Default: structure + installed TC sheets (BNpcName text, Level row Object/Territory/position, TerritoryType.QuestBattle).
  --no-sheets   structure and internal observation consistency only
  --rescan      also re-read the AkuTrack gz and compare every stored observation (id, uuid, base, nid, xyz) and per (zone, base) NameId sets
  --selftest    apply mutations to an in-memory copy; every mutation must be caught
  --file PATH   check another copy of the data file
Exit 1 on any issue. Reads only; writes nothing.
Usage: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/quest-battles/blk_qb_enemies/check_blk_qb_enemies.py [flags]
"""
import collections
import copy
import gzip
import json
import math
from pathlib import Path
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SHEET_ROOT = os.environ.get('BLK_QB_ROOT') or ROOT
DATA = os.path.join(ROOT, 'data', 'original-client', 'quest-battles', 'blk-qb-enemies', 'enemy-bindings.json')
AKU = os.path.join(SHEET_ROOT, 'work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz')
POS_M, MARGIN_M = 5.0, 1.0
STATUSES = {'bound', 'candidate', 'open'}
CONFLICT_ROWS = {(15, 3869528), (18, 3872242), (29, 4082418)}
ARENA = {87: 368, 88: 369}


def sheets():
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'story'))
    import _msq_schema as schema
    exd = Path(os.environ.get('BLK_QB_EXD') or Path(SHEET_ROOT).parent / '素材提取/named_tables/exd')
    # The installed TC TerritoryType table has 44 columns. Other tools use a 46-column layout.
    return dict(names=schema.read(exd, 'BNpcName', None),
                levels=schema.read(exd, 'Level', Path(ROOT) / 'tools/engine_route/town_schemas/Level.yml'),
                tt=schema.read(exd, 'TerritoryType', Path(HERE) / 'TerritoryType.yml', want={'QuestBattle'}))


def check(doc, sh=None):
    bad = []
    obs = doc.get('observations') or {}
    if doc.get('schema') != 'blk-qb-enemy-bindings/1':
        bad.append('schema')
    seen = set()
    for r in doc.get('rows') or []:
        key = (r['questBattleId'], r['levelRow'], r['param'])
        tag = 'QB%d %s Level %d' % (r['questBattleId'], r['param'], r['levelRow'])
        if key in seen:
            bad.append(tag + ': duplicate row')
        seen.add(key)
        st = r.get('status')
        if st not in STATUSES:
            bad.append(tag + ': status %r' % st)
        if r.get('nameplateCheck') != 'OPEN':
            bad.append(tag + ': nameplateCheck must stay OPEN (no client view)')
        o = r.get('observed') or {}
        refs = o.get('observationIds') or []
        for i in refs:
            ob = obs.get(str(i))
            if ob is None:
                bad.append(tag + ': observation %s not stored' % i)
                continue
            if ob.get('sourceClass') != 'battle_npc_api_observation':
                bad.append(tag + ': observation %s is not an API BattleNpc observation' % i)
            if ob['base'] != r['bnpcBaseId'] or ob['zone'] != r['battleTerritoryTypeId']:
                bad.append(tag + ': observation %s base/zone %s/%s differs' % (i, ob['base'], ob['zone']))
        near = obs.get(str(o.get('nearestId'))) if o.get('nearestId') is not None else None
        if near is not None and r.get('position'):
            d = round(math.dist(r['position'], (near['x'], near['y'], near['z'])), 2)
            if abs(d - (o.get('nearestDistanceM') or 0)) > 0.011:
                bad.append(tag + ': nearestDistanceM %s, recomputed %s' % (o.get('nearestDistanceM'), d))
            if near['nid'] != o.get('nearestNameId'):
                bad.append(tag + ': nearestNameId differs from stored observation')
        if r.get('role') == 'ally-enpc' and st != 'open':
            bad.append(tag + ': ENpc row cannot carry a BNpcName binding')
        if not r.get('evidenceTier') or not isinstance(r.get('evidencePaths'), list):
            bad.append(tag + ': evidenceTier/evidencePaths missing')
        if st == 'bound':
            nid = r.get('bnpcNameId')
            if not isinstance(nid, int) or not nid or not r.get('name'):
                bad.append(tag + ': bound without bnpcNameId/name')
            if r['questBattleId'] in ARENA:
                bad.append(tag + ': QB87/88 arena is inferred; may not be bound')
            ml = r.get('matchLevel')
            if ml == 'position':
                if near is None or near['nid'] != nid or o.get('nearestDistanceM') is None or o['nearestDistanceM'] > POS_M:
                    bad.append(tag + ': position match not supported by the nearest observation')
                for i in refs[1:]:
                    ob = obs.get(str(i))
                    if ob and ob['nid'] != nid and math.dist(r['position'], (ob['x'], ob['y'], ob['z'])) <= (o.get('nearestDistanceM') or 0) + MARGIN_M:
                        bad.append(tag + ': another NameId observed within the margin')
            elif ml == 'territory-base':
                sc = (r.get('sapphireCandidate') or {}).get('bnpcNameId')
                if o.get('nameIds') != [nid] or sc != nid:
                    bad.append(tag + ': territory-base needs one observed NameId equal to the Sapphire candidate')
            else:
                bad.append(tag + ': bound with matchLevel %r' % ml)
        else:
            if r.get('bnpcNameId') is not None or r.get('name') is not None:
                bad.append(tag + ': non-bound row carries bnpcNameId/name')
        if (r['questBattleId'], r['levelRow']) in CONFLICT_ROWS:
            if st != 'bound' or r.get('bnpcNameId') != 30:
                bad.append(tag + ': QB15/18/29 golem must be bound to BNpcName 30 (750 is the script talk name)')
        if sh is not None:
            lv = sh['levels'].get(r['levelRow'])
            if lv is None:
                if st == 'bound':
                    bad.append(tag + ': no TC Level row')
            else:
                if r['bnpcBaseId'] and int(lv['Object']) != r['bnpcBaseId']:
                    bad.append(tag + ': TC Level.Object %s != base %s' % (lv['Object'], r['bnpcBaseId']))
                pos = [round(float(lv['X']), 3), round(float(lv['Y']), 3), round(float(lv['Z']), 3)]
                if r.get('position') != pos:
                    bad.append(tag + ': position differs from TC Level row')
                if r['questBattleId'] not in ARENA and r.get('role') != 'ally-enpc':
                    if int(lv['Territory']) != r['battleTerritoryTypeId']:
                        bad.append(tag + ': TC Level.Territory %s != %s' % (lv['Territory'], r['battleTerritoryTypeId']))
                    if int((sh['tt'].get(r['battleTerritoryTypeId']) or {}).get('QuestBattle') or 0) != r['questBattleId']:
                        bad.append(tag + ': TerritoryType.QuestBattle mismatch')
            for k_id, k_name in (('bnpcNameId', 'name'), ('candidateNameId', 'candidateName')):
                if r.get(k_id):
                    t = (sh['names'].get(r[k_id]) or {}).get('Column0')
                    if not t or t != r.get(k_name):
                        bad.append(tag + ': %s %s TC text %r != %r' % (k_id, r[k_id], t, r.get(k_name)))
    for c in doc.get('resolvedConflicts') or []:
        if c.get('bound') != 30 or c.get('scriptTalkName', {}).get('bnpcNameId') != 750:
            bad.append('resolvedConflicts QB%s wrong' % c.get('questBattleId'))
    if len(doc.get('resolvedConflicts') or []) != 3:
        bad.append('resolvedConflicts must list QB15, QB18, QB29')
    return bad


def rescan(doc):
    bad = []
    obs = doc['observations']
    want = {int(k): v for k, v in obs.items()}
    zones = {r['battleTerritoryTypeId'] for r in doc['rows']}
    sets = collections.defaultdict(set)
    found = 0
    with gzip.open(AKU, 'rt', encoding='utf-8') as f:
        for line in f:
            o = json.loads(line)
            if o.get('zone_id') in zones:
                sets[(o['zone_id'], int(o['base_id']))].add(int(o['nid']))
            w = want.get(o['id'])
            if w is not None:
                found += 1
                if (w['uuid'], w['base'], w['nid'], w['zone']) != (o['uuid'], int(o['base_id']), int(o['nid']), o['zone_id']) or \
                        abs(w['x'] - o['x']) > 0.002 or abs(w['z'] - o['z']) > 0.002:
                    bad.append('observation %s differs from the gz' % o['id'])
    if found != len(want):
        bad.append('only %d of %d stored observations found in the gz' % (found, len(want)))
    for r in doc['rows']:
        if r.get('role') == 'ally-enpc':
            continue
        s = sorted(sets.get((r['battleTerritoryTypeId'], r['bnpcBaseId']), set()))
        if s != r['observed']['nameIds']:
            bad.append('QB%d %s: observed NameIds %s, gz %s' % (r['questBattleId'], r['param'], r['observed']['nameIds'], s))
    return bad


def selftest(doc, sh):
    def first(pred):
        return next(i for i, r in enumerate(doc['rows']) if pred(r))
    muts = []
    i = first(lambda r: r['status'] == 'bound' and r['matchLevel'] == 'position')
    muts.append(('wrong name text', lambda d: d['rows'][i].__setitem__('name', d['rows'][i]['name'] + 'X')))
    muts.append(('wrong base', lambda d: d['rows'][i].__setitem__('bnpcBaseId', d['rows'][i]['bnpcBaseId'] + 1)))
    j = first(lambda r: r['questBattleId'] == 57 and r['param'] == 'INIT_POP_3_THM_01')
    muts.append(('QB57 conflict row marked bound', lambda d: d['rows'][j].update(status='bound', bnpcNameId=68, name=(sh['names'][68]['Column0'] if sh else 'x'), matchLevel='territory-base')))
    k = first(lambda r: r['questBattleId'] == 15 and r['levelRow'] == 3869528)
    muts.append(('QB15 bound to 750', lambda d: d['rows'][k].update(bnpcNameId=750, name='？？？？')))
    muts.append(('nameplate claimed', lambda d: d['rows'][i].__setitem__('nameplateCheck', 'seen')))
    muts.append(('distance tampered', lambda d: d['rows'][i]['observed'].__setitem__('nearestDistanceM', 9.0)))
    m = first(lambda r: r['questBattleId'] == 87 and r['status'] == 'candidate')
    muts.append(('QB87 inferred arena bound', lambda d: d['rows'][m].update(status='bound', bnpcNameId=d['rows'][m]['candidateNameId'], name=d['rows'][m]['candidateName'], candidateNameId=None, candidateName=None, matchLevel='position')))
    fails = 0
    for label, f in muts:
        d = copy.deepcopy(doc)
        f(d)
        caught = bool(check(d, sh))
        print('selftest %-34s %s' % (label, 'caught' if caught else 'MISSED'))
        fails += not caught
    return fails


def main():
    path = sys.argv[sys.argv.index('--file') + 1] if '--file' in sys.argv else DATA
    with open(path, encoding='utf-8') as f:
        doc = json.load(f)
    sh = None if '--no-sheets' in sys.argv else sheets()
    bad = check(doc, sh)
    if '--rescan' in sys.argv:
        bad += rescan(doc)
    c = collections.Counter((r['role'], r['status']) for r in doc['rows'])
    print('rows %d %s' % (len(doc['rows']), dict(sorted(c.items()))))
    for b in bad[:50]:
        print('ISSUE', b)
    rc = 1 if bad else 0
    if '--selftest' in sys.argv:
        rc |= 1 if selftest(doc, sh) else 0
    print('issues %d -> %s' % (len(bad), 'OK' if rc == 0 else 'FAIL'))
    return rc


if __name__ == '__main__':
    raise SystemExit(main())
