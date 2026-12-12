"""E27 lane gap-data-2 checker: validate data/original-client/quests/e27-gap-data-2/ against local TC sheets and repo data.

Read-only. Engineering check only: it proves the cited sheet rows / client-script facts exist and agree, never client behaviour.
Checks per resolved quest file:
  sheet     Quest Name verbatim + Id (nativeId); every added/changed actor is a QuestListenerParams listener of its sequence
  names     ENpcResident Singular / EObjName / BNpcName Column0 verbatim for every id this lane writes
  level     every Level row cited: Object, Territory, Type and position (0.01)
  script    every scene id exists in data/story/scenes/<id>.json; a startsQuestBattle scene calls YesNoQuestBattle and the
            QUESTBATTLE0 define equals the battle id; defines cited (AETHERYTE0, ITEM0, SEQ_0_ACTOR0_LQ) match
  gate      the resolved gate text is gone from definition.gates; register entries agree with the files
  quest     specific: 65645 counters from IsAcceptEvent / GetEventItems and the intro scene-content rules of build_intro_tour.py;
            65959 AkuTrack observation (optional, --aku); 66751 / 66260 layout instance in data/original-client/npcs/<T>.json
Open entries: no definition file, name verbatim.
Usage: python -I -B -X utf8 check_gap_data_2.py [--defs <this folder>] [--repo-root <repo>] [--merged] [--aku]
Exit 0 = no error.
"""
import argparse
import gzip
import json
import math
import re
import sys
from pathlib import Path

INSTALL_EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
QUEST_SCHEMA = 'state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml'
LEVEL_SCHEMA = 'tools/engine_route/town_schemas/Level.yml'
ENPC_SCHEMA = 'tools/engine_route/town_schemas/ENpcResident.yml'
AKU = 'work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz'
RESOLVED_GATE = {
    65645: 'deliver-item target 8 not placed',
    65697: 'steps [3] have no scene mapping',
    65959: 'kill target BNpcBase 130 has no BNpcName',
    66005: 'steps [4] have no scene mapping',
    66260: 'steps [3] have no scene mapping',
    66751: 'receiver ENpc 2003023 (莊園大門) is not in the placement files (territory 148)',
}
# (level row, object, territory, type, position)
LEVELS = {
    65645: [(3693860, 8, 129, 12, (-84.001, 20.777, 0.034))],
    65959: [(5607530, 130, 153, 9, (93.226, 22.141, 178.035))],
    66260: [(3853930, 1002998, 152, None, (-283.916, 12.378, -39.365))],
    66751: [(4515177, 2003023, 148, 45, (-576.115, 68.156, 69.422))],
}


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


class Sheets:
    def __init__(self, repo, exd=INSTALL_EXD):
        sys.path.insert(0, str(Path(repo) / 'tools' / 'story'))
        import _msq_schema as S   # noqa: E402
        self.S, self.repo, self.exd = S, Path(repo), Path(exd)

    def quest(self, ids):
        return self.S.read(self.exd, 'Quest', self.repo / QUEST_SCHEMA, rows=set(ids))

    def level(self, ids):
        return self.S.read(self.exd, 'Level', self.repo / LEVEL_SCHEMA, rows=set(ids))

    def enpc(self, ids):
        return {k: v['Singular'] for k, v in self.S.read(self.exd, 'ENpcResident', self.repo / ENPC_SCHEMA, rows=set(ids), want={'Singular'}).items()}

    def col0(self, sheet, ids):
        return {k: v['Column0'] for k, v in self.S.read(self.exd, sheet, None, rows=set(ids), want={'Column0'}).items()}


def listeners(qrow):
    out = []
    for i in range(64):
        who = qrow.get('QuestListenerParams[%d].Listener' % i)
        if who:
            out.append((i, who, qrow['QuestListenerParams[%d].ActorSpawnSeq' % i]))
    return out


def methods(story, scene):
    sc = next((s for s in story['scenes'] if s['scene'] == scene), None)
    return None if sc is None else [x.get('method') for x in sc['steps']]


def defines(story):
    return {k: v.get('value') for k, v in story['defines'].items()}


