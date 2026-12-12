"""E27 lane x-ew-1 checker (read-only on everything but its own scratch). Re-derives the slice from the TC sheets and validates the lane data.
Usage: python -I -B -X utf8 check_xew1.py [--selftest]
Env: XEW1_ROOT = repo root (default: four levels above the lane folder), XEW1_DIR = lane data folder (default: this file's folder).
Exit 0 = no failures."""
import copy
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(os.environ.get('XEW1_DIR') or Path(__file__).resolve().parent)
ROOT = Path(os.environ.get('XEW1_ROOT') or Path(__file__).resolve().parents[4])
sys.path.insert(0, str(ROOT / 'tools' / 'story'))
import _msq_schema as sheets  # noqa: E402

EXD = ROOT.parent / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'
SERVED = {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene'}
SLICE_NO, SLICES, TOTAL = 1, 4, 155


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def derive():
    layout = load(ROOT / 'tools' / 'story' / 'tc-layout.json')['sheets']['Quest']
    assert hashlib.sha256(open(EXD / 'Quest.exh', 'rb').read()).hexdigest() == layout['headerSha256']
    physical = {(k, o): n for n, k, o, _ in sheets.named_columns(EXD, 'Quest', None)[1]}
    col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
    quest = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(EXD, 'Quest', want=set(col)).items()}
    tree = sheets.read(EXD, 'ScenarioTree', want={'Column0', 'Column6'})
    enpc = sheets.read(EXD, 'ENpcResident', want={'Column0'})
    global CFC
    CFC = sheets.read(EXD, 'ContentFinderCondition', want={'Column1', 'Column3', 'Column43'})
    src = sorted((i for i in tree if i in quest and quest[i]['Expansion'] == 4 and quest[i]['JournalGenre'] in (11, 12)), key=lambda i: (tree[i]['Column6'], i))
    n = len(src)
    base, extra = divmod(n, SLICES)
    sizes = [base + (1 if k < extra else 0) for k in range(SLICES)]
    return quest, enpc, src, sizes


def check_all(reg, inv, drafts, quest, enpc, src, sizes, fails):
    def chk(ok, msg):
        if not ok:
            fails.append(msg)
    start = sum(sizes[:SLICE_NO - 1])
    sl = src[start:start + sizes[SLICE_NO - 1]]
    chk(len(src) == TOTAL, 'Endwalker MSQ count %d != %d' % (len(src), TOTAL))
    chk(reg['slice']['ids'] == sl, 'register slice ids differ from the sheet-derived slice %d' % SLICE_NO)
    chk(reg['slice']['sizes'] == sizes and reg['slice']['total'] == len(src), 'slice sizes/total differ')
    chk(reg['slice']['previousSliceLast'] == (src[start - 1] if start else None), 'previousSliceLast differs')
    nxt = start + len(sl)
    chk(reg['slice']['nextSliceFirst'] == (src[nxt] if nxt < len(src) else None), 'nextSliceFirst differs')
    chk([q['id'] for q in inv['quests']] == sl, 'inventory ids/order differ from the slice')
    chk(reg['registered'] is False and reg['enabled'] is False and reg['live'] is False, 'register must be inert (registered/enabled/live false)')
    chk(set(reg['servedCapabilities']) == SERVED, 'servedCapabilities differ from the host set')
    pos = {q: k for k, q in enumerate(src)}
    by = {q['id']: q for q in inv['quests']}
    for qid in sl:
        q, r = quest[qid], by[qid]
        chk(r['name'] == q['Name'], '%d name %r != sheet %r' % (qid, r['name'], q['Name']))
        chk(r['level'] == q['ClassJobLevel.0'], '%d level differs' % qid)
        prev = [q['PreviousQuest.%d' % j] for j in range(3) if q['PreviousQuest.%d' % j]]
        chk(r['previous'] == prev, '%d previous differs' % qid)
        chk(all(pos.get(p, -1) < pos[qid] for p in prev if p in pos), '%d has a previous quest later in the order' % qid)
        for who in ('issuer', 'receiver'):
            e = r[who]
            chk(e['name'] == enpc[e['id']]['Column0'], '%d %s name %r != ENpcResident %d' % (qid, who, e['name'], e['id']))
        chk(r['position'] == start + sl.index(qid) + 1, '%d position' % qid)
        chk(set(r['closedCapabilities']) == set(r['capabilities']) - SERVED, '%d closedCapabilities inconsistent' % qid)
        chk(r['registrable'] == (not r['blockers']), '%d registrable/blockers inconsistent' % qid)
        for c in r['contentRows']:
            if c['cfc'] is not None:
                row = CFC[c['cfc']]
                chk(row['Column3'] == c['value'] and row['Column1'] == c['territory'] and row['Column43'] == c['name'], '%d content row CFC %s differs from the sheet' % (qid, c['cfc']))
        sk = {x['kind'] for s in load(ROOT / 'data' / 'story' / 'scenes' / ('%d.json' % qid))['scenes'] for x in s['steps']}
        chk(r['scriptKindsBeyondServed'] == sorted(sk - set(reg['playableScriptKinds'])), '%d scriptKindsBeyondServed differs from the decoded script' % qid)
        chk(('script-kind-unverified' in r['blockerKinds']) == bool(r['scriptKindsBeyondServed']), '%d script-kind blocker flag' % qid)
        sb = any(t['standingBy'] for t in load(ROOT / 'data' / 'story' / 'quests' / 'quests' / ('%d.json' % qid))['objectives']['todos'])
        chk(('standby-step' in r['blockerKinds']) == sb, '%d standby blocker differs from the ToDo standingBy flags' % qid)
        chk(bool(r['questBattles']) == ('quest-battle' in r['capabilities']) and bool(r['instanceContent']) == ('instance-duty' in r['capabilities']), '%d QB/duty capability flags' % qid)
        # unserved territory claim = no NPC data file (the same test the front uses)
        for t in r['territories']:
            has = (ROOT / 'data' / 'original-client' / 'npcs' / ('%d.json' % t)).is_file()
            chk((t in r['unservedTerritories']) == (not has), '%d territory %d served claim differs from the npcs folder' % (qid, t))
        for s in r['steps']:
            for t in s['targets']:
                if t['kind'] == 'ENpc':
                    chk(t['name'] == enpc[t['id']]['Column0'], '%d step target %d name differs' % (qid, t['id']))
    chk(set(reg['quests']) <= {r['id'] for r in inv['quests'] if r['registrable']}, 'register.quests contains a blocked quest')
    for qid in reg['quests']:
        chk(not by[qid]['closedCapabilities'] and not by[qid]['unservedTerritories'], '%d registered with a closed capability or unserved territory' % qid)
    chk(set(reg['draftsOnly']) == set(drafts), 'draftsOnly differs from the draft files')
    for qid, d in drafts.items():
        chk(d['enabled'] is False and d['registered'] is False, '%d draft must be inert' % qid)
        chk(not by[qid]['closedCapabilities'] and not by[qid]['questBattles'] and not by[qid]['instanceContent'], '%d draft has a closed capability/QB/duty' % qid)
        chk(d['name'] == quest[qid]['Name'], '%d draft name' % qid)
    pl = ROOT / 'data' / 'original-client' / 'quests' / 'playable.json'
    if pl.is_file():
        have = {q['questId'] for q in load(pl)['quests']}
        chk(not (have & set(sl)), 'quests already in playable.json: %s' % sorted(have & set(sl)))
    pk = set()
    for q in load(pl)['quests'] if pl.is_file() else []:
        p = ROOT / 'data' / 'story' / 'scenes' / ('%d.json' % q['questId'])
        if p.is_file():
            pk |= {x['kind'] for s in load(p)['scenes'] for x in s['steps']}
    chk(set(reg['playableScriptKinds']) == pk, 'playableScriptKinds differs from the playable.json scripts')
    for t in reg['territories']:
        chk(isinstance(t['bg'], str) and t['placeName'], 'territory %s lacks TerritoryType bg/PlaceName' % t['id'])


