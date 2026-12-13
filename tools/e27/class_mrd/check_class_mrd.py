"""E27 lane class-MRD checker: validates data/original-client/quests/e27-class-MRD/*.json against the local data.

Usage: python -I -B -X utf8 check_class_mrd.py [--root <repo>] [--defs <dir>] [--no-sheet] [--json]
Exit 0 when there are no ERRORs. OPEN and CORRECTION lines are findings, not failures. Read-only; no network, no game, no server.

Checks per quest: name / level / native id / previous quests verbatim from class-MRD-WAR.json (client sheet), ENpc names and placements
against the layout export (npcs/<terr>.json), ToDo texts, kill target BNpcName verbatim from the TC BNpcName sheet and the step text,
spawn availability (ambient spawn dataset for ordinary kills; Level sheet type 9 rows plus spawn-groups-e25d for event enemies), EObj
placements, register.json consistency, and (audit_codex) the MRD entries of Codex round2-fixes jobs.
"""
import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mrd_common as C   # noqa: E402

CODEX = Path('work/codex/arr-base/round2-fixes/jobs')


class Report:
    def __init__(self):
        self.errors, self.opens, self.notes, self.ok = [], [], [], 0

    def check(self, cond, msg):
        if cond:
            self.ok += 1
        else:
            self.errors.append(msg)

    def open(self, msg):
        self.opens.append(msg)

    def note(self, msg):
        self.notes.append(msg)

    def as_dict(self):
        return {'ok': self.ok, 'errors': self.errors, 'open': self.opens, 'notes': self.notes}


class Sheets:
    def __init__(self, root, enabled=True):
        self.rs, self.ok = (None, False)
        if enabled:
            self.rs, self.ok = C.sheets(root)
        self.cache = {}

    def level(self, rows):
        if not self.ok:
            return {}
        need = set(rows) - set(self.cache)
        if need:
            L = self.rs(C.SHEET_ROOT, 'Level', row_ids=need)
            for k, v in L.rows.items():
                self.cache[k] = {'x': v['Column0'], 'y': v['Column1'], 'z': v['Column2'], 'radius': v['Column4'], 'object': v['Column5'], 'map': v['Column7'], 'terr': v['Column8'], 'type': v['Column9']}
        return {r: self.cache.get(r) for r in rows}

    def bnpcname(self, ids):
        if not self.ok:
            return {}
        N = self.rs(C.SHEET_ROOT, 'BNpcName', row_ids=set(ids), source_columns={0})
        return {k: v['Column0'] for k, v in N.rows.items()}


def class_actor_names(cq):
    out = {}
    for s in cq['steps']:
        for a in s.get('actors', []):
            if a.get('name'):
                out[a['id']] = a['name']
    for k in ('issuer', 'receiver'):
        out[cq[k]['id']] = cq[k]['name']
    return out


def check_npcs(data, rep, qid, d, cq):
    names = class_actor_names(cq)
    seen = []
    for k in ('issuer', 'receiver'):
        seen.append(d[k])
    for s in d['steps']:
        seen.extend(s.get('targetEnpc', []))
    for e in seen:
        i = e['enpcBaseId']
        rep.check(names.get(i) == e['name'], f'{qid}: NPC {i} name {e["name"]!r} != class sheet {names.get(i)!r}')
        pos, terr = e['position'], e['territoryId']
        if terr is None or pos is None:
            rep.open(f'{qid}: NPC {i} {e["name"]} has no territory/position in the definition (placement OPEN)')
            continue
        near = [n for n in data.npcs(terr)['npcs'] if n['enpcBaseId'] == i and C.dist(n['position'], pos) < 0.6]
        rep.check(bool(near), f'{qid}: NPC {i} {e["name"]} not placed within 0.6 m of {pos} in npcs/{terr}.json (client-layout)')
        if near:
            rep.check(near[0]['name'] == e['name'], f'{qid}: NPC {i} layout name {near[0]["name"]!r} != {e["name"]!r}')


