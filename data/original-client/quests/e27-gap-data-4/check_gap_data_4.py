"""E27 lane gap-data-4 checker: validate data/original-client/quests/e27-gap-data-4/ against local data (read-only).

Engineering check only, never client behaviour. Sheet reads reuse tools/story/_msq_schema.py (as the e27 msq2x-24-25 checker does).
Event order uses work/e25c/tools/ev_order.py (IsAcceptEvent / IsAcceptDirectorResult of data/story/scenes/<id>.json).

  selection  register.selection reproduces the slice from work/codex/arr-base/quest-status.json
             (status != 等實機, reason regex IGNORECASE, sort by id, index % 6 == 3; same predicate as gap-data-1/2/5)
  tiling     register.tiling[qid] covers every decoded scene once in ascending order and its SEQ_n/DEFINE labels equal the
             IsAcceptEvent true branches in script order; each lane interaction plays scenes inside its own branch unit
  kills      kill edits: BNpcName verbatim, Level rows = Lua ENEMY defines, Level Object == BNpcBase, territory recorded,
             TerritoryType PlaceName recorded in the basis
  gates      gates == e25d gates with the logged replacements (every replacement / addition prefixed 'e27 gap-data-4: ')
  sheet      Quest row Name verbatim and Id == nativeId; ENpcResident Singular / EObjName verbatim for every lane interaction
  unchanged  every field outside the lane changes equals definitions-e25d.json (steps, interactions, gates, questBattles)
  scenes     every lane scene exists in the decoded client script; expectations hold: speaker key in a Talk text define,
             text keys present in that scene and in the quest text sheet, YesNoQuestBattle + QUESTBATTLE0 == id, empty handler,
             QuestAccepted
  branch     SEQ_n/DEFINE: an IsAcceptEvent true branch exists for (SEQ_n, DEFINE) and DEFINE == actorId;
             implicit: IsAcceptEvent has no branch for SEQ_n
  conflict   no two interactions of a quest claim the same head scene of a lane interaction
  battle     quest-battles/<id>.json belongs to the quest; quests with IsAcceptDirectorResult accept the result at the entry sequence
  closed     every quest keeps a non-empty gate list and is not in playable.json
  open       open entries: no definition file; candidate BNpcName rows verbatim; TerritoryType 155 PlaceName 63 == 庫爾札斯中央高地
Usage: python -I -B -X utf8 check_gap_data_4.py --defs <this folder> --repo-root <repo> [--json]
Exit 0 = no error.
"""
import argparse
import json
import re
import sys
from pathlib import Path

INSTALL_EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
QUEST_SCHEMA = 'state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml'
ENPC_SCHEMA = 'tools/engine_route/town_schemas/ENpcResident.yml'
LANE = 'e27-gap-data-4'
GP = 'e27 gap-data-4: '


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