def main():
    quest, enpc, src, sizes = derive()
    reg = load(HERE / 'register.json')
    inv = load(HERE / 'inventory.json')
    drafts = {int(p.stem): load(p) for p in HERE.glob('[0-9]*.json')}
    fails = []
    check_all(reg, inv, drafts, quest, enpc, src, sizes, fails)
    npass = 0
    if '--selftest' in sys.argv:
        # planted mistakes: each must be caught by its own message
        def planted(mut, needle):
            nonlocal npass
            r2, i2, d2 = copy.deepcopy(reg), copy.deepcopy(inv), copy.deepcopy(drafts)
            mut(r2, i2, d2)
            f = []
            check_all(r2, i2, d2, quest, enpc, src, sizes, f)
            if any(needle in x for x in f):
                npass += 1
            else:
                fails.append('selftest: mistake not caught: ' + needle)
        planted(lambda r, i, d: i['quests'][0].__setitem__('name', 'X'), 'name')
        planted(lambda r, i, d: i['quests'][0].__setitem__('level', 1), 'level differs')
        planted(lambda r, i, d: r.__setitem__('enabled', True), 'inert')
        planted(lambda r, i, d: r['quests'].append(i['quests'][1]['id']), 'blocked quest')
        planted(lambda r, i, d: r['slice']['ids'].reverse(), 'slice ids differ')
        planted(lambda r, i, d: i['quests'][0]['issuer'].__setitem__('name', 'X'), 'issuer name')
        planted(lambda r, i, d: i['quests'][0].__setitem__('unservedTerritories', []), 'served claim')
        planted(lambda r, i, d: next(iter(d.values())).__setitem__('enabled', True), 'draft must be inert')
        planted(lambda r, i, d: next(q for q in i['quests'] if q['contentRows'])['contentRows'][0].__setitem__('name', 'X'), 'content row CFC')
        planted(lambda r, i, d: r['slice'].__setitem__('nextSliceFirst', 1), 'nextSliceFirst')
        planted(lambda r, i, d: i['quests'][0].__setitem__('scriptKindsBeyondServed', ['x']), 'scriptKindsBeyondServed')
        planted(lambda r, i, d: next(q for q in i['quests'] if 'standby-step' in q['blockerKinds'])['blockerKinds'].remove('standby-step'), 'standby blocker')
        planted(lambda r, i, d: r['playableScriptKinds'].append('x'), 'playableScriptKinds')
        planted(lambda r, i, d: r['quests'].append(next(q for q in i['quests'] if q['questBattles'])['id']), 'blocked quest')
    print('check_xew1: %d failures%s' % (len(fails), (', %d selftests caught' % npass) if npass else ''))
    for f in fails:
        print('  FAIL', f)
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