def check_header(data, rep, qid, d, cq):
    rep.check(d['name'] == cq['name'], f'{qid}: name {d["name"]!r} != sheet {cq["name"]!r}')
    rep.check(d['level'] == cq['level'], f'{qid}: level')
    rep.check(d['nativeId'] == cq['nativeId'], f'{qid}: nativeId')
    prev = [p['id'] for p in cq['requirements']['previousQuests']]
    rep.check(d['requirements']['previous'] == prev, f'{qid}: previous {d["requirements"]["previous"]} != {prev}')
    rep.check(d['requirements']['previousJoin'] == cq['requirements']['previousQuestJoin'], f'{qid}: previousJoin')
    base = data.def25(qid)
    for k, v in base.items():
        rep.check(d.get(k) == v, f'{qid}: key {k} differs from definitions-e25d.json (the file must carry the e25d entry unchanged)')
    rep.check(set(d) - set(base) == {'e27'}, f'{qid}: unexpected extra keys {sorted(set(d) - set(base) - {"e27"})}')
    # ToDo texts per seq
    cs = {s['seq']: s for s in cq['steps'] if s.get('seq') is not None}
    for s in d['steps']:
        c = cs.get(s['seq'])
        rep.check(c is not None, f'{qid}: seq {s["seq"]} not in class sheet')
        if c:
            rep.check([t['text'] for t in s['todos']] == [t['text'] for t in c.get('todos', [])], f'{qid} seq {s["seq"]}: ToDo text differs from class sheet')
    rep.check({s['seq'] for s in d['steps']} == set(cs), f'{qid}: step seq set differs from the class sheet')


def check_kills(data, rep, sh, qid, d, cq):
    for s in cq['steps']:
        if s['type'] != 'kill' or not s.get('kill'):
            continue
        seq = s['seq']
        jt = ((s.get('journalText') or {}).get('text')) or ''
        done = set()
        for k in s['kill']:
            rows = C.listener_rows(k, seq)
            key = (k['bnpcBaseId'], tuple(rows), k.get('bnpcNameId'))
            if key in done:
                continue                                         # the class sheet repeats an identical kill record per spawned actor
            done.add(key)
            if not rows:                                         # ordinary kill by BNpcName (ConditionType 1)
                nid, nm = k['bnpcNameId'], k['bnpcName']
                sn = sh.bnpcname([nid]).get(nid)
                if sh.ok:
                    rep.check(sn == nm, f'{qid} seq {seq}: BNpcName {nid} sheet {sn!r} != {nm!r}')
                rep.check(nm in jt, f'{qid} seq {seq}: {nm!r} not named in the step journal text')
                area = s['todos'][0]['areaLevelRows'][0]
                terr = area['territoryId']
                groups = [a for a in data.spawns(terr)['ambient'] if a['bnpcName']['id']['value'] == nid and a['bnpcBase']['value'] == k['bnpcBaseId']]
                rep.check(bool(groups), f'{qid} seq {seq}: no ambient spawn group {nid}/{k["bnpcBaseId"]} in spawns/{terr}.json')
                if groups:
                    pts = groups[0]['points']
                    inside = [p for p in pts if C.dist([p['position'][0], p['position'][2]], [area['position'][0], area['position'][2]]) <= area['radius']]
                    rep.check(len(inside) > 0, f'{qid} seq {seq}: no spawn point of {nm} inside the todo area')
                    rep.note(f'{qid} seq {seq}: {nm} ({nid}/base {k["bnpcBaseId"]}): {len(pts)} legacy_layout_candidate points in {terr}, {len(inside)} inside the todo area (r {area["radius"]}), levels {groups[0]["levelRange"]["value"]}')
                if k.get('bnpcNameLabel') == 'INFERRED':
                    rep.open(f'{qid} seq {seq}: name {nm} ({nid}) comes from the listener ConditionType 1 value read as a BNpcName row (INFERRED); journal text names it, ToDo quantity {k["toDoQty"]}')
                continue
            # event enemy
            lv = sh.level(rows)
            for r in rows:
                if sh.ok:
                    rep.check(lv[r] is not None and lv[r]['type'] == C.LEVEL_TYPE_BNPC, f'{qid} seq {seq}: Level row {r} missing or not type 9')
                    if lv[r] is not None:
                        rep.check(lv[r]['terr'] == s['todos'][0]['areaLevelRows'][0]['territoryId'], f'{qid} seq {seq}: Level row {r} territory {lv[r]["terr"]} != todo area territory')
                        if lv[r]['object'] != k['bnpcBaseId']:
                            rep.open(f'{qid} seq {seq}: Level row {r} object {lv[r]["object"]} != listener base {k["bnpcBaseId"]} (enemy identity not settled)')
            ev = next((b for b in d['e27']['blockers'] if b['kind'] == 'event enemy' and b['seq'] == seq), None)
            rep.check(ev is not None and sorted(x['levelRow'] for x in ev['levelRows']) == rows, f'{qid} seq {seq}: e27 event-enemy rows != listener rows {rows}')
            nm = (ev or {}).get('name', {})
            if nm.get('bnpcNameId'):
                sn = sh.bnpcname([nm['bnpcNameId']]).get(nm['bnpcNameId'])
                if sh.ok:
                    rep.check(sn == nm['name'], f'{qid} seq {seq}: event enemy BNpcName {nm["bnpcNameId"]} sheet {sn!r} != {nm["name"]!r}')
                rep.check(nm['name'] in jt, f'{qid} seq {seq}: event enemy {nm["name"]!r} not named in the step journal text')
            else:
                rep.open(f'{qid} seq {seq}: event enemy base {k["bnpcBaseId"]} has no BNpcName evidence (displayed name OPEN; do not play)')
            sgrows = sorted({p['levelRow'] for g in data.spawn_groups['groups'] if g['questId'] == qid and g['seq'] == seq for p in g['placements']})
            sgrows += sorted({u['levelRow'] for u in data.spawn_groups['unnamedPlacements'] if u['questId'] == qid and u['seq'] == seq})
            missing = [r for r in rows if r not in sgrows]
            if missing:
                rep.open(f'{qid} seq {seq}: spawn-groups-e25d.json lacks Level rows {missing} of the listener rows {rows} (dataset collapsed duplicates); the e27 file lists all rows from the Level sheet')


