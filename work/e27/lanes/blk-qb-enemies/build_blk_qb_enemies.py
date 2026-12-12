"""Lane blk-qb-enemies: bind 2.x quest-battle enemy (and scripted ally) placements to BNpcName rows.

Writes ONLY to --out (default: the lane's stage/ tree). Reads, read-only:
  data/original-client/quest-battles/<id>.json            layout (Level row, BNpcBase, Sapphire REF name candidate)
  TC sheets TerritoryType, QuestBattle, Level, BNpcName, BNpcBase (D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd via work/quest-data/common.py)
  data/story/quests/quests/<quest>.json                   local TC quest text export (name string hit, corroboration only)
  work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz
      AkuTrack public object observations (international client, 2025-12..2026-12; REF-observation tier, TW_7_3_verified false).
      zone_id = TerritoryType id, base_id = BNpcBase, nid = BNpcName. Independent of the Sapphire 3.3 layout.

Rule (see STATUS.md): a row is `bound` when the TC BNpcName text is non-empty and either
  position   : the nearest observation of the same BNpcBase in the battle territory lies within POS_M of the TC Level row,
               and no observation of another NameId lies within (nearest + MARGIN_M); or
  territory-base : every observation of that base in the battle territory carries one NameId AND it equals the Sapphire candidate
               (two independent sources agree) and no observation of another NameId is near the row.
nameplateCheck stays OPEN for every row (nothing was seen in the TC client).

Usage: venv python -I -B -X utf8 build_blk_qb_enemies.py [--out DIR]
"""
import collections
import glob
import gzip
import hashlib
import json
import math
import os
import re
import sys

ROOT = 'D:/Download/remake'
sys.path.insert(0, os.path.join(ROOT, 'work', 'quest-data'))
import common as C  # noqa: E402  (sheet reader only)

QB_DIR = os.path.join(ROOT, 'data', 'original-client', 'quest-battles')
AKU = os.path.join(ROOT, 'work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz')
AKU_REL = 'work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz'
QTEXT = os.path.join(ROOT, 'data', 'story', 'quests', 'quests')
OUT_REL = 'data/original-client/quest-battles/blk-qb-enemies/enemy-bindings.json'
POS_M = 5.0
MARGIN_M = 1.0
HELPER_RE = re.compile(r'KEEP_TARGETING|NOTAR|BAIT|LCUT_POS|SHUKUCHI|TOUMEI|RAITON|COMPA|DUMMY|MARKER|POS_|DAMAGE_RANGE|CENTER_OF_ROOM|THUNDER_BALL|EXPLOSION')
# QB87 / QB88 are not in the project files and no TerritoryType row has QuestBattle 87/88 (plan section 4.4); their arenas are
# inferred from the observation zone below (TerritoryType 368 r1f1_battle / 369 w1d2_battle).
EXTRA_QB = {87: 368, 88: 369}


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def qparams(qrow):
    i = 0
    while 'QuestBattleParams[%d].ScriptInstruction' % i in qrow:
        n, v = qrow['QuestBattleParams[%d].ScriptInstruction' % i], qrow['QuestBattleParams[%d].ScriptValue' % i]
        if n:
            yield n, int(v)
        i += 1


def quest_text(qid):
    p = os.path.join(QTEXT, '%d.json' % qid)
    if not os.path.exists(p):
        return ''
    return json.dumps(load(p), ensure_ascii=False)


