"""E27 lane class-GLA: blocker rows and independent checks for the GLA class quests of level 5-30.

  build  : derive data/original-client/quests/e27-class-GLA/blockers.json from the project data (nothing else is written)
  check  : (a) compare the stored blockers.json with a fresh build, (b) re-read the installed TC sheets and the project spawn/NPC
           datasets and verify every name, placement, kill target BNpcName and spawn availability named in blockers.json,
           (c) verify register.json only lists quests whose capabilities are all front-served.

Read-only: reads the project data folder and (optionally) the TC exd folder, writes only the --out file of `build`.
Run with the project python:  python -I -B -X utf8 tools/e27/class_gla.py check [--root <repo>] [--exd <exd dir>] [--blockers <file>]
Labels used in the data: MEASURED (a sheet / dataset row was read), INFERRED, OPEN.
"""
import argparse
import glob
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT0 = os.path.normpath(os.path.join(HERE, '..', '..'))
TC_ROOT = os.environ.get('E27_TC') or os.path.join(os.path.dirname(ROOT0), 'FINAL FANTASY XIV TC')
EXD0 = os.environ.get('E27_TC_EXD') or os.path.join(TC_ROOT, '素材提取/named_tables/exd')
SCOPE = [65792, 65797, 65824, 65798, 65799, 65800, 65801]
OUT_OF_SCOPE = {66591: 'PLD job quest 自由騎士的誓約 (Lv30): reached only after 65801 and PLD unlock; not a GLA class quest'}
QDIR = 'data/original-client/quests'
LANE = QDIR + '/e27-class-GLA'


def jl(root, rel):
    with open(os.path.join(root, rel), encoding='utf-8') as f:
        return json.load(f)


def served_capabilities(root):
    """The capability set of QuestCatalog.FrontServedCapabilities, read from the source text (never from a copy)."""
    with open(os.path.join(root, 'src/Reimagined.Runs/ClientQuests.cs'), encoding='utf-8') as f:
        m = re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>[^{]*\{([^}]*)\}', f.read())
    return sorted(re.findall(r'"([^"]+)"', m.group(1))) if m else []


class Data:
    def __init__(self, root):
        self.root = root
        self.defs = {q['questId']: q for q in jl(root, QDIR + '/definitions-e25d.json')['quests']}
        self.cls = {q['questId']: q for q in jl(root, QDIR + '/class-GLA-PLD.json')['quests']}
        self.kb = jl(root, QDIR + '/kill-bindings-e25d.json')['bindings']
        self.sg = jl(root, QDIR + '/spawn-groups-e25d.json')
        self.npcs = {}
        for p in glob.glob(os.path.join(root, 'data/original-client/npcs/*.json')):
            t = os.path.basename(p)[:-5]
            if t.isdigit():
                self.npcs[int(t)] = json.load(open(p, encoding='utf-8'))
        self.spawns = {}
        for p in glob.glob(os.path.join(root, 'data/original-client/spawns/*.json')):
            t = os.path.basename(p)[:-5]
            if t.isdigit():
                self.spawns[int(t)] = json.load(open(p, encoding='utf-8'))

    def find_npc(self, base, terr=None):
        for t in ([terr] if terr in self.npcs else sorted(self.npcs)):
            for n in self.npcs[t]['npcs']:
                if n['enpcBaseId'] == base:
                    return t, n
        return None, None

    def find_eobj(self, base, terr=None):
        for t in ([terr] if terr in self.npcs else sorted(self.npcs)):
            for n in self.npcs[t]['eobjs']:
                if n['eobjBaseId'] == base:
                    return t, n
        return None, None

    def level_sheet_any(self, row):
        for t in sorted(self.spawns):
            r = self.level_sheet_row(t, row)
            if r:
                return t, r
        return None, None

    def level_sheet_row(self, terr, row):
        for r in self.spawns.get(terr, {}).get('separate', {}).get('levelSheet', []):
            if r.get('levelRowId') == row:
                return r
        return None

    def legacy_quest_for(self, terr, base):
        return [g for g in self.spawns.get(terr, {}).get('separate', {}).get('legacyQuest', [])
                if (g.get('bnpcBase') or {}).get('value') == base]

    def ambient_has(self, terr, name_id=None, base=None):
        for g in self.spawns.get(terr, {}).get('ambient', []):
            if name_id is not None and (g.get('bnpcName', {}).get('id') or {}).get('value') == name_id:
                return True
            if base is not None and (g.get('bnpcBase') or {}).get('value') == base:
                return True
        return False


def pos(p):
    return [round(x, 3) for x in p] if p else None