def check_eobj(data, rep, qid, d, cq):
    names = class_actor_names(cq)
    for b in d['e27']['blockers']:
        if b['kind'] != 'event object interaction':
            continue
        for e in b['eobj']:
            i = e['eobjBaseId']
            pl = C.eobj_placements(data, i)
            rep.check(pl == (e['placements'] or []), f'{qid} seq {b["seq"]}: EObj {i} placements differ from the layout export')
            if not pl:
                rep.open(f'{qid} seq {b["seq"]}: EObj {i} {names.get(i)} has no placement in the local layout export')
            for p in pl:
                rep.check(p['name'] == names.get(i), f'{qid}: EObj {i} layout name {p["name"]!r} != class sheet {names.get(i)!r}')


def check_caps(data, rep, qid, d, served):
    e = d['e27']
    rep.check(e['servedCapabilities'] == served, f'{qid}: servedCapabilities differ from event_flow.SUPPORTED_CAPABILITIES {served}')
    rep.check(e['closedCapabilities'] == sorted(set(d['capabilities']) - set(served)), f'{qid}: closedCapabilities')
    gated = any(b['kind'] in ('scene order', 'wait at location (event range)', 'quest battle') for b in e['blockers'])
    rep.check(e['servedOnly'] == (not e['closedCapabilities'] and not gated), f'{qid}: servedOnly flag')
    rep.check(e['enabled'] is False and e['registered'] is False and e['live'] is False, f'{qid}: switches must stay off')
    if not e['servedOnly']:
        rep.check(len(e['blockers']) > 0, f'{qid}: a closed quest must name its blockers')


