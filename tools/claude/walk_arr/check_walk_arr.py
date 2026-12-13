"""E27 lane tool-walker: checks of the walker without dotnet (a scripted fake host), plus an optional live smoke.

    python -I -B -X utf8 tools/claude/walk_arr/check_walk_arr.py            # fake-host checks only (no process, no socket)
    WALK_ARR_DLL=<built Reimagined.OriginalFront.dll> WALK_ARR_DOTNET=<dotnet> python ... check_walk_arr.py --live
                                                                           # + one class, 3 quests, against the real host (ephemeral port)
Named check_*.py (not test_*.py) and kept out of work/original-client-run, so no suite globs it.
"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arrdata  # noqa: E402
import hostlink  # noqa: E402
import report  # noqa: E402
import walker  # noqa: E402

RESULTS = []


def check(ok, what):
    RESULTS.append((bool(ok), what))
    print(('PASS ' if ok else 'FAIL ') + what)


# --------------------------------------------------------------------------- fake world
CAT = {
    1: dict(questId=1, name='q1', issuer=dict(enpcBaseId=10, territoryId=100), level=1,
            steps=[dict(seq=0, type='accept', targetEnpc=[]), dict(seq=1, type='talk', targetEnpc=[dict(enpcBaseId=11, territoryId=101)]),
                   dict(seq=255, type='report', targetEnpc=[dict(enpcBaseId=12, territoryId=100)])]),
    2: dict(questId=2, name='q2', issuer=dict(enpcBaseId=12, territoryId=100), level=1,
            steps=[dict(seq=0, type='accept', targetEnpc=[]),
                   dict(seq=1, type='kill', targetEnpc=[], kills=[dict(bnpcNameId=77, name='m', qty=2, counter='UI8AL', spawnTerritories=[101])]),
                   dict(seq=255, type='report', targetEnpc=[dict(enpcBaseId=12, territoryId=100)])]),
    4: dict(questId=4, name='q4', issuer=dict(enpcBaseId=12, territoryId=100), level=5,
            steps=[dict(seq=0, type='accept', targetEnpc=[]), dict(seq=255, type='report', targetEnpc=[dict(enpcBaseId=12, territoryId=100)])]),
}
PREV = {1: [], 2: [1], 3: [2], 4: [3]}


class FakeData:
    intro, front_served, coverage_status = {}, {1: True, 2: True}, {}

    def __init__(self, kill_works=True):
        self.kill_works = kill_works

    def start_point(self, abbr):
        return dict(classJob=7, city='c', startTerritory=100, startPos=[0, 0, 0], weaponItem=1, openingTerritory=0, cityTerritory=100)

    def targets(self, abbr):
        return [dict(questId=q, name='q%d' % q, level=(5 if q == 4 else 1), kind='msq', abbr=None, role='route', index=i, source='fake[%d]' % i)
                for i, q in enumerate((1, 2, 3, 4))]

    def requirement_previous(self, qid, abbr):
        return PREV.get(qid, []), 'all'

    def catalogue(self, root, state):
        return 'fake', CAT, {}

    def aetherytes_in(self, t):
        return []

    def path(self, a, b):
        if a == b:
            return []
        return [(a, b, 9000 + b)] if {a, b} <= {100, 101} else None

    def spawns(self, t):
        return [dict(bnpcName=77, name='m', levels=[1, 9], points=[[1.0, 2.0, 3.0]], group='g')] if t == 101 else []

    def spawn_territories(self):
        return [101]

    def soul_crystals(self):
        return {}


class FakeHost(hostlink.Transport):
    """Minimal rules model: accept/talk/complete with npc checks, prerequisites, levels, kills on 'engage', grant, setlevel, zonejump."""

    def __init__(self, link, kill_works=True):
        self.link, self.kill_works = link, kill_works
        self.terr, self.level, self.exp = 100, 1, 0
        self.active, self.done = {}, set()
        self.sent = []

    def out(self, m):
        self.link.on_message(m)

    def entry(self, q):
        p = self.active[q]
        return dict(slot=0, quest=q, seq=p['seq'], flags=0, acceptJob=7, vars=[0] * 6, counters=dict(p['c']))

    def state(self):
        return dict(type='quest-state', active=[self.entry(q) for q in self.active], completed=sorted(self.done), attuned=[], level=self.level, job='THM', jobId=7)

    def step(self, q):
        return next(s for s in CAT[q]['steps'] if s['seq'] == self.active[q]['seq'])

    def send(self, m):
        self.sent.append(m)
        t = m.get('type')
        if t == 'hello':
            self.out(dict(type='entered', territory=self.terr, level=1, jobId='THM'))
        elif t == 'select':
            self.out(dict(type='entered', territory=self.terr, level=1, jobId=m['job'], characterId=m['careerId']))
        elif t == 'quest-sync':
            self.out(self.state())
        elif t == 'quest-grant':
            for q in m['quests']:
                self.done.add(q)
                self.active.pop(q, None)
            self.out(self.state())
        elif t == 'zonejump':
            self.terr = m['exitId'] - 9000
            self.out(dict(type='zone', territory=self.terr, level=self.level))
        elif t == 'command':
            n = m['name']
            if n == 'engage':
                self.out(dict(type='intent', source='walk-thm', actionId=119, target='m1', instance='walk-thm:intent:%d' % len(self.sent), gcd=True))
            if n == 'engage' and self.kill_works and self.terr == 101:
                for q in list(self.active):
                    st = self.step(q)
                    if st['type'] == 'kill':
                        k = st['kills'][0]
                        self.active[q]['c'][k['counter']] = self.active[q]['c'].get(k['counter'], 0) + 1
                        if self.active[q]['c'][k['counter']] >= k['qty']:
                            self.active[q] = dict(seq=255, c={})
                        self.out(dict(type='quest-update', entry=self.entry(q)))
            elif n.startswith('test questkill'):
                for q in list(self.active):
                    if self.step(q)['type'] == 'kill':
                        self.active[q] = dict(seq=255, c={})
            elif n.startswith('setlevel'):
                old = self.level
                self.level = int(n.split()[1])
                self.out(dict(type='level', level=self.level, oldLevel=old, exp=0, expToNext=100 * self.level, gained=0))
        elif t == 'quest-op':
            q, op, ctx = m['questId'], m['op'], m['ctx']

            def res(ok, reason=None):
                self.out(dict(type='quest-result', ctx=ctx, op=op, questId=q, accepted=ok, reason=reason))
            if q not in CAT:
                return res(False, 'unknown-quest')
            if op == 'accept':
                if q in self.done:
                    return res(False, 'already-completed')
                if m['npc'] != CAT[q]['issuer']['enpcBaseId']:
                    return res(False, 'wrong-npc')
                if self.level < CAT[q]['level']:
                    return res(False, 'level')
                if not all(p in self.done for p in PREV[q]):
                    return res(False, 'prerequisite')
                self.active[q] = dict(seq=CAT[q]['steps'][1]['seq'], c={})
                return res(True)
            if q not in self.active:
                return res(False, 'not-active')
            st = self.step(q)
            if op == 'talk' and st['type'] == 'talk' and m['npc'] in [n['enpcBaseId'] for n in st['targetEnpc']]:
                self.active[q] = dict(seq=255, c={})
                return res(True)
            if op == 'complete' and st['type'] == 'report' and m['npc'] in [n['enpcBaseId'] for n in st['targetEnpc']]:
                del self.active[q]
                self.done.add(q)
                self.level += 1
                self.out(dict(type='level', level=self.level, oldLevel=self.level - 1, exp=10, expToNext=100 * self.level, gained=0))
                return res(True)
            return res(False, 'not-ready')
        elif t in ('ready', 'pos', 'bye', 'inv-sync', 'emote'):
            pass


def fake_walk(kill_works=True, aids=True, kill_seconds=12):
    link = hostlink.Link()
    host = FakeHost(link, kill_works)
    link.attach(host)
    w = walker.ClassWalk(link, FakeData(kill_works), 'THM', '/nonexistent', '/nonexistent', walker.Budget(kill=kill_seconds, grind=1, battle=1, duty=1, travel=1, op=1),
                         aids=aids, log=lambda *a: None)
    w.walk()
    return w, host, {r['questId']: r for r in w.results}


def main():
    live = '--live' in sys.argv
    # K1-K4 safety helpers
    from unittest.mock import patch
    with patch.object(hostlink.socket, 'socket') as factory:
        sock = factory.return_value
        sock.getsockname.side_effect = [('127.0.0.1', 54992), ('127.0.0.1', 40001)]
        check(hostlink.free_port() == 40001 and sock.close.call_count == 2 and
              all(args.args == (('127.0.0.1', 0),) for args in sock.bind.call_args_list) and
              sock.bind.call_count == 2, 'K1 release reserved port and retry on loopback')
    root = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
    check(not hostlink.state_dir_ok(root, root) and
          not hostlink.state_dir_ok(os.path.join(root, 'state', 'original-client'), root) and
          hostlink.state_dir_ok(root + '-outside', root),
          'K2 refuse root and children, accept a distinct sibling even if TEMP is under root')
    env = hostlink.child_env({'OF_DUTY': '1', 'of_x': '1', 'PATH': 'p'}, {'OF_QUEST_INTRO': '1'})
    check(env.get('OF_QUEST_INTRO') == '1' and 'OF_DUTY' not in env and 'of_x' not in env and env.get('PATH') == 'p',
          'K3 child_env drops inherited OF_* and sets only the profile switches')
    check(arrdata.shortfall(3, 50, 5) == 300 - 50 + 400 and arrdata.shortfall(5, 0, 5) == 0, 'K4 shortfall sums 100xLv from the current level to the gate')
    # W1: a normal chain with travel and a kill step completes without aids
    w, host, r = fake_walk(kill_works=True)
    check(r[1]['completedNormal'] and r[1]['reachableNormal'], 'W1 quest 1 (talk in another territory via zone line) is normal-flow complete')
    check(r[2]['completedNormal'] and any(s['op'] == 'fight' and s['accepted'] for s in r[2]['steps']), 'W2 quest 2 kill step completes by fighting (engage)')
    check(not r[3]['registered'] and r[3]['firstBreak']['reason'].startswith('not-registered') and r[3]['completedAided'],
          'W3 an unregistered quest is "not-registered (host: unknown-quest)" and continued by a labelled quest-grant')
    check(r[4]['completedNormal'] is False and r[4]['reachableNormal'] is False, 'W4 a quest after an aid is never counted as normal-flow reachable')
    g = w.gates[0] if w.gates else {}
    check(g.get('gate') == 5 and g.get('shortfall', 0) > 0 and 'setlevel' in (g.get('aid') or ''), 'W5 the Lv5 gate records a shortfall and the setlevel aid')
    check(any(m.get('type') == 'zonejump' for m in host.sent) and not any(m.get('type') == 'quest-op' and m.get('op') == 'battle-result' for m in host.sent),
          'W6 travel uses the client 527 zonejump; the walker never sends a host-only battle-result')
    check(any(m.get('type') == 'confirm' and m.get('actionId') == 119 and str(m.get('intent', '')).startswith('walk-thm:intent:') for m in host.sent),
          'W9 the walker answers its own character\'s intent with a confirm (client-timed casts)')
    # W7: a kill that never credits breaks with the budget reason, then the aid passes it and the row says aided, not normal
    w2, host2, r2 = fake_walk(kill_works=False, kill_seconds=2)
    check(r2[2]['firstBreak'] and r2[2]['firstBreak']['reason'] == 'not-full-in-budget' and not r2[2]['completedNormal'] and r2[2]['completedAided'],
          'W7 a kill step that never credits = first break not-full-in-budget; completed only aided (test questkill)')
    # W8: without aids the walk stops at the first break and records the host refusal of what is left
    w3, host3, r3 = fake_walk(kill_works=False, aids=False, kill_seconds=1)
    check(not any(m.get('type') == 'quest-grant' for m in host3.sent) and not any(m.get('type') == 'command' and m['name'].startswith(('setlevel', 'test ', 'travel ')) for m in host3.sent),
          'W8 --no-aids sends no TEST AID at all')
    # R1 report
    tmp = tempfile.mkdtemp(prefix='walkarr-check-')
    try:
        rep = dict(abbr='THM', profile='fake', results=w2.results, gates=w2.gates, aids=w2.aid_count, finalLevel=w2.level, finalJob=w2.job, seconds=0)
        path = report.write(tmp, [rep], None)
        txt = open(path, encoding='utf-8').read()
        check('| THM |' in txt and 'not-full-in-budget' in txt and 'EXP shortfalls' in txt, 'R1 the report lists the class, the break reason and the gate table')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if live:
        dll = os.environ.get('WALK_ARR_DLL')
        if not dll or not os.path.isfile(dll):
            print('SKIP live: WALK_ARR_DLL not set')
        else:
            out = tempfile.mkdtemp(prefix='walkarr-live-')
            try:
                rc = walker.main(['--dll', dll, '--dotnet', os.environ.get('WALK_ARR_DOTNET', 'dotnet'), '--root', root, '--out', out, '--classes', 'THM',
                                  '--max-quests', '3', '--kill-seconds', '15', '--grind-seconds', '5', '--class-seconds', '240'])
                import json
                rep = json.load(open(os.path.join(out, 'walk-THM.json'), encoding='utf-8'))
                first = (rep.get('results') or [{}])[0]
                check(rc == 0 and not rep.get('abort') and first.get('reachableNormal') is not None, 'L1 live: the real host started on an ephemeral port and answered the walk')
            finally:
                shutil.rmtree(out, ignore_errors=True)
    bad = [w for ok, w in RESULTS if not ok]
    print('WALK_ARR CHECKS %d/%d' % (len(RESULTS) - len(bad), len(RESULTS)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