def add_enemy(rec, D, qid, seq, base, row, name_id, name, qty, kind=None):
    for r in rec['eventEnemies']:
        if (r['seq'], r['levelRow']) == (seq, row):
            r['listings'] += 1
            r['bnpcNameId'] = r['bnpcNameId'] or name_id
            r['name'] = r['name'] or name
            return
    terr, lv = D.level_sheet_any(row)
    rec['eventEnemies'].append({'seq': seq, 'bnpcBase': base, 'levelRow': row, 'territory': terr, 'position': pos(lv['position']) if lv else None,
                                'bnpcNameId': name_id, 'name': name, 'todoQty': qty, 'kind': kind, 'listings': 1})


def build(root):
    D = Data(root)
    served = served_capabilities(root)
    out = {'schema': 'e27-class-GLA-blockers/1', 'label': 'MEASURED (project datasets read; no client run)',
           'frontServedCapabilities': served, 'outOfScope': {str(k): v for k, v in OUT_OF_SCOPE.items()}, 'quests': {}}
    for qid in SCOPE:
        q = D.defs[qid]
        c = D.cls[qid]
        rec = {'name': q['name'], 'level': q['level'], 'nativeId': q['nativeId'], 'previous': q['requirements'].get('previous'),
               'previousJoin': q['requirements'].get('previousJoin'),
               'capabilities': q['capabilities'], 'unservedCapabilities': [x for x in q['capabilities'] if x not in served],
               'gates': q['gates'], 'issuer': q['issuer']['enpcBaseId'], 'receiver': q['receiver']['enpcBaseId'],
               'steps': [], 'npcs': {}, 'eobjs': {}, 'emotes': [], 'eventEnemies': [], 'handOver': [], 'questBattle': None, 'sceneGaps': []}
        for s in q['steps']:
            needs = []
            if s['type'] == 'use-emote':
                needs.append('emote')
            if s['kills']:
                needs.append('event-enemies')
            if s['type'] in ('interact-eobj', 'wait-at-location') or any(i['trigger'] == 'interact-eobj' for i in s['interactions']):
                needs.append('eobj-interact')
            if s['type'] == 'deliver-item' or any(i.get('handsOverItems') for i in s['interactions']):
                needs.append('hand-over')
            conf = sorted({i['confidence'] for i in s['interactions']})
            if any(x.startswith('order-dp') for x in conf) or (not s['scenes'] and s['type'] not in ('use-emote',)):
                rec['sceneGaps'].append({'seq': s['seq'], 'confidence': conf, 'scenes': [x['scene'] for x in s['scenes']]})
            qty = [t.get('qty') for t in s['todos']]
            rec['steps'].append({'seq': s['seq'], 'type': s['type'], 'needs': needs, 'todoQty': qty, 'scenes': [x['scene'] for x in s['scenes']]})
            for n in s['targetEnpc']:
                row = {'name': n['name'], 'territory': n['territoryId'], 'levelRow': n['levelRow'], 'position': pos(n['position'])}
                if row['territory'] is None:   # the definition has no Level row for this actor: take the project npcs dataset (client layout)
                    t, nn = D.find_npc(n['enpcBaseId'])
                    if nn:
                        row.update({'territory': t, 'levelRow': (nn.get('levelRow') or {}).get('row'), 'position': pos(nn['position']), 'placedBy': 'npcs dataset'})
                rec['npcs'][str(n['enpcBaseId'])] = row
            for e in s['targetEobj']:
                rec['eobjs'][str(e['eobjId'])] = {'name': e['name'], 'territory': e['territoryId'], 'levelRow': e['levelRow'], 'position': pos(e['position'])}
            for i in s['interactions']:
                for t in i.get('tradeItems') or []:
                    row = {'seq': s['seq'], 'eventItem': t['eventItemId'], 'name': t['name'], 'actor': i['actorId']}
                    if row not in rec['handOver']:
                        rec['handOver'].append(row)
            todo_qty = (rec['steps'][-1]['todoQty'] or [None])[0]
            for k in s['kills']:   # kills listed by the definition (one row per listing, duplicates counted)
                ee = k.get('eventEnemy') or {}
                if ee.get('levelRow'):
                    add_enemy(rec, D, qid, s['seq'], k.get('bnpcBaseId'), ee['levelRow'], k.get('bnpcNameId'), k.get('name'), todo_qty)
            if s['type'] == 'use-emote':
                cs = [x for x in c['steps'] if x['seq'] == s['seq']][0]
                rec['emotes'].append({'seq': s['seq'], 'emoteIds': cs.get('emoteIds'), 'emoteName': cs.get('emoteName'),
                                      'qty': qty[0] if qty else None, 'targets': [n['enpcBaseId'] for n in s['targetEnpc']]})
        for g in D.sg['groups']:
            if g['questId'] == qid:
                for p in g['placements']:
                    add_enemy(rec, D, qid, g['seq'], p['bnpcBaseId'], p['levelRow'], g['bnpcNameId'], g['tcName'], None, g['kind'])
        for u in D.sg['unnamedPlacements']:
            if u['questId'] == qid:
                add_enemy(rec, D, qid, u['seq'], u['bnpcBaseId'], u['levelRow'], None, None, None, 'unnamed placement')
        rec['eventEnemies'].sort(key=lambda r: (r['seq'], r['levelRow']))
        for r in rec['eventEnemies']:
            r['todoQty'] = ([x['todoQty'] for x in rec['steps'] if x['seq'] == r['seq']] or [[None]])[0][0:1] or [None]
            r['todoQty'] = r['todoQty'][0]
        for r in rec['eventEnemies']:
            b = [x for x in D.kb if x['questId'] == qid and x['seq'] == r['seq'] and x['bnpcBaseId'] == r['bnpcBase'] and x.get('layoutLevelRow') == r['levelRow']]
            if r['bnpcNameId'] is None and b:
                r['bnpcNameId'], r['name'] = b[0]['bnpcNameId'], b[0]['name']
            r['binding'] = {'bnpcNameId': b[0]['bnpcNameId'], 'label': b[0]['label']} if b else None
            lv = D.level_sheet_row(r['territory'], r['levelRow'])
            tw = (lv or {}).get('legacyTwin')
            r['spawnDataset'] = {'levelSheetRow': bool(lv), 'legacyTwinNameId': tw.get('bnpcNameId') if tw else None,
                                 'legacyTwinName': tw.get('tcName') if tw else None, 'legacyLayer': tw.get('groupKey') if tw else None,
                                 'ambientByName': D.ambient_has(r['territory'], name_id=r['bnpcNameId']) if r['bnpcNameId'] else False,
                                 'ambientByBase': D.ambient_has(r['territory'], base=r['bnpcBase'])}
        qb = (q.get('questBattles') or [])
        if qb:
            n = qb[0]['questBattleId']
            f = jl(root, 'data/original-client/quest-battles/%d.json' % n)
            e = f['entry']
            rec['questBattle'] = {'id': n, 'territory': f['territory']['territoryTypeIds'], 'sheetName': f['territory']['sheetName'],
                                  'levelSync': f['sheet']['levelSync'], 'timeLimit': f['sheet']['timeLimit'], 'fileOwnerQuest': f['quest']['id'],
                                  'entryActor': e['actor']['id'], 'headScene': e['headScene'], 'promptScene': e['promptScene'], 'confidence': e['confidence'],
                                  'enemyNames': 'OPEN: Sapphire name candidates only, not bound as placement evidence'}
        out['quests'][str(qid)] = rec
    return out