def audit_codex(data, root):
    """Independent re-derivation of every statement in build_class_mrd.CORRECTIONS. Returns {id: (bool, text)}."""
    res = {}
    root = Path(root)
    adv_p = root / CODEX / 'advance' / 'verified.json'
    codex = {}
    if adv_p.exists():
        codex = {r['Id']: r for r in C.jload(adv_p)['rules'] if r['Job'] == 'MRD'}

    def goal(qid, seq):
        return next((g for g in codex.get(qid, {}).get('Goals', []) if g['Seq'] == seq), None)

    def step(qid, seq):
        return next(s for s in data.quest(qid)['steps'] if s['seq'] == seq)

    # 65849
    s3 = step(65849, 3)
    area3 = sorted({a['id'] for a in s3['actors'] if a['role'] == 'area-target'})
    pos = lambda i: sorted(tuple(p['position']) for p in C.eobj_placements(data, i))   # noqa: E731
    same = pos(2001493) == sorted(pos(2001483) + pos(2001484) + pos(2001485))
    g = goal(65849, 3)
    res['MRD-65849-S3-TARGETS'] = (area3 == [2001480, 2001481, 2001482] and same and (g is None or 2001493 in g['Targets']), f'area targets {area3}, 2001493 on 2001483-85 positions {same}, codex {g and g["Targets"]}')
    rr = [r for r in data.ranges['rows'] if r['questId'] == 65849 and r['seq'] == 10]
    g = goal(65849, 10)
    res['MRD-65849-S10-AREA'] = (len(rr) == 1 and rr[0]['levelRow'] == 4021195 and rr[0]['territory'] == 135 and (g is None or g['Targets'] == [4021393]), f'range rows {[r["levelRow"] for r in rr]}, codex {g and g["Targets"]}')
    # 65850 / 65851
    for qid, base_rows in ((65850, [3633023, 4087070, 4087071, 4087072]), (65851, [3633026, 4087073, 4087074, 4087075])):
        s1, s3 = step(qid, 1), step(qid, 3)
        g1, g3 = goal(qid, 1), goal(qid, 3)
        res[f'MRD-{qid}-S1-QTY'] = (s1['todos'][0]['qty'] == 1 and s1['kill'][0]['luaCounterMax'] is None and (g1 is None or g1['Count'] == 3), f'sheet qty {s1["todos"][0]["qty"]}, counter max {s1["kill"][0]["luaCounterMax"]}, codex {g1 and g1["Count"]}')
        rows = sorted({r['conditionValue'] for r in s3['kill'][0]['rawListenerRows']})
        sg = {p['levelRow'] for gg in data.spawn_groups['groups'] if gg['questId'] == qid and gg['seq'] == 3 for p in gg['placements']}
        res[f'MRD-{qid}-S3-ROWS'] = (rows == sorted(base_rows) and len(sg) == 1 and (g3 is None or len(g3['Targets']) == 1), f'listener rows {rows}, spawn-groups distinct {sorted(sg)}, codex {g3 and g3["Targets"]}')
    # 65852
    s5, s2 = step(65852, 5), step(65852, 2)
    g5 = goal(65852, 5)
    res['MRD-65852-S5-ACTION'] = ('重劈' in s5['todos'][0]['text'] and bool(C.eobj_placements(data, 2001486)) and (g5 is None or g5['Action'] == 0), f'todo {s5["todos"][0]["text"]!r}, codex action {g5 and g5["Action"]}')
    wp = C.eobj_placements(data, 2000288, 138)
    uses = [e for e in data.npcs(138)['eobjs'] if e['eobjBaseId'] == 2000288 and any(u['questId'] == 65852 and u['seq'] == 2 for u in e.get('questUses', []))]
    g2 = goal(65852, 2)
    res['MRD-65852-S2-WHISTLE'] = ('interact-eobj' in (s2.get('alsoTypes') or []) and len(wp) == 1 and bool(uses) and (g2 is None or 2000288 not in g2['Targets']), f'alsoTypes {s2.get("alsoTypes")}, placements {len(wp)}, codex targets {g2 and g2["Targets"]}')
    # 65853 / 65855
    rows = sorted({r['conditionValue'] for r in step(65853, 5)['kill'][0]['rawListenerRows']})
    sg = {p['levelRow'] for gg in data.spawn_groups['groups'] if gg['questId'] == 65853 and gg['seq'] == 5 for p in gg['placements']}
    res['MRD-65853-S5-ROWS'] = (rows == [3633780, 3633781, 3633884, 3633885] and len(sg) == 1, f'listener rows {rows}, spawn-groups distinct {sorted(sg)}')
    per = {s: sorted({r['conditionValue'] for k in step(65855, s)['kill'] for r in k['rawListenerRows'] if r['actorSpawnSeq'] == s}) for s in (3, 4, 5)}
    un = {u['seq']: u['levelRow'] for u in data.spawn_groups['unnamedPlacements'] if u['questId'] == 65855}
    res['MRD-65855-S345-ROWS'] = (per == {3: [3631814], 4: [3631816], 5: [3631818]} and set(un.values()) == {3631814} and sorted(un) == [3, 4, 5], f'rows per spawnSeq {per}, spawn-groups unnamed {un}')
    return res