class Sheets:
    def __init__(self, repo, exd=INSTALL_EXD):
        sys.path.insert(0, str(Path(repo) / 'tools' / 'story'))
        import _msq_schema as S  # noqa: E402
        self.S, self.repo, self.exd = S, Path(repo), Path(exd)

    def quest(self, ids):
        return self.S.read(self.exd, 'Quest', self.repo / QUEST_SCHEMA, rows=set(ids))

    def enpc(self, ids):
        return self.S.read(self.exd, 'ENpcResident', self.repo / ENPC_SCHEMA, rows=set(ids), want={'Singular'})

    def col0(self, sheet, ids):
        return {k: v['Column0'] for k, v in self.S.read(self.exd, sheet, None, rows=set(ids), want={'Column0'}).items()}

    def territory(self, ids):
        return self.S.read(self.exd, 'TerritoryType', None, rows=set(ids))

    def text(self, native):
        serial = int(native.rsplit('_', 1)[1])
        return {r.get('Column0', ''): r.get('Column1', '') for r in self.S.read(self.exd, 'quest/%03d/%s' % (serial // 100, native)).values()}


def served_capabilities(repo):
    src = (Path(repo) / 'src' / 'Reimagined.Runs' / 'ClientQuests.cs').read_text(encoding='utf-8')
    m = re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}', src)
    if not m:
        raise SystemExit('FrontServedCapabilities not found in ClientQuests.cs')
    return set(re.findall(r'"([^"]+)"', m.group(1)))


def seq_define(seq):
    return 'SEQ_FINISH' if seq == 255 else 'SEQ_%d' % seq


def strip_lane(q):
    q = json.loads(json.dumps(q))
    q.pop(LANE, None)
    for b in q.get('questBattles', []):
        b.pop('e27Entry', None)
    return q


def check(defs_dir, repo, sheets=None):
    defs_dir, repo = Path(defs_dir), Path(repo)
    errs, info = [], []
    E = errs.append
    sh = sheets or Sheets(repo)
    sys.path.insert(0, str(repo / 'work' / 'e25c' / 'tools'))
    import ev_order  # noqa: E402
    reg = jload(defs_dir / 'register.json')
    base = {q['questId']: q for q in jload(repo / 'data/original-client/quests/definitions-e25d.json')['quests']}
    playable = {q['questId'] for q in jload(repo / 'data/original-client/quests/playable.json')['quests']}
    served = served_capabilities(repo)

    # selection
    sel = reg['selection']
    status = jload(repo / sel['source'])
    grp = sorted([e for e in status if e['status'] != sel['statusNot'] and re.search(sel['reasonRegex'], e['reason'], re.I)], key=lambda e: e['id'])
    sl = [e['id'] for i, e in enumerate(grp) if i % 6 == 3]
    if sl != sel['slice_ids'] or len(grp) != sel['groupSize']:
        E('selection: slice %s / group %d does not reproduce (%s / %d)' % (sl, len(grp), sel['slice_ids'], sel['groupSize']))
    listed = [q['questId'] for q in reg['quests']] + [q['questId'] for q in reg['open']] + [q['questId'] for q in reg['covered']]
    if sorted(listed) != sorted(sl) or len(set(listed)) != len(listed):
        E('selection: register quests/open/covered %s != slice %s' % (sorted(listed), sorted(sl)))

    names = sh.quest(listed)
    for r in reg['quests'] + reg['open'] + reg['covered']:
        row = names.get(r['questId'])
        if row is None or row.get('Name') != r['name']:
            E('%d: register name %r != Quest sheet %r' % (r['questId'], r['name'], row and row.get('Name')))

    for r in reg['quests']:
        qid = r['questId']
        p = defs_dir / ('%d.json' % qid)
        if not p.exists():
            E('%d: definition file missing' % qid)
            continue
        q = jload(p)
        b = base[qid]
        row = names.get(qid) or {}
        if q['name'] != row.get('Name') or q.get('nativeId') != row.get('Id'):
            E('%d: name/nativeId %r/%r != sheet %r/%r' % (qid, q['name'], q.get('nativeId'), row.get('Name'), row.get('Id')))
        lane = q.get(LANE)
        if not lane:
            E('%d: provenance block missing' % qid)
            continue
        # unchanged parts
        qs = strip_lane(q)
        for k in set(b) | set(qs):
            if k in ('steps', 'gates'):
                continue
            if b.get(k) != qs.get(k):
                E('%d: field %s differs from definitions-e25d' % (qid, k))
        if [s['seq'] for s in b['steps']] != [s['seq'] for s in q['steps']]:
            E('%d: step sequence list changed' % qid)
        removed = {(c['seq'], c['actorId'], c['before']['headScene']) for c in lane['changes'] if c['op'] == 'remove'}
        stepscene = {c['seq'] for c in lane['changes'] if c['op'] == 'step-scenes'}
        for bs, ns in zip(b['steps'], q['steps']):
            killseq = {c['seq'] for c in lane['changes'] if c['op'] == 'kills'}
            for k in set(bs) | set(ns):
                if k in ('interactions', 'scenes') or (k == 'kills' and bs['seq'] in killseq):
                    continue
                if bs.get(k) != ns.get(k):
                    E('%d seq %d: step field %s changed' % (qid, bs['seq'], k))
            if bs['scenes'] != ns['scenes'] and bs['seq'] not in stepscene:
                E('%d seq %d: step scenes changed without a logged change' % (qid, bs['seq']))
            lane_ids = {i['actorId'] for i in ns['interactions'] if 'e27Basis' in i}
            for bi in bs['interactions']:
                if bi['actorId'] in lane_ids:
                    continue
                if (bs['seq'], bi['actorId'], bi['headScene']) in removed:
                    if bi in ns['interactions']:
                        E('%d seq %d: removed interaction %d still present' % (qid, bs['seq'], bi['actorId']))
                    continue
                if bi not in ns['interactions']:
                    E('%d seq %d: e25d interaction %d changed without e27Basis' % (qid, bs['seq'], bi['actorId']))
            extra = [i for i in ns['interactions'] if 'e27Basis' not in i and i not in bs['interactions']]
            if extra:
                E('%d seq %d: unlogged interactions %s' % (qid, bs['seq'], [i['actorId'] for i in extra]))
        # gates: replaced, never dropped
        rep = lane['gatesReplaced']
        for g, ng in rep.items():
            if g not in b.get('gates', []) or not ng.startswith(GP):
                E('%d: replaced gate not in e25d or new text unprefixed: %s' % (qid, g))
        if not all(g.startswith(GP) for g in lane['gatesAdded']):
            E('%d: added gate without lane prefix' % qid)
        want = list(dict.fromkeys(rep.get(g, g) for g in b.get('gates', []))) + lane['gatesAdded']
        if q['gates'] != want:
            E('%d: gates %s != e25d with logged replacements %s' % (qid, q['gates'], want))
        # kills
        for c in [c for c in lane['changes'] if c['op'] == 'kills']:
            ns = next(s for s in q['steps'] if s['seq'] == c['seq'])
            st0 = jload(repo / ('data/story/scenes/%d.json' % qid))
            enemy_lv = sorted(v['value'] for k, v in st0['defines'].items() if k.startswith('ENEMY') and isinstance(v.get('value'), int) and v['value'] > 1000000)
            lrows = [k['eventEnemy']['levelRow'] for k in ns['kills']]
            if sorted(lrows) != enemy_lv or len(set(lrows)) != len(lrows):
                E('%d seq %d: kill Level rows %s != Lua ENEMY level defines %s' % (qid, c['seq'], lrows, enemy_lv))
            lv = sh.S.read(sh.exd, 'Level', repo / 'tools/engine_route/town_schemas/Level.yml', rows=set(lrows))
            bn = sh.col0('BNpcName', [k['bnpcNameId'] for k in ns['kills']])
            bk = next(s for s in b['steps'] if s['seq'] == c['seq'])['kills']
            for k, k0 in zip(ns['kills'], bk):
                L = lv.get(k['eventEnemy']['levelRow']) or {}
                if bn.get(k['bnpcNameId']) != k['name'] or not k['nameEvidence'].startswith('INFERRED'):
                    E('%d: kill name %r != BNpcName %r or not INFERRED' % (qid, k['name'], bn.get(k['bnpcNameId'])))
                if L.get('Object') != k['bnpcBaseId'] or k['spawnTerritories'] != [L.get('Territory')] or k['eventEnemy']['placement']['territoryId'] != L.get('Territory'):
                    E('%d: Level %s does not place BNpcBase %d in %s' % (qid, k['eventEnemy']['levelRow'], k['bnpcBaseId'], k['spawnTerritories']))
                if any(k0.get(f) != k.get(f) for f in ('bnpcBaseId', 'qty', 'qtySource', 'todoIndex', 'counter')):
                    E('%d: kill entry field outside name/placement changed' % qid)
                tt = (sh.territory([L.get('Territory')]).get(L.get('Territory')) or {}).get('Column5')
                pn = sh.col0('PlaceName', [tt]).get(tt)
                if 'PlaceName = %s %s' % (tt, pn) not in k['nameEvidence']:
                    E('%d: basis does not record TerritoryType PlaceName %s %s' % (qid, tt, pn))
        # tiling
        st = jload(repo / ('data/story/scenes/%d.json' % qid))
        tl = reg['tiling'].get(str(qid))
        units = {}
        if tl is not None:
            allsc = [x for _, sc in tl for x in sc]
            if allsc != sorted(s['scene'] for s in st['scenes']) or allsc != list(range(len(allsc))):
                E('%d: tiling does not cover scenes 0..%d once in order' % (qid, len(st['scenes']) - 1))
            evt = [(e['seq'], e['targets']) for e in (ev_order.entries(st, 'IsAcceptEvent') or []) if e['value'] is True]
            lab = [tuple(l.split('/')) for l, _ in tl if l != 'offer' and not l.startswith('implicit:')]
            if [(a, [d]) for a, d in lab] != evt:
                E('%d: tiling branch labels differ from IsAcceptEvent true-branch order' % qid)
            if lane.get('tiling') != tl:
                E('%d: definition tiling differs from register' % qid)
            units = {l.split(':')[-1]: sc for l, sc in tl}
        # lane interactions
        scenes = {s['scene']: s for s in st['scenes']}
        defines = st['defines']
        text = sh.text(q['nativeId'])
        ev = ev_order.entries(st, 'IsAcceptEvent') or []
        dr = ev_order.entries(st, 'IsAcceptDirectorResult') or []
        lane_int = [(s['seq'], i) for s in q['steps'] for i in s['interactions'] if 'e27Basis' in i]
        npc_ids = [i['actorId'] for _, i in lane_int if i['actorId'] < 2000000]
        eobj_ids = [i['actorId'] for _, i in lane_int if i['actorId'] >= 2000000]
        enpc = sh.enpc(npc_ids) if npc_ids else {}
        eobj = sh.col0('EObjName', eobj_ids) if eobj_ids else {}
        heads = {}
        for seq, i in lane_int:
            aid = i['actorId']
            sheetname = (enpc.get(aid) or {}).get('Singular') if aid < 2000000 else eobj.get(aid)
            if (i['actorName'] or '') != (sheetname or ''):
                E('%d seq %d actor %d: name %r != sheet %r' % (qid, seq, aid, i['actorName'], sheetname))
            plan = [p['scene'] for p in i['playPlan']]
            if i['headScene'] != plan[0] or i['confidence'] != 'order-exact' or i['e27Basis'].get('label') != 'INFERRED':
                E('%d seq %d actor %d: head/plan/confidence/label inconsistent' % (qid, seq, aid))
            for sc in plan:
                if sc not in scenes:
                    E('%d seq %d actor %d: scene %d not in decoded script' % (qid, seq, aid, sc))
            heads.setdefault(i['headScene'], []).append((seq, aid))
            for ex in i['e27Basis']['expect']:
                s = scenes.get(ex['scene'])
                if s is None:
                    E('%d: expect scene %d missing' % (qid, ex['scene']))
                    continue
                if ex['scene'] not in plan:
                    E('%d seq %d actor %d: expect scene %d not played' % (qid, seq, aid, ex['scene']))
                tdefs = [a.get('define') for x in s['steps'] if x['kind'] == 'talk' for a in (x.get('args') or []) if isinstance(a, dict) and str(a.get('define', '')).startswith('TEXT_')]
                methods = [x['method'] for x in s['steps']]
                if 'speaker' in ex and not any(t.split('_', 3)[-1].startswith(ex['speaker'] + '_') for t in tdefs):
                    E('%d scene %d: speaker %s not found' % (qid, ex['scene'], ex['speaker']))
                for t in ex.get('text', []):
                    if t not in tdefs:
                        E('%d scene %d: text key %s not used in the scene' % (qid, ex['scene'], t))
                    if t not in text:
                        E('%d: text key %s not in quest text sheet' % (qid, t))
                if 'qb' in ex:
                    qbdef = (defines.get('QUESTBATTLE0') or {}).get('value')
                    if 'YesNoQuestBattle' not in methods or qbdef != ex['qb']:
                        E('%d scene %d: YesNoQuestBattle/QUESTBATTLE0 %s != %s' % (qid, ex['scene'], qbdef, ex['qb']))
                if ex.get('empty') and any(m != 'return' for m in methods):
                    E('%d scene %d: not an empty handler' % (qid, ex['scene']))
                if ex.get('cutscene') and 'BeginCutScene' not in methods:
                    E('%d scene %d: no BeginCutScene' % (qid, ex['scene']))
                if ex.get('accepted') and 'QuestAccepted' not in methods:
                    E('%d scene %d: no QuestAccepted' % (qid, ex['scene']))
            qb = i.get('startsQuestBattle')
            if qb:
                qd = jload(repo / ('data/original-client/quest-battles/%d.json' % qb['questBattleId']))
                if qd['quest']['id'] != qid:
                    E('%d: quest battle %d belongs to %s' % (qid, qb['questBattleId'], qd['quest']['id']))
                if not any('YesNoQuestBattle' == x['method'] for sc in plan for x in scenes[sc]['steps']):
                    E('%d seq %d: battle start without a YesNoQuestBattle scene' % (qid, seq))
                if dr and not any(e['seq'] == seq_define(seq) and e['value'] is True for e in dr):
                    E('%d seq %d: IsAcceptDirectorResult does not accept a result at this sequence' % (qid, seq))
            br = i['e27Basis']['branch']
            if units:
                key = br if '/' in br else '%s/%s' % (seq_define(seq), next((k for k, v in defines.items() if v.get('value') == aid), '?'))
                if not set(plan) <= set(units.get(key, [])):
                    E('%d seq %d actor %d: scenes %s outside tiling unit %s %s' % (qid, seq, aid, plan, key, units.get(key)))
            if br == 'implicit':
                if any(e['seq'] == seq_define(seq) for e in ev):
                    E('%d seq %d: branch implicit but IsAcceptEvent lists %s' % (qid, seq, seq_define(seq)))
            elif br == 'offer':
                if seq != 0:
                    E('%d: offer branch outside seq 0' % qid)
            else:
                sd, dn = br.split('/')
                if sd != seq_define(seq) or (defines.get(dn) or {}).get('value') != aid:
                    E('%d seq %d: branch %s does not name actor %d' % (qid, seq, br, aid))
                if not any(e['seq'] == sd and e['targets'] == [dn] and e['value'] is True for e in ev):
                    E('%d seq %d: no IsAcceptEvent true branch %s' % (qid, seq, br))
        # conflicts: a lane head scene used by any other interaction of the quest
        for s in q['steps']:
            for i in s['interactions']:
                for p in i['playPlan']:
                    owners = [w for w in heads.get(p['scene'], []) if w != (s['seq'], i['actorId'])]
                    if owners and p['scene'] != 0:
                        E('%d seq %d actor %d: scene %d also claimed by lane interaction %s' % (qid, s['seq'], i['actorId'], p['scene'], owners))
        for h, who in heads.items():
            if len(who) > 1:
                E('%d: head scene %d claimed twice %s' % (qid, h, who))
        # closed
        caps = set(q.get('capabilities') or [])
        if not q['gates']:
            E('%d: empty gate list -- inferred mappings must stay gated until measured in the client' % qid)
        if qid in playable:
            E('%d: already in playable.json' % qid)
        info.append('%d %s: %d lane interactions, gates left %d, closed caps %s' % (qid, q['name'], len(lane_int), len(q['gates']), sorted(caps - served)))

    for o in reg['open']:
        qid = o['questId']
        if (defs_dir / ('%d.json' % qid)).exists():
            E('%d: OPEN entry has a definition file' % qid)
        if qid in playable:
            E('%d: OPEN entry in playable.json' % qid)
        if qid == 65610:
            ids = sorted({n for v in o['candidates'].values() for n in v})
            bn = sh.col0('BNpcName', ids)
            for n in ids:
                if not bn.get(n) or bn[n] not in o['evidence']:
                    E('65610: candidate BNpcName %d %r not verbatim in evidence' % (n, bn.get(n)))
            tt = sh.territory([155]).get(155) or {}
            pn = sh.col0('PlaceName', [63]).get(63)
            if tt.get('Column5') != 63 or pn != '庫爾札斯中央高地':
                E('65610: TerritoryType 155 PlaceName %s / %r' % (tt.get('Column5'), pn))
            kills = [k['bnpcBaseId'] for s in base[qid]['steps'] for k in s['kills']]
            if sorted(set(kills)) != sorted(int(k) for k in o['candidates']) or any(k.get('bnpcNameId') for s in base[qid]['steps'] for k in s['kills']):
                E('65610: e25d kill bases %s no longer match the OPEN entry' % sorted(set(kills)))
    lanes = repo / 'work' / 'e27' / 'lanes'
    for c in reg['covered']:
        if not lanes.exists():
            info.append('covered %d: lanes folder absent, not rechecked' % c['questId'])
            continue
        hit = [p for p in lanes.glob('*/*.patch') if ('/%d.json' % c['questId']) in p.read_text(encoding='utf-8', errors='replace')]
        hit += [p for p in lanes.glob('*/*/*.patch') if ('/%d.json' % c['questId']) in p.read_text(encoding='utf-8', errors='replace')]
        hit += list(lanes.glob('*/stage/data/original-client/quests/*/%d.json' % c['questId']))
        if not hit:
            E('covered %d: no lane definition file found' % c['questId'])
    return errs, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--defs', default=str(Path(__file__).resolve().parent))
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--exd', default=str(INSTALL_EXD), help='named_tables/exd folder of the installed TC client (read-only)')
    a = ap.parse_args()
    errs, info = check(a.defs, a.repo_root, sheets=Sheets(a.repo_root, a.exd))
    if a.json:
        print(json.dumps(dict(errors=errs, info=info), ensure_ascii=False, indent=1))
    else:
        for l in info:
            print('ok  ', l)
        for e in errs:
            print('ERR ', e)
        print('%d error(s)' % len(errs))
    sys.exit(1 if errs else 0)


if __name__ == '__main__':
    main()