# ---------------------------------------------------------------- checks
class Result:
    def __init__(self):
        self.ok = 0
        self.fail = []
        self.open = []

    def check(self, cond, msg):
        if cond:
            self.ok += 1
        else:
            self.fail.append(msg)

    def note_open(self, msg):
        self.open.append(msg)


def near(a, b, tol=0.02):
    return a is not None and b is not None and all(abs(x - y) <= tol for x, y in zip(a, b))


def run_check(root, blockers, exd, register=None):
    R = Result()
    D = Data(root)
    served = served_capabilities(root)
    R.check(served == blockers.get('frontServedCapabilities'), 'served capability set differs from ClientQuests.cs: %s vs %s' % (served, blockers.get('frontServedCapabilities')))
    fresh = build(root)
    R.check(fresh == blockers, 'blockers.json is stale: regenerate with `class_gla.py build`')
    # register.json: every registered quest needs only served capabilities; every scope quest is registered or held with a reason
    if register is not None:
        reg = [int(x['questId']) if isinstance(x, dict) else int(x) for x in register.get('register', [])]
        for qid in reg:
            caps = D.defs[qid]['capabilities']
            R.check(all(c in served for c in caps), 'register.json lists %d with unserved capabilities %s' % (qid, [c for c in caps if c not in served]))
        held = {int(k) for k in register.get('held', {})}
        R.check(set(reg) | held == set(SCOPE), 'register.json must cover every scope quest: %s' % sorted(set(SCOPE) - set(reg) - held))
        for qid in held:
            R.check(bool(blockers['quests'][str(qid)]['unservedCapabilities']) or bool(blockers['quests'][str(qid)]['gates']),
                    'held quest %d has neither an unserved capability nor a gate' % qid)
    # dataset checks (project data only)
    for sq, rec in blockers['quests'].items():
        qid = int(sq)
        for nid, n in rec['npcs'].items():
            t, row = D.find_npc(int(nid), n['territory'])
            R.check(row is not None, '%d: ENpc %s %s not placed in npcs/%s.json' % (qid, nid, n['name'], n['territory']))
            if row:
                R.check(row['name'] == n['name'], '%d: ENpc %s name %r vs npcs file %r' % (qid, nid, n['name'], row['name']))
                R.check(near(n['position'], row['position'], 0.5), '%d: ENpc %s position %s vs npcs file %s' % (qid, nid, n['position'], row['position']))
        for eid, e in rec['eobjs'].items():
            if e['territory'] is None:
                R.note_open('%d: EObj %s has no territory/Level row in any local source (kept unresolved)' % (qid, eid))
                continue
            t, row = D.find_eobj(int(eid), e['territory'])
            R.check(row is not None, '%d: EObj %s %s not placed in npcs/%s.json' % (qid, eid, e['name'], e['territory']))
            if row:
                R.check(near(e['position'], row['position'], 0.5), '%d: EObj %s position %s vs npcs file %s' % (qid, eid, e['position'], row['position']))
        for r in rec['eventEnemies']:
            sd = r['spawnDataset']
            R.check(sd['levelSheetRow'], '%d: event enemy Level row %s (base %s) is not in spawns/%s.json levelSheet' % (qid, r['levelRow'], r['bnpcBase'], r['territory']))
            R.check(not sd['ambientByBase'], '%d: base %s unexpectedly in ambient field spawns' % (qid, r['bnpcBase']))
            if r['bnpcNameId']:
                R.check(sd['legacyTwinNameId'] in (None, r['bnpcNameId']), '%d: legacy twin name %s disagrees with bound %s' % (qid, sd['legacyTwinNameId'], r['bnpcNameId']))
            else:
                R.note_open('%d: event enemy base %s (Level row %s) has no bound BNpcName; reference twin candidate %s %s' % (qid, r['bnpcBase'], r['levelRow'], sd['legacyTwinNameId'], sd['legacyTwinName']))
        if rec['unservedCapabilities']:
            R.check(any(rec['steps'][i]['needs'] for i in range(len(rec['steps']))) or rec['questBattle'], '%d: unserved capability but no step needs it' % qid)
    # sheet checks (independent of the project JSON copies)
    if not (exd and os.path.isdir(exd)):
        R.note_open('TC exd folder not available: sheet checks (Quest, ENpcResident, BNpcName, EObjName, Level, Emote, EventItem) NOT run')
        return R
    sys.path.insert(0, os.path.join(root, 'tools/job_audit'))
    from pathlib import Path
    from local_excel import read_sheet
    T = Path(exd)

    def sheet(name, ids, **kw):
        try:
            return read_sheet(T, name, row_ids=set(ids), **kw).rows
        except Exception as e:  # a sheet we cannot read is OPEN, never a pass
            R.note_open('sheet %s unreadable: %r' % (name, e))
            return None
    qs, npc, eo, lv, bn, em, it = ({} for _ in range(7))
    ids = {'Quest': set(), 'ENpcResident': set(), 'EObjName': set(), 'Level': set(), 'BNpcName': set(), 'Emote': set(), 'EventItem': set()}
    for sq, rec in blockers['quests'].items():
        ids['Quest'].add(int(sq))
        ids['ENpcResident'] |= {int(x) for x in rec['npcs']}
        ids['EObjName'] |= {int(x) for x in rec['eobjs']}
        ids['Level'] |= {n['levelRow'] for n in rec['npcs'].values() if n['levelRow']} | {e['levelRow'] for e in rec['eobjs'].values() if e['levelRow']} | {r['levelRow'] for r in rec['eventEnemies'] if r['levelRow']}
        ids['BNpcName'] |= {r['bnpcNameId'] for r in rec['eventEnemies'] if r['bnpcNameId']} | {r['spawnDataset']['legacyTwinNameId'] for r in rec['eventEnemies'] if r['spawnDataset']['legacyTwinNameId']}
        ids['Emote'] |= {i for e in rec['emotes'] for i in (e['emoteIds'] or [])}
        ids['EventItem'] |= {h['eventItem'] for h in rec['handOver']}
    got = {n: sheet(n, ids[n], source_columns={0}) if n in ('BNpcName', 'ENpcResident') else sheet(n, ids[n]) for n in ids}
    if any(v is None for v in got.values()):
        return R
    for sq, rec in blockers['quests'].items():
        qid = int(sq)
        R.check(got['Quest'].get(qid, {}).get('Column0') == rec['name'], '%d: Quest sheet name %r vs %r' % (qid, got['Quest'].get(qid, {}).get('Column0'), rec['name']))
        for nid, n in rec['npcs'].items():
            R.check(got['ENpcResident'].get(int(nid), {}).get('Column0') == n['name'], '%d: ENpcResident %s sheet %r vs %r' % (qid, nid, got['ENpcResident'].get(int(nid), {}).get('Column0'), n['name']))
            if n['levelRow']:
                L = got['Level'].get(n['levelRow'])
                R.check(L is not None and L['Column5'] == int(nid) and L['Column8'] == n['territory'] and near(n['position'], [L['Column0'], L['Column1'], L['Column2']]),
                        '%d: Level row %s does not place ENpc %s in %s at %s' % (qid, n['levelRow'], nid, n['territory'], n['position']))
        for eid, e in rec['eobjs'].items():
            R.check((got['EObjName'].get(int(eid), {}).get('Column0') or None) == e['name'], '%d: EObjName %s sheet %r vs %r' % (qid, eid, got['EObjName'].get(int(eid), {}).get('Column0'), e['name']))
            if e['levelRow']:
                L = got['Level'].get(e['levelRow'])
                R.check(L is not None and L['Column5'] == int(eid) and L['Column8'] == e['territory'] and near(e['position'], [L['Column0'], L['Column1'], L['Column2']]),
                        '%d: Level row %s does not place EObj %s' % (qid, e['levelRow'], eid))
        for r in rec['eventEnemies']:
            L = got['Level'].get(r['levelRow'])
            R.check(L is not None and L['Column5'] == r['bnpcBase'] and L['Column8'] == r['territory'] and L['Column9'] == 9 and near(r['position'], [L['Column0'], L['Column1'], L['Column2']]),
                    '%d: Level row %s is not a BNpc placement of base %s in %s' % (qid, r['levelRow'], r['bnpcBase'], r['territory']))
            if r['bnpcNameId']:
                R.check(got['BNpcName'].get(r['bnpcNameId'], {}).get('Column0') == r['name'], '%d: BNpcName %s sheet %r vs displayed %r' % (qid, r['bnpcNameId'], got['BNpcName'].get(r['bnpcNameId'], {}).get('Column0'), r['name']))
            tw = r['spawnDataset']['legacyTwinNameId']
            if tw:
                R.check(got['BNpcName'].get(tw, {}).get('Column0') == r['spawnDataset']['legacyTwinName'], '%d: legacy twin name %s mismatch' % (qid, tw))
        for e in rec['emotes']:
            for i in e['emoteIds'] or []:
                R.check(got['Emote'].get(i, {}).get('Column0') == e['emoteName'], '%d: Emote %s sheet %r vs todo text %r' % (qid, i, got['Emote'].get(i, {}).get('Column0'), e['emoteName']))
        for h in rec['handOver']:
            R.check(got['EventItem'].get(h['eventItem'], {}).get('Column0') == h['name'], '%d: EventItem %s sheet %r vs %r' % (qid, h['eventItem'], got['EventItem'].get(h['eventItem'], {}).get('Column0'), h['name']))
    return R


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['build', 'check'])
    ap.add_argument('--root', default=ROOT0)
    ap.add_argument('--exd', default=EXD0)
    ap.add_argument('--blockers')
    ap.add_argument('--register')
    ap.add_argument('--out')
    a = ap.parse_args(argv)
    if a.cmd == 'build':
        text = json.dumps(build(a.root), ensure_ascii=False, indent=1) + '\n'
        if a.out:
            with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
        else:
            sys.stdout.write(text)
        return 0
    bp = a.blockers or os.path.join(a.root, LANE, 'blockers.json')
    rp = a.register or os.path.join(a.root, LANE, 'register.json')
    R = run_check(a.root, json.load(open(bp, encoding='utf-8')), a.exd, json.load(open(rp, encoding='utf-8')))
    print('class-GLA check: %d passed, %d failed, %d open' % (R.ok, len(R.fail), len(R.open)))
    for m in R.fail:
        print('FAIL', m)
    for m in R.open:
        print('OPEN', m)
    return 1 if R.fail else 0


if __name__ == '__main__':
    sys.exit(main())