def check(defs_dir, repo, merged=False, aku=False, sheets=None):
    errors, notes = [], []
    E = errors.append
    defs_dir, repo = Path(defs_dir), Path(repo)
    sheets = sheets or Sheets(repo)
    reg = jload(defs_dir / 'register.json')
    playable = {q['questId'] for q in jload(repo / 'data/original-client/quests/playable.json')['quests']}
    status = {e['id']: e for e in jload(repo / 'work/codex/arr-base/quest-status.json')} if (repo / 'work/codex/arr-base/quest-status.json').exists() else None
    # ---- selection
    if status is not None:
        pat = re.compile(r'no scene mapping|no BNpcName|spawn group|not placed|placement', re.I)
        sel = sorted(i for i, e in status.items() if e['status'] != '等實機' and pat.search(e['reason']))
        if [q for n, q in enumerate(sel) if n % 6 == 1] != reg['slice']:
            E('register slice != recomputed selection (slice 2 of 6)')
    files = sorted(int(p.stem) for p in defs_dir.glob('[0-9]*.json'))
    res_ids = [r['questId'] for r in reg['resolved']]
    open_ids = [o['questId'] for o in reg['open']]
    cov_ids = [c['questId'] for c in reg['covered']]
    if files != sorted(res_ids):
        E('definition files %s != register resolved %s' % (files, sorted(res_ids)))
    if sorted(res_ids + open_ids + cov_ids) != sorted(reg['slice']):
        E('resolved + open + covered != slice')
    for c in reg['covered']:
        hit = [p for p in (repo / 'work/e27/lanes').glob('*/*.patch') if ('+++ b/' + c['file']) in p.read_text(encoding='utf-8', errors='replace')]
        if not hit:
            E('covered %d: no lane patch creates %s' % (c['questId'], c['file']))
    qrows = sheets.quest(res_ids + open_ids)
    # ---- open
    for o in reg['open']:
        if (defs_dir / ('%d.json' % o['questId'])).exists():
            E('OPEN %d has a definition file' % o['questId'])
        if qrows.get(o['questId'], {}).get('Name') != o['name']:
            E('OPEN %d name not verbatim' % o['questId'])
        if not o.get('live') or not o.get('missing'):
            E('OPEN %d lacks missing / live' % o['questId'])
    # ---- resolved
    for qid in res_ids:
        doc = jload(defs_dir / ('%d.json' % qid))
        q, row = doc['definition'], qrows.get(qid)
        story = jload(repo / ('data/story/scenes/%d.json' % qid))
        dfn = defines(story)
        if row is None or row['Name'] != doc['name'] or row['Name'] != q['name'] or row['Id'] != doc['nativeId'] or q['questId'] != qid:
            E('%d: name/nativeId not verbatim from the Quest sheet' % qid)
        if not doc.get('closed') or not doc.get('closedBecause'):
            E('%d: must stay closed with reasons' % qid)
        if qid in playable and not merged:
            E('%d: already in playable.json' % qid)
        if RESOLVED_GATE[qid] in q.get('gates', []):
            E('%d: resolved gate still present' % qid)
        if doc['missingDatum']['gate'] != RESOLVED_GATE[qid]:
            E('%d: missingDatum.gate differs from the baseline gate' % qid)
        if status is not None and RESOLVED_GATE[qid] not in status[qid]['reason']:
            E('%d: baseline reason does not contain the resolved gate' % qid)
        lis = listeners(row)
        enpc_ids, eobj_ids = set(), set()
        for st in q['steps']:
            for it in st.get('interactions', []):
                sc = it.get('headScene')
                for pp in it.get('playPlan', []):
                    if methods(story, pp['scene']) is None:
                        E('%d seq %d: scene %s not in the decoded script' % (qid, st['seq'], pp['scene']))
                if it.get('e27Basis'):     # added by this lane
                    if not any(w == it['actorId'] and s == st['seq'] for _, w, s in lis):
                        E('%d seq %d: actor %d is not a listener of that sequence' % (qid, st['seq'], it['actorId']))
                    (enpc_ids if it['actorId'] < 2000000 else eobj_ids).add(it['actorId'])
                qb = it.get('startsQuestBattle')
                if qb:
                    if 'YesNoQuestBattle' not in (methods(story, sc) or []):
                        E('%d seq %d: scene %s starts QB %s but has no YesNoQuestBattle' % (qid, st['seq'], sc, qb['questBattleId']))
                    if dfn.get('QUESTBATTLE0') != qb['questBattleId']:
                        E('%d: QUESTBATTLE0 %s != %s' % (qid, dfn.get('QUESTBATTLE0'), qb['questBattleId']))
            for t in st.get('targetEnpc', []):
                enpc_ids.add(t['enpcBaseId'])
        names = sheets.enpc(enpc_ids)
        for st in q['steps']:
            for it in st.get('interactions', []):
                if it.get('e27Basis') and it['actorId'] in names and names[it['actorId']] != it['actorName']:
                    E('%d: actor %d name %r != sheet %r' % (qid, it['actorId'], it['actorName'], names[it['actorId']]))
            for t in st.get('targetEnpc', []):
                if t['enpcBaseId'] in names and names[t['enpcBaseId']] != t['name']:
                    E('%d: target %d name not verbatim' % (qid, t['enpcBaseId']))
        # every QB-prompt scene is claimed once
        claimed = [(st['seq'], it['headScene']) for st in q['steps'] for it in st.get('interactions', []) if it.get('startsQuestBattle')]
        if len({s for _, s in claimed}) != len(claimed):
            E('%d: a quest-battle scene is claimed twice %s' % (qid, claimed))
        # levels
        want = LEVELS.get(qid, [])
        if want:
            lv = sheets.level([w[0] for w in want])
            for rid, obj, terr, typ, pos in want:
                r = lv.get(rid)
                if r is None or r['Object'] != obj or r['Territory'] != terr or (typ is not None and r['Type'] != typ) \
                        or any(abs(a - b) > 0.01 for a, b in zip((r['X'], r['Y'], r['Z']), pos)):
                    E('%d: Level %d disagrees with the sheet' % (qid, rid))
        # scene-map edits refer to real listeners / scenes
        for ed in doc.get('sceneMapEdits', []):
            if ed['op'] == 'addInteraction':
                if (ed['listenerRow'], ed['actorId'], ed['sequence']) not in lis:
                    E('%d: sceneMapEdits listenerRow %s not (%s, seq %s)' % (qid, ed['listenerRow'], ed['actorId'], ed['sequence']))
                if dfn.get(ed['define']) != ed['actorId']:
                    E('%d: define %s != %s' % (qid, ed['define'], ed['actorId']))
                if ed.get('startsQuestBattle') and 'YesNoQuestBattle' not in (methods(story, ed['headScene']) or []):
                    E('%d: edit scene %s has no YesNoQuestBattle' % (qid, ed['headScene']))
        qbe = doc.get('questBattleEntry')
        if qbe and not any(st['seq'] == qbe['seq'] and it['actorId'] == qbe['actorId'] and it['headScene'] == qbe['scene']
                           for st in q['steps'] for it in st.get('interactions', [])):
            E('%d: questBattleEntry does not match the definition' % qid)
        # ---- quest-specific
        if qid == 65645:
            s1 = next(s for s in q['steps'] if s['seq'] == 1)
            if not any(w == 8 and s == 1 for _, w, s in lis) or dfn.get('AETHERYTE0') != 8 or dfn.get('ITEM0') != doc['introTourRow']['item']['eventItemId']:
                E('65645: aetheryte listener / AETHERYTE0 / ITEM0 mismatch')
            nib = {}
            for x in story['hooks']['IsAcceptEvent']['steps']:
                m = re.search(r'p3 == (\w+) and 1 <= p1:GetQuest(UI8[A-F][LH])\(', x.get('condition') or '')
                if m and 'SEQ_1' in x['condition']:
                    nib[m.group(1)] = m.group(2)
            ir = doc['introTourRow']
            if nib != {'AETHERYTE0': ir['aetheryte']['counter'], 'ACTOR1': ir['merchant']['counter'], 'ACTOR2': ir['guild']['counter']}:
                E('65645: counters %s disagree with IsAcceptEvent' % nib)
            if dfn['ACTOR1'] != ir['merchant']['enpcBaseId'] or dfn['ACTOR2'] != ir['guild']['enpcBaseId']:
                E('65645: merchant / guild ids')
            gei = json.dumps(story['hooks']['GetEventItems']['steps'][1])
            if 'SEQ_1' not in story['hooks']['GetEventItems']['steps'][1]['condition'] or 'GetQuest%s' % ir['item']['counter'] not in gei:
                E('65645: item counter')
            todo = {t['index']: t['counter'] for t in s1['todos']}
            if todo != {0: ir['aetheryte']['counter'], 1: ir['merchant']['counter'], 2: ir['guild']['counter']}:
                E('65645: ToDo counters')
            if ir['merchant']['name'] not in s1['todos'][1]['text']:
                E('65645: merchant ToDo text does not name the merchant')
            sc = ir['scenes']
            if not ('QuestOffer' in methods(story, sc['offer']) and 'QuestAccepted' in methods(story, sc['accept'])
                    and methods(story, sc['aetheryte'][0]) == ['Wait', 'return'] and 'ScreenImage' in methods(story, sc['aetheryte'][1])
                    and 'NpcTrade' in methods(story, sc['trade']) and 'QuestReward' in methods(story, sc['report'])
                    and 'Talk' in methods(story, sc['guild'][0]) and 'NpcTrade' not in methods(story, sc['guild'][0])):
                E('65645: intro scene plan fails the build_intro_tour.py content rules')
            nm = sheets.enpc([ir['guild']['enpcBaseId'], ir['merchant']['enpcBaseId'], ir['issuer']['enpcBaseId'], ir['receiver']['enpcBaseId']])
            for k in ('guild', 'merchant', 'issuer', 'receiver'):
                if nm.get(ir[k]['enpcBaseId']) != ir[k]['name']:
                    E('65645: %s name not verbatim' % k)
        if qid == 65959:
            kb = doc['killBinding']
            if sheets.col0('BNpcName', [kb['bnpcNameId']]).get(kb['bnpcNameId']) != kb['name']:
                E('65959: BNpcName %d != %s' % (kb['bnpcNameId'], kb['name']))
            if sum(1 for _, w, s in lis if w == 130 and s == 7) != 2:
                E('65959: expected two listeners BNpcBase 130 at seq 7')
            ks = [k for st in q['steps'] for k in st['kills'] if k['bnpcBaseId'] == 130]
            if not ks or any(k['bnpcNameId'] != kb['bnpcNameId'] or k['name'] != kb['name'] for k in ks):
                E('65959: kills not bound')
            if aku:
                p = repo / AKU
                if not p.exists():
                    notes.append('AkuTrack catalogue absent: observation test skipped')
                else:
                    near, total = [], 0
                    with gzip.open(p, 'rt', encoding='utf-8') as f:
                        for line in f:
                            if '"base_id":"130"' not in line:
                                continue
                            o = json.loads(line)
                            if o['zone_id'] == 153 and o['nid'] == kb['bnpcNameId']:
                                total += 1
                                near.append(math.hypot(o['x'] - 93.226, o['z'] - 178.035))
                    if not near or min(near) > 1.0 or max(near) > 12.5:
                        E('65959: AkuTrack observation test failed (%d rows, %s)' % (total, near))
                    notes.append('65959 AkuTrack: %d rows of base 130 / nid %d in zone 153, nearest %.1f m, farthest %.1f m' % (total, kb['bnpcNameId'], min(near), max(near)))
        if qid == 66751:
            if sheets.col0('EObjName', [2003023]).get(2003023) != q['receiver']['name']:
                E('66751: EObjName 2003023 not verbatim')
            eo = [e for e in jload(repo / 'data/original-client/npcs/148.json')['eobjs'] if e['eobjBaseId'] == 2003023]
            if not eo or eo[0]['instanceId'] != q['receiver']['instanceId'] or eo[0]['layer'] != q['receiver']['layer']:
                E('66751: npcs/148.json eobj instance / layer mismatch')
            if not any(w == 2003023 and s == 255 for _, w, s in lis):
                E('66751: 2003023 is not the seq-255 listener')
        if qid == 66260:
            if dfn.get('SEQ_0_ACTOR0_LQ') != 90 or 'QuestAccepted' not in methods(story, 90):
                E('66260: scene 90 is not the accept scene')
            if any(it['headScene'] == 90 for st in q['steps'] if st['seq'] != 0 for it in st['interactions']):
                E('66260: scene 90 still used outside seq 0')
            n = [x for x in jload(repo / 'data/original-client/npcs/152.json')['npcs'] if x['enpcBaseId'] == 1002998]
            if not n or n[0]['instanceId'] != 3853930 or 66260 not in n[0]['spawn']['questIds']:
                E('66260: npcs/152.json placement of 1002998 mismatch')
    # register agrees with files
    for r in reg['resolved']:
        doc = jload(defs_dir / ('%d.json' % r['questId']))
        if r['name'] != doc['name'] or r['label'] != doc['missingDatum']['label'] or r['closedBecause'] != doc['closedBecause']:
            E('register entry %d disagrees with its file' % r['questId'])
    return errors, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--defs', default=str(Path(__file__).resolve().parent))
    ap.add_argument('--repo-root', default='D:/Download/remake')
    ap.add_argument('--merged', action='store_true')
    ap.add_argument('--aku', action='store_true', help='also scan the AkuTrack catalogue (104 MB gz) for the 65959 observation')
    ap.add_argument('--exd', default=str(INSTALL_EXD), help='named_tables/exd folder of the installed TC client (read-only)')
    a = ap.parse_args()
    errors, notes = check(a.defs, a.repo_root, merged=a.merged, aku=a.aku, sheets=Sheets(a.repo_root, a.exd))
    for n in notes:
        print('note:', n)
    for e in errors:
        print('ERROR:', e)
    reg = jload(Path(a.defs) / 'register.json')
    print('%d resolved, %d open, %d covered; %d errors' % (len(reg['resolved']), len(reg['open']), len(reg['covered']), len(errors)))
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