def audit_starter_and_advance(data, root, sh):
    """MRD entries of Codex round2-fixes jobs against local data. Returns a list of mismatch strings (empty = agrees)."""
    root = Path(root)
    out = []
    sp = root / CODEX / 'verified.json'
    if sp.exists():
        pl = next(p for p in C.jload(sp)['plans'] if p['Job'] == 'MRD')
        c47 = data.quest(65847)
        if (pl['Quest'], pl['Guild'], pl['Join'], pl['Follow']) != (65847, 65715, 65846, 65848):
            out.append('starter: quest chain ids')
        if pl['Issuer'] != 1000926 or pl['Mentor'] != 1000927 or pl['Receiver'] != 1000927:
            out.append('starter: issuer/mentor/receiver')
        if c47['receiver']['id'] != 1000927:
            out.append('starter: receiver vs class sheet')
        kill = next(s for s in c47['steps'] if s['seq'] == 2)
        todos = [(t['text'], t['qty'], t['luaCounter']['var']) for t in kill['todos']]
        d47 = data.def25(65847)
        dk = [k for s in d47['steps'] if s['seq'] == 2 for k in s['kills']]
        for h, t, k in zip(pl['Hunts'], todos, dk):
            if (h['Count'], h['Counter']) != (t[1], t[2]) or t[0] != '使用斧術討伐' + k['name'] or (h['NameId'], h['BaseId']) != (k['bnpcNameId'], k['bnpcBaseId']):
                out.append(f'starter hunt {h["NameId"]}: {h} vs {t} / {k["name"]}')
            zones = sorted(z for z in (134, 135, 140, 148, 154) if any(a['bnpcName']['id']['value'] == h['NameId'] and a['bnpcBase']['value'] == h['BaseId'] for a in _amb(data, z)))
            if sorted(h['Zones']) != zones:
                out.append(f'starter hunt {h["NameId"]}: zones {h["Zones"]} vs spawn datasets {zones}')
        names = sh.bnpcname([h['NameId'] for h in pl['Hunts']])
        for h, k in zip(pl['Hunts'], dk):
            if sh.ok and names.get(h['NameId']) != k['name']:
                out.append(f'starter hunt {h["NameId"]}: sheet name {names.get(h["NameId"])!r}')
    ap = root / CODEX / 'advance' / 'verified.json'
    if ap.exists():
        for r in (x for x in C.jload(ap)['rules'] if x['Job'] == 'MRD'):
            cq = data.quest(r['Id'])
            if r['Level'] != cq['level']:
                out.append(f'advance {r["Id"]}: level')
            if r['Prior'] != [p['id'] for p in cq['requirements']['previousQuests']] or r['Any'] != (cq['requirements']['previousQuestJoin'] == 'any'):
                out.append(f'advance {r["Id"]}: prerequisites')
            have = {g['Seq'] for g in r['Goals']}
            want = {s['seq'] for s in cq['steps'] if s.get('seq') is not None}
            if have != want:
                out.append(f'advance {r["Id"]}: goal seqs {sorted(have ^ want)} differ')
            for g in r['Goals']:
                s = next((x for x in cq['steps'] if x['seq'] == g['Seq']), None)
                if s and g['Kind'] in ('talk', 'report', 'accept'):
                    ids = [a['id'] for a in s.get('actors', []) if a['role'] in ('target', 'issuer')]
                    if g['Targets'] != ids[:1] and g['Targets'] != ids:
                        out.append(f'advance {r["Id"]} seq {g["Seq"]}: targets {g["Targets"]} vs {ids}')
            act = (cq['rewards'].get('action') or {}).get('id', 0)
            if r['Skill'] != act:
                out.append(f'advance {r["Id"]}: skill {r["Skill"]} vs {act}')
            if r['ChoiceCount'] != len(cq['rewards'].get('optionalItems', [])) if 'ChoiceCount' in r else False:
                out.append(f'advance {r["Id"]}: choice count')
            if sorted(r.get('SystemRewards', [])) != sorted(x['questRewardOtherId'] for x in cq['rewards'].get('systemRewards', [])):
                out.append(f'advance {r["Id"]}: system rewards')
    return out


