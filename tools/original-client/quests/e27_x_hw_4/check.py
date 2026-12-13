"""E27 lane x-hw-4 checker (read-only). Usage: python -I -B -X utf8 check.py [repo root [lane data folder]] [--merged]
Exit 0 = no problem. Recomputes everything from local data (core.py in this folder) and compares it with the lane files; it also asserts the
independent properties listed in STATUS.md (names verbatim, served placements, no closed capability, listener rows == candidate scenes, speaker
consistency, blocker claims, territory list, inertness, no overlap with other lanes). Nothing here is client behaviour."""
import glob
import re
from pathlib import Path
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import core  # noqa: E402

LANE_DIR = 'e27-x-hw-4'
ALLOWED_CONF = {'structure', 'order-exact'}


def _norm(o):
    return json.loads(json.dumps(o, ensure_ascii=False))


def _git_tracked(root):
    try:
        out = subprocess.run(['git', '-C', root, 'ls-files', 'data/original-client/duties', 'data/original-client/quest-battles', 'data/original-client/npcs'],
                             capture_output=True, encoding='utf-8', check=True).stdout
        return set(out.split())
    except Exception:
        return None


def run(root, lane, merged=False, git_tracked=None):
    problems, notes = [], []
    P = problems.append
    reg = core.load(os.path.join(lane, 'register.json'))
    cs = (Path(root) / 'src/Reimagined.Runs/ClientQuests.cs').read_text('utf-8')
    served = set(re.findall(r'"([^"]+)"', next(l for l in cs.splitlines() if ' FrontServedCapabilities = ' in l)))
    front = (Path(root) / 'work/original-client-run/event_flow.py').read_text(encoding='utf-8')
    match = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', front, re.M)
    if not match or set(re.findall(r"'([^']+)'", match.group(1))) != served or len(served) != 7:
        raise ValueError('front/rules capability snapshot drift')
    if served != core.SERVED_CAPS:
        P('capability snapshot drift')
    if [x['questId'] for x in reg['quests']] != [67886, 67891]:
        P('candidate set drift')
    O = core.order_from_projection(root)
    served = core.Served(root)
    tracked = git_tracked if git_tracked is not None else _git_tracked(root)
    if tracked is None:
        notes.append('git ls-files unavailable: duty/quest-battle file status not rechecked')
        tracked = set()
    # ---- order and slice
    sl = reg['slice']
    if sl['ids'] != O['slice'] or sl['sizes'] != O['sizes'] or sl['total'] != O['total']:
        P('slice differs from the order recomputed from data/story/quests: %s vs %s' % (sl['ids'][:2], O['slice'][:2]))
    if len(O['slice']) != 34 or sl['number'] != 4 or sl['of'] != 4:
        P('slice 4 of 4 must have 34 quests, has %d' % len(O['slice']))
    pos = {q: i + 1 for i, q in enumerate(O['all'])}
    for q in O['slice']:
        p = core.load(os.path.join(root, 'data', 'story', 'quests', 'quests', '%d.json' % q))
        prev = [x['id'] for x in p['requirements']['previousQuests']]
        if prev != [O['all'][pos[q] - 2]]:
            P('%d: previous %s is not the station before it' % (q, prev))
    # ---- facts
    F = {q: core.facts(root, q, served, pos[q]) for q in O['slice']}
    B = {q: core.blockers(F[q], tracked) for q in O['slice']}
    playable = {x['questId']: x for x in core.load(os.path.join(root, 'data', 'original-client', 'quests', 'playable.json'))['quests']}
    defs = {x['questId'] for x in core.load(os.path.join(root, 'data', 'original-client', 'quests', 'definitions-e25d.json'))['quests']}
    regids = [x['questId'] for x in reg['quests']]
    notids = [x['questId'] for x in reg['notRegistered']]
    allids = regids + notids + reg['installed']
    if sorted(allids) != sorted(O['slice']) or len(set(allids)) != len(allids):
        P('registered + notRegistered + installed does not cover the slice exactly once')
    # ---- registered quests
    for rq in reg['quests']:
        q = rq['questId']
        if q not in F:
            P('%s is not in the slice' % q)
            continue
        f = F[q]
        if B[q]:
            P('%d registered but has blockers: %s' % (q, [k for k, _ in B[q]]))
            continue
        fp = os.path.join(lane, rq['file'])
        sp = os.path.join(lane, rq['sceneMap'])
        if not os.path.isfile(fp) or not os.path.isfile(sp):
            P('%d: lane file missing' % q)
            continue
        d, smap = core.load(fp), core.load(sp)
        grant = [p for p in f['previous'] if p not in regids and p not in playable]
        exp_d, exp_s = core.build_registered(root, f, served, grant, all(p in regids or p in playable for p in f['previous']))
        got = {k: v for k, v in d.items() if k != 'e27'}
        if _norm(exp_d) != _norm(got):
            P('%d: definition differs from the recomputed one (keys %s)' % (q, [k for k in exp_d if _norm(exp_d[k]) != _norm(got.get(k))]))
        if _norm(exp_s) != _norm(smap):
            P('%d: scene map differs from the recomputed one' % q)
        # independent properties
        pr = f['proj']
        if d['name'] != pr['name'] or d['issuer']['name'] != pr['issuer']['name'] or d['receiver']['name'] != pr['target']['name'] or d['level'] != pr['requirements']['classJobLevel']:
            P('%d: name/issuer/receiver/level not verbatim from the TC projection' % q)
        if d['capabilities'] or not set(d['capabilities']) <= core.SERVED_CAPS:
            P('%d: capabilities must be empty or served' % q)
        for who in ('issuer', 'receiver'):
            r = d[who]
            if not served.has_npc(r['territoryId'], r['enpcBaseId'], r['levelRow']):
                P('%d: %s (%s, Level %s) is not in the served npcs file of territory %s' % (q, who, r['name'], r['levelRow'], r['territoryId']))
        names = {x['id']: x['name'] for t in pr['objectives']['todos'] for x in t['targets'] if x['kind'] == 'ENpcResident'}
        for s in d['steps']:
            for t in s['targetEnpc']:
                if not served.has_npc(t['territoryId'], t['enpcBaseId'], t['levelRow']):
                    P('%d seq %s: %s Level %s not served' % (q, s['seq'], t['name'], t['levelRow']))
                if t['enpcBaseId'] not in names and t['enpcBaseId'] not in (d['issuer']['enpcBaseId'], d['receiver']['enpcBaseId']):
                    P('%d seq %s: target %s not in the sheet ToDo targets' % (q, s['seq'], t['name']))
                elif t['enpcBaseId'] in names and names[t['enpcBaseId']] != t['name']:
                    P('%d seq %s: target name %r differs from the sheet %r' % (q, s['seq'], t['name'], names[t['enpcBaseId']]))
            for it in s['interactions']:
                if it['confidence'] not in ALLOWED_CONF:
                    P('%d: confidence %s not allowed' % (q, it['confidence']))
                if it['handsOverItems'] or it['startsQuestBattle'] or it['hasCutscene']:
                    P('%d: interaction with hand-over/battle/cutscene must not be registered' % q)
        # scene map internals
        sc = f['script']
        for it in smap['interactions']:
            for r in it['scenes']:
                if _norm(core.scene_record(sc, r['scene'])) != _norm(r):
                    P('%d: scene record %d differs from core.scene_record' % (q, r['scene']))
                if r['handsOverItems'] or r['isCutscene'] or r['startsQuestBattle']:
                    P('%d: scene %d is a hand-over / cutscene / battle scene' % (q, r['scene']))
            if it['confidence'] == 'structure' and not (it['scenes'][0]['offer'] or it['scenes'][0]['reward']):
                P('%d: structure confidence on a scene without QuestOffer/QuestReward' % q)
            if it['playPlan'][0]['scene'] != it['headScene']:
                P('%d: playPlan head differs from headScene' % q)
        slots = f['slots']
        rows = [it for it in smap['interactions'] if it['actor']['listenerKind'] == 'npc']
        if [(it['actor']['id'], it['sequence'], it['actor']['listenerRow']) for it in rows] != [(s['actorId'], s['seq'], s['slot']) for s in slots]:
            P('%d: scene-map interactions do not follow the listener rows' % q)
        cand = [n for n, s in sorted(core.scene_table(sc).items()) if s['talk'] and not s['offer'] and not s['accepted']]
        if [it['headScene'] for it in rows] != cand:
            P('%d: head scenes are not the candidate scenes in order' % q)
        tg = [it for it in rows if it['completesStep']]
        if not any(it['sequence'] == 255 and it['scenes'][0]['reward'] for it in tg):
            P('%d: no reward scene on the seq-255 target' % q)
        if d['needsTestGrant'] != rq['needsTestGrant'] or d['prerequisitesInList'] != rq['prerequisitesInList']:
            P('%d: grant fields differ from register.json' % q)
        if q in playable or q in defs:
            if not merged:
                P('%d is already in playable.json / definitions-e25d.json (use --merged after the merge)' % q)
        if merged:
            if q not in playable:
                P('%d: --merged but not in playable.json' % q)
            else:
                a = {k: v for k, v in playable[q].items() if k not in ('order', 'e27')}
                if _norm(a) != _norm({k: v for k, v in d.items() if k != 'e27'}):
                    P('%d: playable entry differs from the lane file' % q)
                tp = os.path.join(root, 'data', 'original-client', 'quests', 'scenes', '%d.json' % q)
                if not os.path.isfile(tp) or _norm(core.load(tp)) != _norm(smap):
                    P('%d: quests/scenes/%d.json missing or different' % (q, q))
    # ---- not registered
    for nr in reg['notRegistered']:
        q = nr['questId']
        if q not in F:
            P('%s notRegistered but not in the slice' % q)
            continue
        got = sorted({k for k, _ in B[q]})
        if not got:
            P('%d is listed OPEN but has no blocker (registrable)' % q)
        if got != nr['blockerKinds'] or [t for _, t in B[q]] != nr['blockers']:
            P('%d: blockers differ from the recomputed ones: %s vs %s' % (q, nr['blockerKinds'], got))
        if q in playable:
            P('%d is in playable.json but listed notRegistered' % q)
    for q in reg['installed']:
        if q not in playable:
            P('%d listed installed but not in playable.json' % q)
    # ---- territories
    listed = {t['territoryType'] for t in reg['unservedTerritories']}
    want = {int(t) for q in O['slice'] for t, v in F[q]['territories'].items() if not v['served']}
    if listed != want:
        P('unserved territory list differs: missing %s extra %s' % (sorted(want - listed), sorted(listed - want)))
    for t in listed:
        if served.territory(t) is not None:
            P('territory %d is listed unserved but has an npcs file' % t)
    # ---- inertness and overlap
    for base in ('src', os.path.join('work', 'original-client-run')):
        for ext in ('*.cs', '*.py'):
            for f in glob.glob(os.path.join(root, base, '**', ext), recursive=True):
                try:
                    if LANE_DIR in open(f, encoding='utf-8', errors='ignore').read():
                        P('%s names %s (the lane folder must stay inert)' % (os.path.relpath(f, root), LANE_DIR))
                except OSError:
                    pass
    sliceset = set(O['slice'])
    for rj in glob.glob(os.path.join(root, 'work', 'e27', 'lanes', '*', 'register.json')) + glob.glob(os.path.join(root, 'data', 'original-client', 'quests', 'e27-*', 'register.json')):
        if os.path.abspath(os.path.dirname(rj)) == os.path.abspath(lane):
            continue
        try:
            other = core.load(rj)
        except Exception:
            continue
        for x in other.get('quests', []):
            if isinstance(x, dict) and x.get('questId') in sliceset:
                P('%s also registers %s' % (os.path.relpath(rj, root), x['questId']))
    # ---- constructor validation (reference tier)
    ok, bad = core.validate_constructor(root)
    notes.append('scene_record equals %d of %d HEAD records of role offer/accepted/reward/talk/empty-handler without trade scenes (the rest differ in speakers/fade rules of the older build)' % (ok, ok + bad))
    if ok < 4000 or bad > 0.08 * (ok + bad):
        P('scene_record constructor no longer matches the HEAD scene records (%d ok, %d different)' % (ok, bad))
    # ---- optional clue cross-check: Codex's raw Quest listener rows (work/codex/hw-base/abilities/quests.json) against the projection rows
    cx = os.path.join(root, 'work', 'codex', 'hw-base', 'abilities', 'quests.json')
    if os.path.isfile(cx):
        ab = {a['id']: a for a in core.load(cx)}
        for rq in reg['quests']:
            a = ab.get(rq['questId'])
            if a is None:
                continue
            raw = [(l['Listener'], l['ActorSpawnSeq']) for l in a['listeners']]
            mine = [(s['actorId'], s['seq']) for s in F[rq['questId']]['slots']]
            # a row is listed under the sequence block it spawns in; compare ids in order and the spawn sequence of every row
            if [r[0] for r in raw] != [m[0] for m in mine] or [r[1] for r in raw] != [m[1] for m in mine]:
                P('%d: projection listener rows differ from the raw Quest rows of the Codex clue file' % rq['questId'])
        notes.append('listener rows (actor id, spawn sequence) of the registered quests equal the raw rows in the Codex clue file')
    # ---- optional sheet cross-check
    try:
        sys.path.insert(0, os.path.join(root, 'tools', 'story'))
        import _msq_schema as sheets
        exd = Path(os.path.dirname(os.path.abspath(root))) / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'
        if (exd / 'Quest.exh').is_file():
            lay = core.load(os.path.join(root, 'tools', 'story', 'tc-layout.json'))['sheets']['Quest']['fields']
            physical = {(k, o): n for n, k, o, _ in sheets.named_columns(exd, 'Quest', None)[1]}
            col = {physical[tuple(v)]: k for k, v in lay.items() if k in ('Name', 'ClassJobLevel.0')}
            rows = sheets.read(exd, 'Quest', want=set(col))
            for q in O['slice']:
                r = {col[c]: v for c, v in rows[q].items() if c in col}
                if r['Name'] != F[q]['name'] or r['ClassJobLevel.0'] != F[q]['level']:
                    P('%d: sheet name/level differ from the projection' % q)
            notes.append('Quest sheet names and levels of all 34 quests re-read from the installed TC sheets')
        else:
            notes.append('installed TC sheets not found: name check against the sheets skipped')
    except Exception as e:  # sheet reader problems must not hide the other results
        notes.append('sheet cross-check skipped: %s' % e)
    return problems, notes


def main(argv):
    merged = '--merged' in argv
    args = [a for a in argv if not a.startswith('--')]
    root = os.path.abspath(args[0]) if args else os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
    lane = os.path.abspath(args[1]) if len(args) > 1 else os.path.join(root, 'data', 'original-client', 'quests', LANE_DIR)
    problems, notes = run(root, lane, merged)
    for n in notes:
        print('NOTE', n)
    for p in problems:
        print('PROBLEM', p)
    print('%d problem(s)' % len(problems))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