def main():
    out_root = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(ROOT, 'work/e27/lanes/blk-qb-enemies/stage')
    tt = C.rd('TerritoryType')
    qbs = C.rd('QuestBattle')
    names = C.S.read(C.EXD, 'BNpcName', None)
    bases = C.S.read(C.EXD, 'BNpcBase', None)
    levels = C.S.read(C.EXD, 'Level', C.SCHEMAS['Level'])
    qb_terr = {}
    for t, r in tt.items():
        if r.get('QuestBattle'):
            qb_terr.setdefault(int(r['QuestBattle']), []).append(int(t))

    def nm(i):
        return (names.get(int(i)) or {}).get('Column0') if i else None

    def model_chara(b):
        r = bases.get(int(b)) or {}
        for k in ('ModelChara', 'Column5'):
            if k in r:
                return r[k]
        return None

    # ---- placements --------------------------------------------------------------------------------------
    rows = []
    files = {}
    for p in sorted(glob.glob(os.path.join(QB_DIR, '*.json'))):
        stem = os.path.basename(p)[:-5]
        if not stem.isdigit() or int(stem) >= 1000:
            continue            # 5060/5061/5063 are InstanceContent (out of scope); non-numeric files are not battles
        files[int(stem)] = (p, load(p))
    for qb, (p, d) in sorted(files.items()):
        quest_ids = [int(d['quest']['id'])] if isinstance(d.get('quest'), dict) and d['quest'].get('id') else []
        for role, key in (('enemy', 'enemies'), ('ally', 'allies')):
            for e in (d.get(key) or {}).get('layout') or []:
                nc = e.get('nameCandidate') or {}
                rows.append(dict(qb=qb, file=os.path.relpath(p, ROOT).replace('\\', '/'), role=role if e.get('bnpcBaseId') else role + '-enpc', param=e['param'],
                                 levelRow=int(e['levelRow']), base=int(e.get('bnpcBaseId') or 0), terr=int(e.get('territoryTypeId') or 0),
                                 wave=e.get('wave'), sap=int(nc.get('bnpcNameId') or 0), sapTier=nc.get('tier'), quests=quest_ids))
    for qb, arena in EXTRA_QB.items():
        for n, v in qparams(qbs[qb]):
            lv = levels.get(v)
            if lv is not None and int(lv.get('Type') or 0) == 9:
                rows.append(dict(qb=qb, file='TC QuestBattle sheet row %d (not in project files)' % qb, role='enemy', param=n, levelRow=v,
                                 base=int(lv['Object']), terr=arena, wave=None, sap=0, sapTier=None, quests=[], arenaInferred=True))

    # quest ids per QB from the TC sheet when the file has none
    for r in rows:
        q = int((qbs.get(r['qb']) or {}).get('Quest') or 0)
        r['sheetQuest'] = q

    zones = {r['terr'] for r in rows}
    # ---- observations (one pass over the gz) --------------------------------------------------------------
    obs = collections.defaultdict(list)
    h = hashlib.sha256()
    with open(AKU, 'rb') as fb:
        for chunk in iter(lambda: fb.read(1 << 20), b''):
            h.update(chunk)
    with gzip.open(AKU, 'rt', encoding='utf-8') as f:
        for line in f:
            o = json.loads(line)
            z = o.get('zone_id')
            if z in zones:
                obs[(z, int(o['base_id']))].append(dict(
                    id=o['id'], uuid=o['uuid'], zone=z, map=o.get('map_id'), base=int(o['base_id']), nid=int(o['nid']),
                    x=round(o['x'], 3), y=round(o['y'], 3), z=round(o['z'], 3), lastSeen=o.get('last_seen_at'),
                    en=(o.get('extra') or {}).get('Singular_en'), recordSha256=o.get('_source_game_record_sha256'), sourceClass=o.get('_source_class')))

    used = {}
    out_rows = []
    counts = collections.Counter()
    for r in rows:
        lv = levels.get(r['levelRow'])
        pos = [round(float(lv['X']), 3), round(float(lv['Y']), 3), round(float(lv['Z']), 3)] if lv else None
        lv_ok = bool(lv) and int(lv['Object']) == r['base']
        S = [] if r['role'].endswith('-enpc') else obs.get((r['terr'], r['base']), [])
        nids = sorted({o['nid'] for o in S})
        ranked = sorted(S, key=lambda o: math.dist(pos, (o['x'], o['y'], o['z']))) if pos else []
        near = ranked[0] if ranked else None
        dnear = round(math.dist(pos, (near['x'], near['y'], near['z'])), 2) if near else None
        contra = None
        if near:
            for o in ranked[1:]:
                if o['nid'] != near['nid'] and math.dist(pos, (o['x'], o['y'], o['z'])) <= dnear + MARGIN_M:
                    contra = o
                    break
        sap = r['sap']
        level = 'none'
        bound_id = None
        notes = []
        status = 'open'
        if r['role'].endswith('-enpc'):
            notes.append('ENpc placement (Level.Object %s is an ENpcBase, not a BattleNPC): no BNpcName binding applies' % (lv['Object'] if lv else '-'))
        elif not lv_ok:
            notes.append('TC Level row missing or Level.Object != BNpcBase')
        elif near is not None and dnear <= POS_M and contra is None and near['nid'] and nm(near['nid']):
            level, bound_id = 'position', near['nid']
            if r.get('arenaInferred'):
                status = 'candidate'
                notes.append('observation zone %d differs from TC Level.Territory %s (empty TerritoryType row); arena INFERRED' % (r['terr'], lv.get('Territory')))
            else:
                status = 'bound'
            if sap and sap != bound_id:
                notes.append('Sapphire 3.3 REF candidate %d %r superseded by the at-placement observation' % (sap, nm(sap)))
        elif near is not None and len(nids) == 1 and nids[0] and nids[0] == sap and nm(sap) and contra is None:
            level, bound_id, status = 'territory-base', sap, 'bound'
            if r.get('arenaInferred'):
                status = 'candidate'
        elif near is not None and contra is not None and dnear <= POS_M:
            notes.append('observations of different NameIds within %.1f m of the row: not separable' % MARGIN_M)
        elif near is not None and len(nids) == 1 and nids[0] and not sap and nm(nids[0]):
            level, bound_id, status = 'territory-base', nids[0], 'candidate'
            notes.append('single observed NameId for this base in the battle territory, but no observation within %.0f m and no second source' % POS_M)
        elif sap and nm(sap) and (not nids or sap in nids):
            status = 'candidate'
            notes.append('Sapphire REF only' if not nids else 'base observed with several NameIds; none near this row')
        elif sap and nids and sap not in nids:
            notes.append('Sapphire REF %d %r disagrees with observed NameIds %s and no observation is near this row' % (sap, nm(sap), nids))
        if near is not None and not near['nid']:
            notes.append('nearest observation carries NameId 0')
        empty = [n for n in nids if n and not nm(n)]
        if empty and status == 'open':
            notes.append('observed NameId(s) %s have empty TC BNpcName text (helper or untargetable actor; INFERRED); nothing to display' % empty)
        if not S and status == 'open' and not sap:
            notes.append('no observation of this base in the battle territory and no Sapphire candidate' if not r['role'].endswith('-enpc') else 'ENpc row: observations not looked up')
        if bound_id and not nm(bound_id):
            status, notes = 'open', notes + ['TC BNpcName text empty for %d' % bound_id]
        helper = bool(HELPER_RE.search(r['param'])) or str(model_chara(r['base'])) == '480'
        tc_name = nm(bound_id) if bound_id else None
        qtext = ''.join(quest_text(q) for q in (r['quests'] or ([r['sheetQuest']] if r['sheetQuest'] else [])))
        refs = [o['id'] for o in ranked[:3]]
        for o in ranked[:3]:
            used[o['id']] = o
        counts[(r['role'], status, level)] += 1
        out_rows.append(dict(
            questBattleId=r['qb'], role=r['role'], param=r['param'], levelRow=r['levelRow'], bnpcBaseId=r['base'],
            battleTerritoryTypeId=r['terr'], levelTerritory=int(lv['Territory']) if lv else None, position=pos, wave=r['wave'],
            bnpcNameId=bound_id if status == 'bound' else None,
            name=tc_name if status == 'bound' else None,
            candidateNameId=bound_id if status == 'candidate' else (sap if status == 'candidate' else None),
            candidateName=(tc_name if status == 'candidate' and bound_id else (nm(sap) if status == 'candidate' and sap else None)),
            status=status, matchLevel=level, nameplateCheck='OPEN',
            sapphireCandidate=dict(bnpcNameId=sap, name=nm(sap), tier='REF (Sapphire 3.3 layout via %s)' % r['file']) if sap else None,
            observed=dict(nameIds=nids, count=len(S), nearestId=near['id'] if near else None, nearestNameId=near['nid'] if near else None,
                          nearestDistanceM=dnear, observationIds=refs),
            questTextHit=bool(tc_name or (sap and nm(sap))) and ((tc_name or nm(sap)) in qtext),
            helperLike=helper,
            evidence=dict(placement='MEASURED-local TC Level row %d (Object %s, Territory %s)' % (r['levelRow'], lv['Object'] if lv else '-', lv['Territory'] if lv else '-'),
                          base='MEASURED-local TC BNpcBase %d ModelChara %s (kept separate from the name)' % (r['base'], model_chara(r['base'])),
                          name='MEASURED-local TC BNpcName row text' if tc_name else None,
                          observation='REF-observation AkuTrack (international client; TW_7_3_verified false)' if S else None),
            evidenceTier=('MEASURED-local TC Level + TC BNpcName text; name REF-observation AkuTrack (%s)%s' % (level, '; Sapphire 3.3 REF agrees' if sap and sap == bound_id else ('' if not sap else '; Sapphire 3.3 REF differs'))) if bound_id else ('REF Sapphire 3.3 candidate only' if sap else 'none'),
            evidencePaths=['TC Level row %d' % r['levelRow'], r['file']] + (['%s ids %s' % (AKU_REL, refs)] if refs else []),
            notes=notes, source=r['file']))

    resolved = []
    for qb, lvr in ((15, 3869528), (18, 3872242), (29, 4082418)):
        row = next(x for x in out_rows if x['questBattleId'] == qb and x['levelRow'] == lvr)
        resolved.append(dict(questBattleId=qb, levelRow=lvr, bound=row['bnpcNameId'], boundName=row['name'], matchLevel=row['matchLevel'],
                             nearestDistanceM=row['observed']['nearestDistanceM'], observations=row['observed']['count'],
                             scriptTalkName=dict(bnpcNameId=750, name=nm(750), source='TC QuestBattle param BNPC_NAME_01 (MEASURED-local); speaker label of MASKEDMAGUS_* rows (plan section 3)'),
                             nameId750ObservedInZone=any(o['nid'] == 750 for k, v in obs.items() if k[0] == row['battleTerritoryTypeId'] for o in v)))
    # QB53 (params not Level rows): record what the observation says about the territory, bind nothing
    t53 = (qb_terr.get(53) or [288])[0]
    qb53 = collections.Counter((k[1], o['nid']) for k, v in obs.items() if k[0] == t53 for o in v)
    doc = dict(
        schema='blk-qb-enemy-bindings/1',
        generatedBy='work/e27/lanes/blk-qb-enemies/build_blk_qb_enemies.py (lane); checker tools/quest-battles/blk_qb_enemies/check_blk_qb_enemies.py',
        consumer='Overlay keyed by (questBattleId, levelRow) for work/e26/tools/build_qb_bindings.py and the qb-1..qb-4 registers: '
                 'copy bnpcNameId/name/status/matchLevel. nameplateCheck is OPEN everywhere; whether the instance host gate accepts '
                 '`bound` without the client check is the integrator decision (READY.md).',
        statusRule='bound = TC BNpcName text non-empty AND (position: nearest same-base observation in the battle territory within %.0f m of the TC Level row, '
                   'no other NameId within +%.0f m; or territory-base: all same-base observations in the territory carry one NameId equal to the '
                   'Sapphire candidate). candidate = one source only, or arena inferred. open = no name, conflicting, or empty TC text.' % (POS_M, MARGIN_M),
        tiers=dict(placement='MEASURED-local TC Level', name='MEASURED-local TC BNpcName text', observation='REF-observation (AkuTrack, international)',
                   sapphire='REF (Sapphire 3.3 layout)', client='OPEN'),
        sources=dict(akutrack=AKU_REL, akutrackSha256=h.hexdigest(), sheets=str(C.EXD).replace('\\', '/'), qbFiles='data/original-client/quest-battles/<id>.json'),
        counts={'%s/%s/%s' % k: v for k, v in sorted(counts.items())},
        resolvedConflicts=resolved,
        qb53=dict(territoryTypeId=t53, note='18 INIT_(P_)POP params are not TC Level rows; per-param binding OPEN',
                  observedBaseName=[dict(bnpcBaseId=b, bnpcNameId=n, name=nm(n), count=c) for (b, n), c in sorted(qb53.items())]),
        qb8788Arena={'87': dict(territoryTypeId=368, name=tt[368]['Name'], cfc=int(tt[368]['ContentFinderCondition']),
                                basis='observations of the QB87 Level-row bases within a few m of the Level positions; TC Level.Territory 333 is an empty TerritoryType row (INFERRED)'),
                     '88': dict(territoryTypeId=369, name=tt[369]['Name'], cfc=int(tt[369]['ContentFinderCondition']),
                                basis='same, Level.Territory 334 empty (INFERRED)')},
        outOfScope=['5060', '5061', '5063 (InstanceContent, not QuestBattle; plan appendix C)'],
        rows=out_rows,
        observations={str(k): v for k, v in sorted(used.items())})
    path = os.path.join(out_root, OUT_REL)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print('wrote', path)
    for k, v in sorted(counts.items()):
        print(k, v)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