def _amb(data, z):
    try:
        return data.spawns(z)['ambient']
    except FileNotFoundError:
        return []


def run(root=C.DEFAULT_ROOT, defs=None, use_sheet=True):
    rep = Report()
    data = C.Data(root)
    defs = Path(defs) if defs else C.DEFAULT_DEFS
    sh = Sheets(root, use_sheet)
    if use_sheet and not sh.ok:
        rep.open('TC sheets not readable here: BNpcName / Level sheet checks skipped')
    served = C.served_capabilities(root)
    rep.note(f'served capabilities (event_flow.SUPPORTED_CAPABILITIES): {served}')
    reg = C.jload(defs / 'register.json')
    rep.check(reg['servedCapabilities'] == served, 'register.json capability drift')
    expect_reg = []
    corr = audit_codex(data, root)
    for qid in C.QUESTS:
        d = C.jload(defs / f'{qid}.json')
        cq = data.quest(qid)
        check_header(data, rep, qid, d, cq)
        check_npcs(data, rep, qid, d, cq)
        check_kills(data, rep, sh, qid, d, cq)
        check_eobj(data, rep, qid, d, cq)
        check_caps(data, rep, qid, d, served)
        for c in d['e27']['corrections']:
            ok, why = corr.get(c['id'], (False, 'unknown correction id'))
            rep.check(ok, f'{qid}: correction {c["id"]} no longer holds ({why})')
            rep.note(f'CORRECTION {c["id"]} [{c["label"]}] {why}')
        if d['e27']['servedOnly']:
            expect_reg.append(qid)
    rep.check(reg['register'] == expect_reg, f'register.json register {reg["register"]} != computed {expect_reg}')
    rep.check([b['questId'] for b in reg['blocked']] == list(C.QUESTS), 'register.json blocked list')
    rep.check(reg['enabled'] is False, 'register.json must stay disabled')
    for m in audit_starter_and_advance(data, root, sh):
        rep.open(f'codex MRD entry disagrees with local data: {m}')
    return rep


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=str(C.DEFAULT_ROOT))
    ap.add_argument('--defs', default=None)
    ap.add_argument('--no-sheet', action='store_true')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    r = run(a.root, a.defs, not a.no_sheet)
    if a.json:
        print(json.dumps(r.as_dict(), ensure_ascii=False, indent=1))
    else:
        print(f'checks ok: {r.ok}  errors: {len(r.errors)}  open: {len(r.opens)}')
        for m in r.errors:
            print('ERROR', m)
        for m in r.opens:
            print('OPEN', m)
        for m in r.notes:
            print('NOTE', m)
    sys.exit(1 if r.errors else 0)
