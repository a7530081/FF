"""E27 lane c5-arr-post: reconciled station table for the main story after the 2.0 credits (2.1-2.55, stations 142-221).

Read-only. Builds or checks data/original-client/quests/e27-arr-post/{stations.json,register.json} from:
  - data/original-client/quests/msq-arr.json        convergenceSuffix (station numbering of work/e26/plan/msq-c.md section 0)
  - the installed TC sheets (Quest, ScenarioTree) through tools/story/_msq_schema.py (no rescan, row-filtered reads)
  - data/original-client/quests/playable.json and definitions-e25d.json
  - work/codex/arr-post/scope.json + work/codex/arr-base/quest-status.json (Codex PROPOSAL data, compared only)
  - optionally the three lane registers (msq2x-21-23, msq2x-24-25, msq2x-255) from a folder where their patches were applied

Usage:
  arr_post.py build --repo-root R --out DIR [--lanes L]     writes stations.json + register.json to DIR only
  arr_post.py check --repo-root R [--defs DIR] [--lanes L] [--merged] [--json]
Exit 0 = no error.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

INSTALL_EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
QUEST_SCHEMA = 'state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml'
# state/ is not tracked by git; work/lane-leves/schemas/Quest.yml is a tracked, byte-identical copy of the pinned schema (same SHA-256),
# used when the pinned file is absent (clean clone). The hash is taken after CRLF -> LF, so a checkout with core.autocrlf=true matches.
# Any other content is refused (REVIEW nit 1).
QUEST_SCHEMA_TRACKED = 'work/lane-leves/schemas/Quest.yml'
QUEST_SCHEMA_SHA256 = '014d8b64847c68699e16a198b2066e48c5836d7d6ef793a1fe4a67bd422fd6ce'


def quest_schema(repo):
    for rel in (QUEST_SCHEMA, QUEST_SCHEMA_TRACKED):
        p = Path(repo) / rel
        if p.exists():
            got = hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
            if got != QUEST_SCHEMA_SHA256:
                raise ValueError('Quest schema %s has sha256 %s, expected the pinned %s' % (rel, got, QUEST_SCHEMA_SHA256))
            return p
    raise FileNotFoundError('pinned Quest schema missing: %s or %s' % (QUEST_SCHEMA, QUEST_SCHEMA_TRACKED))
FIRST, LAST = 142, 221
LANE_DIRS = {'msq2x-21-23': 'e27-msq2x-21-23', 'msq2x-24-25': 'e27-msq2x-24-25', 'msq2x-255': 'e27-msq2x-255'}
# One owner per station.  Stations 206-221 are covered by both msq2x-24-25 and msq2x-255; msq2x-255 is the chosen version.
OWNER = [((142, 179), 'msq2x-21-23'), ((180, 205), 'msq2x-24-25'), ((206, 221), 'msq2x-255')]
SUPERSEDED = [{'lane': 'msq2x-24-25', 'stations': [206, 221], 'by': 'msq2x-255',
               'questIds': [65963], 'action': 'drop 65963 from e27-msq2x-24-25/register.json open[] at merge (msq2x-255 registers it); '
               'the other 206-221 rows of msq2x-24-25 (inventory/open/installed) are a duplicate listing, not used'}]
DEFS_REL = 'data/original-client/quests/e27-arr-post'


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def owner_of(st):
    for (a, b), lane in OWNER:
        if a <= st <= b:
            return lane
    raise ValueError(st)


class Sheets:
    def __init__(self, repo, exd=INSTALL_EXD):
        sys.path.insert(0, str(Path(repo) / 'tools' / 'story'))
        import _msq_schema as S  # noqa: E402
        self.S, self.repo, self.exd = S, Path(repo), Path(exd)

    def quest(self, ids):
        return self.S.read(self.exd, 'Quest', quest_schema(self.repo), rows=set(ids))

    def tree(self, ids):
        return self.S.read(self.exd, 'ScenarioTree', None, rows=set(ids))


def load_lanes(lanes):
    """Returns {questId: (lane, status, detail)} from the lane registers, plus raw registers."""
    if not lanes:
        return None, {}
    base = Path(lanes) / 'data/original-client/quests'
    raw = {lane: jload(base / d / 'register.json') for lane, d in LANE_DIRS.items()}
    out = {}

    def put(lane, qid, status, detail):
        out.setdefault(qid, {})[lane] = (status, detail)
    r = raw['msq2x-21-23']
    for e in r['quests']:
        put('msq2x-21-23', e['questId'], 'registered', e['file'])
    for e in r['installed']:
        put('msq2x-21-23', e['questId'], 'installed', '')
    for e in r['notRegistered']:
        put('msq2x-21-23', e['questId'], 'open', '; '.join(e['blockers']))
    r = raw['msq2x-24-25']
    for e in r['quests']:
        put('msq2x-24-25', e['questId'], 'registered', e['definition'])
    for e in r['installed']:
        put('msq2x-24-25', e['questId'], 'installed', '')
    for e in r['open']:
        put('msq2x-24-25', e['questId'], 'open', e['blocker'])
    r = raw['msq2x-255']
    for e in r['register']:
        put('msq2x-255', e['questId'], 'registered', e['definition'])
    for e in r['installed']:
        put('msq2x-255', e['questId'], 'installed', e.get('note', ''))
    for e in r['open']:
        put('msq2x-255', e['questId'], 'open', e['blocker'])
    return out, raw


# Codex rows whose status differs from the chosen lane version, with the decision (re-checked against local data; see STATUS.md).
CODEX_DECISIONS = {
    69415: ('lane', '接 lane msq2x-21-23: Codex 等實機 (scene order only); lane grounds seq 2 on speaker key FUFULUPA (data/story/scenes/69415.json) and registers it'),
    66993: ('lane', '接 lane msq2x-21-23: Codex 等實機; lane remaps seq 2/5/8 by speaker keys + actor define order and registers it'),
    65588: ('lane', '接 lane msq2x-24-25: Codex OPEN "steps [2] have no scene mapping"; lane maps seq 2 伊爾伯德 -> scene 6 from the IsAcceptEvent order (10 branches = 10 scenes)'),
    65963: ('lane', '接 lane msq2x-255 (over msq2x-24-25 OPEN): every decoded scene 0-12 used once, event-order rule; relocation POPRANGE0/1 and YesNo No-status stay OPEN'),
    66979: ('lane', '先留 (lane msq2x-21-23 OPEN): Codex 等實機 says only scene order; local ToDo of seq 255 is an emote (安撫) objective and the map contradicts speaker keys'),
    66996: ('lane', '先留 (lane msq2x-21-23 OPEN): Codex 等實機; seq 2 deliver-item qty 8 to 8 NPCs ends on the first trade in HEAD rules; QuestTradeMulti.cs is working-tree only, not in HEAD'),
    65614: ('lane', '先留 (lane msq2x-24-25 OPEN): Codex 等實機; seq 3 YesNo scene 6 + cutscene scene 7 in one talk and SEQ_4 absent from IsAcceptEvent'),
}


def build(repo, lanes=None, exd=INSTALL_EXD):
    repo = Path(repo)
    qdir = repo / 'data/original-client/quests'
    suffix = jload(qdir / 'msq-arr.json')['convergenceSuffix']
    ids = suffix[FIRST - 1:LAST]
    play = {q['questId']: q for q in jload(qdir / 'playable.json')['quests']}
    defs = {q['questId']: q for q in jload(qdir / 'definitions-e25d.json')['quests']}
    scope = {r['id']: r for r in jload(repo / 'work/codex/arr-post/scope.json')['quests']}
    sh = Sheets(repo, exd)
    q = sh.quest(ids + [67116])
    t = sh.tree(ids)
    lane_status, _ = load_lanes(lanes)
    post = set(ids)
    rows = []
    for n, i in enumerate(ids):
        st = FIRST + n
        prev = [q[i]['PreviousQuest[%d]' % k] for k in range(3) if q[i]['PreviousQuest[%d]' % k]]
        nxt = sorted(j for j in post | {67116} if i in [q[j]['PreviousQuest[%d]' % k] for k in range(3)])
        own = owner_of(st)
        row = {
            'station': st, 'questId': i, 'name': q[i]['Name'], 'nativeId': q[i]['Id'],
            'scenarioTree': {'order': t[i]['Column6'], 'label': t[i]['Column4']},
            'previous': prev, 'previousJoin': {1: 'all', 2: 'any'}.get(q[i]['PreviousQuestJoin'], q[i]['PreviousQuestJoin']),
            'next': nxt,
            'inPlayable': i in play, 'playableOrder': play[i].get('order') if i in play else None,
            'capabilities': (defs.get(i) or {}).get('capabilities', []),
            'codex': {'status': scope[i]['proposalStatus'], 'inDefaultQuestCatalog': scope[i]['inDefaultQuestCatalog']} if i in scope else None,
            'owner': own,
        }
        if lane_status is not None:
            ls = lane_status.get(i, {})
            status, detail = ls.get(own, (None, None))
            row['laneStatus'] = status
            row['laneDetail'] = detail
            row['otherLanes'] = {k: v[0] for k, v in sorted(ls.items()) if k != own}
        if i in CODEX_DECISIONS:
            row['decisionVsCodex'] = CODEX_DECISIONS[i][1]
        rows.append(row)
    return rows


def summarize(rows):
    c = {'installed': 0, 'registered': 0, 'open': 0}
    for r in rows:
        if r['inPlayable']:
            c['installed'] += 1
        elif r.get('laneStatus') == 'registered':
            c['registered'] += 1
        else:
            c['open'] += 1
    return c


def register_doc(rows):
    return {
        'schema': 'e27-lane-register/1',
        'lane': 'c5-arr-post',
        'status': 'engineering data only; nothing played in the client',
        'scope': {'stations': [FIRST, LAST], 'from': 'msq-arr.json convergenceSuffix', 'quests': len(rows)},
        'quests': [],
        'questsNote': 'no new definition: all 80 have definitions-e25d records; the 4 that can be registered are authored by the owning lanes (see stations.json laneDetail)',
        'stations': 'stations.json',
        'owners': [{'stations': list(a), 'lane': l} for a, l in OWNER],
        'superseded': SUPERSEDED,
        'counts': summarize(rows),
        'codexDecisions': [{'questId': k, 'decision': v[1]} for k, v in sorted(CODEX_DECISIONS.items())],
        'notAdopted': [
            {'source': 'work/codex/arr-post/five-sages (FiveSages.cs)', 'questId': 66711,
             'decision': '要改 (rule) / 先留 (code): HEAD Talk() advances 66711 seq 1 after the first of five talks (todos qty 0, five counters); '
                         'a quest-specific FiveSages.cs would be a second rule set beside Credit/IC-QSTEP-1 and lane msq-b counterMax proposal; owner decision'},
            {'source': 'work/codex/arr-post/{two-talks,three-talks,two-step-zero,65855-objects,ultima*,waking-sands-doors,duty-867,solo-*,optional-quests}',
             'decision': 'out of range (2.0 quests or other genres); not reconciled here'},
        ],
        'switches': [],
        'merge': ['nothing to append: this folder only carries the reconciled table',
                  'apply the three lane merges (msq2x-21-23, msq2x-24-25, msq2x-255) with the superseded entry dropped',
                  'rerun arr_post.py check --merged --lanes <applied lane folder>'],
    }


def drop_superseded(qid, other):
    other = dict(other or {})
    for s in SUPERSEDED:
        if qid in s['questIds']:
            other.pop(s['lane'], None)
    return other


def check(repo, defs_dir=None, lanes=None, merged=False, exd=INSTALL_EXD):
    repo = Path(repo)
    defs_dir = Path(defs_dir) if defs_dir else repo / DEFS_REL
    errs = []
    stored = jload(defs_dir / 'stations.json')
    reg = jload(defs_dir / 'register.json')
    rows = stored['stations']
    fresh = build(repo, lanes, exd)
    keys = ['station', 'questId', 'name', 'nativeId', 'scenarioTree', 'previous', 'previousJoin', 'next', 'capabilities', 'codex', 'owner']
    if len(rows) != LAST - FIRST + 1:
        errs.append('stations.json has %d rows, expected %d' % (len(rows), LAST - FIRST + 1))
    by = {r['questId']: r for r in rows}
    for f in fresh:
        s = by.get(f['questId'])
        if s is None:
            errs.append('station %d quest %d missing' % (f['station'], f['questId']))
            continue
        for k in keys:
            if s.get(k) != f.get(k):
                errs.append('quest %d %s: stored %r, data %r' % (f['questId'], k, s.get(k), f.get(k)))
        if not merged:
            for k in ('inPlayable', 'playableOrder'):
                if s.get(k) != f.get(k):
                    errs.append('quest %d %s: stored %r, HEAD %r' % (f['questId'], k, s.get(k), f.get(k)))
        if lanes:
            for k in ('laneStatus', 'laneDetail', 'otherLanes'):
                a_, b_ = s.get(k), f.get(k)
                if k == 'otherLanes':   # a superseded duplicate listing may disappear at merge (the documented 65963 drop): not a difference
                    a_, b_ = drop_superseded(f['questId'], a_), drop_superseded(f['questId'], b_)
                if a_ != b_:
                    errs.append('quest %d %s: stored %r, lanes %r' % (f['questId'], k, s.get(k), f.get(k)))
        # status consistency
        if not merged and s.get('inPlayable') and s.get('laneStatus') not in (None, 'installed'):
            errs.append('quest %d is in playable.json but its lane says %s' % (s['questId'], s.get('laneStatus')))
        if not s.get('inPlayable') and s.get('laneStatus') == 'installed' and not merged:
            errs.append('quest %d lane says installed but it is not in playable.json' % s['questId'])
        if s.get('laneStatus') == 'open' and not s.get('laneDetail'):
            errs.append('quest %d OPEN without an exact blocker' % s['questId'])
        if s['questId'] in CODEX_DECISIONS and s.get('decisionVsCodex') != CODEX_DECISIONS[s['questId']][1]:
            errs.append('quest %d decisionVsCodex differs from the recorded decision' % s['questId'])
    # one version: every non-installed quest has exactly one owner status, and a superseded lane never registers
    for r in rows:
        other = r.get('otherLanes') or {}
        if r.get('laneStatus') is None and lanes and not r.get('inPlayable'):
            errs.append('quest %d has no status in its owner lane %s' % (r['questId'], r['owner']))
        for lane, st in other.items():
            if st == 'registered':
                errs.append('quest %d registered by %s, which is not its owner %s (two versions)' % (r['questId'], lane, r['owner']))
    # codex cross-check: the codex "missing from default" set must equal the non-installed set at HEAD
    scope = jload(repo / 'work/codex/arr-post/scope.json')
    missing = set(scope['summary']['missingFromDefault'])
    if not merged:
        mine = {r['questId'] for r in rows if not r['inPlayable']}
        if mine != missing:
            errs.append('non-installed set differs from Codex missingFromDefault: only here %s, only Codex %s'
                        % (sorted(mine - missing), sorted(missing - mine)))
    if [r['questId'] for r in sorted(rows, key=lambda r: r['scenarioTree']['order'])] != [r['questId'] for r in sorted(rows, key=lambda r: r['station'])]:
        errs.append('ScenarioTree order and station order disagree')
    # register
    if reg.get('quests'):
        errs.append('register.json quests[] must stay empty (no definition authored by this lane)')
    if reg.get('switches'):
        errs.append('register.json switches must be empty')
    if reg.get('counts') != stored.get('counts'):
        errs.append('register counts %r != stations counts %r' % (reg.get('counts'), stored.get('counts')))
    if lanes and not merged and stored.get('counts') != summarize(fresh):
        errs.append('counts %r != recomputed %r' % (stored.get('counts'), summarize(fresh)))
    # inert: nothing reads the folder
    # src/**/*.cs and the top level of work/original-client-run only (never walk its game/ junction)
    for p in list((repo / 'src').rglob('*.cs')) + list((repo / 'work/original-client-run').glob('*.py')):
            if p.is_file():
                try:
                    if 'e27-arr-post' in p.read_text(encoding='utf-8', errors='ignore'):
                        errs.append('%s names e27-arr-post (folder must stay inert)' % p)
                except OSError:
                    pass
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['build', 'check'])
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--out')
    ap.add_argument('--defs')
    ap.add_argument('--lanes')
    ap.add_argument('--merged', action='store_true')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--exd', default=os.environ.get('E27AP_EXD') or str(INSTALL_EXD),
                    help='TC named_tables/exd folder (read-only); default env E27AP_EXD or the install path (REVIEW nit 2)')
    a = ap.parse_args(argv)
    if a.cmd == 'build':
        if not a.out or not a.lanes:
            ap.error('build needs --out and --lanes')
        rows = build(a.repo_root, a.lanes, exd=a.exd)
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        doc = {'schema': 'e27-arr-post-stations/1', 'counts': summarize(rows), 'stations': rows}
        (out / 'stations.json').write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
        (out / 'register.json').write_text(json.dumps(register_doc(rows), ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
        print(json.dumps(doc['counts'], ensure_ascii=False))
        return 0
    errs = check(a.repo_root, a.defs, a.lanes, a.merged, exd=a.exd)
    if a.json:
        print(json.dumps({'errors': errs}, ensure_ascii=False, indent=1))
    else:
        for e in errs:
            print('ERROR', e)
        print('%d error(s)' % len(errs))
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
