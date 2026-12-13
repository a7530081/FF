"""E27 replay-real-host lane: unit checks of real_host_kit.py and live_replay_data.py. No host, no socket, no listener, no game (pure Python;
RealWorld is driven by a scripted fake host). Run: python -B test_real_host_kit.py (exit 0 when every check passes)."""
import os
import re
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get('REPLAY_FRONT_DIR') or HERE)
sys.path.insert(0, HERE)
for _k in [k for k in os.environ if k.startswith('OF_')]:
    os.environ.pop(_k)
os.environ.update(OF_QUEST_INTRO='1', OF_OPENING='1', OF_SCENES_NEW='1', OF_QUEST_CUTSCENE_FLAGS='0', OF_QUEST_SCENE_FLAGS='1', OF_OPENING_ENTER='arg')

import real_host_kit as K          # noqa: E402
import live_replay_data as P       # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


LIVE = ('QUEST switches: OF_QUEST_INTRO=1 OF_OPENING=1 OF_SCENES_NEW=1 OF_QUEST_ALLOW_HANDOVER=- OF_QUEST_CUTSCENE_FLAGS=0 '
        'OF_QUEST_TEST_AID=- OF_QUEST_LOCK_INTERIM=- OF_QUEST_EXP_V0=- OF_NO_QUESTS=- OF_EVENTS=-')        # plan s7 = rules.log:1
ok, why = K.switch_tokens_ok(['noise', LIVE], P.LIVE_SWITCHES)
check('K1 the live rules.log:1 switch line passes the switch check', ok, why)
ok2, _ = K.switch_tokens_ok([LIVE + ' OF_NEW_NAME=-'], P.LIVE_SWITCHES)
ok3, why3 = K.switch_tokens_ok([LIVE.replace('OF_QUEST_TEST_AID=-', 'OF_QUEST_TEST_AID=1')], P.LIVE_SWITCHES)
ok4, _ = K.switch_tokens_ok([LIVE.replace('OF_OPENING=1', 'OF_OPENING=-')], P.LIVE_SWITCHES)
check('K2 a later new switch name set to "-" passes; a leaked shell switch (TEST_AID=1) and a missing live value fail',
      ok2 and not ok3 and why3['bad'] == {'OF_QUEST_TEST_AID': '1'} and not ok4 and not K.switch_tokens_ok(['x'], P.LIVE_SWITCHES)[0])

root = tempfile.mkdtemp(prefix='kit-root-')
check('K3 a save inside <root>/state is refused; the system temp dir and a sibling named state2 are allowed',
      not K.state_dir_ok(os.path.join(root, 'state', 'x'), root) and not K.state_dir_ok(os.path.join(root, 'state'), root)
      and K.state_dir_ok(tempfile.gettempdir(), root) and K.state_dir_ok(os.path.join(root, 'state2'), root))
seq = iter([54996, 17480, 17431, 54992, 40001])
check('K4 the port picker skips every reserved port (54992-54996, 17431, 17480) and returns the first free one',
      K.pick_port(bind=lambda: next(seq)) == 40001 and {54992, 54993, 54994, 54995, 54996, 17431, 17480} <= K.RESERVED)
try:
    K.pick_port(bind=lambda: 54996, tries=3); raised = False
except K.HarnessError:
    raised = True
check('K5 only reserved ports -> HarnessError (never the default 54996)', raised)
env = K.child_env(dict(OF_OPENING='1'), base=dict(PATH='p', OF_QUEST_TEST_AID='1', OF_EVENTS='0', KEEP='k'), root=root)
check('K6 the child environment drops every inherited OF_* key and adds only the host switches + DOTNET_CLI_HOME',
      sorted(k for k in env if k.startswith('OF_')) == ['OF_OPENING'] and env['KEEP'] == 'k'
      and env['DOTNET_CLI_HOME'] == os.path.join(root, 'work', 'engine_route', 'dotnet-home'))

os.makedirs(os.path.join(root, 'src', 'Reimagined.Runs'))
src = os.path.join(root, 'src', 'Reimagined.Runs', 'A.cs')
dll = os.path.join(root, 'x.dll')
open(dll, 'w').close(); time.sleep(0.05); open(src, 'w').close()
os.utime(dll, (time.time() - 100, time.time() - 100))
t0 = K.find_host(env={}, root=root)
t1 = K.find_host(env=dict(FFXIV_REPLAYHOST_DLL=os.path.join(root, 'none.dll')), root=root)
t2 = K.find_host(env=dict(FFXIV_REPLAYHOST_DLL=dll), root=root)
t3 = K.find_host(env=dict(FFXIV_REPLAYHOST_DLL=dll, REPLAY_ALLOW_STALE='1'), root=root)
t4 = K.find_host(env=dict(FFXIV_ORIGINALFRONT_DLL=dll, REPLAY_ALLOW_STALE='1'), root=root)
t5 = K.find_host(env=dict(REPLAY_TRANSPORT='socket', FFXIV_ORIGINALFRONT_DLL=dll, REPLAY_ALLOW_STALE='1', REPLAY_SOCKET_UNTESTED='1'), root=root)
t6 = K.find_host(env=dict(REPLAY_TRANSPORT='socket', FFXIV_ORIGINALFRONT_DLL=dll, REPLAY_ALLOW_STALE='1'), root=root)
check('K7 inert by default: no variable -> no host; a missing DLL, a stale DLL -> no host; ALLOW_STALE -> stdio; the host process DLL alone '
      'does NOT start the socket transport (REPLAY_TRANSPORT=socket needed); socket without REPLAY_SOCKET_UNTESTED=1 is fenced',
      t0[0] is None and t1[0] is None and t2[0] is None and 'older' in t2[2] and t3[:2] == ('stdio', dll) and t4[0] is None and t5[:2] == ('socket', dll)
      and t6[0] is None and 'fenced' in t6[2],
      (t0, t1, t2, t3, t4, t5, t6))

# live_replay_data.py == the constants of test_live_replay.py (read as text: that file runs and exits at import)
with open(os.path.join(HERE if os.path.isfile(os.path.join(HERE, 'test_live_replay.py')) else (os.environ.get('REPLAY_FRONT_DIR') or HERE),
                       'test_live_replay.py'), encoding='utf-8') as f:
    text = f.read()
theirs = dict(re.findall(r"^([A-Z0-9_]+) = '([0-9a-f]+)'", text, re.M))
diff = {n: (getattr(P, n), theirs.get(n)) for n in P.NAMES if theirs.get(n) != getattr(P, n)}
check('K8 every payload copied into live_replay_data.py equals the one in test_live_replay.py (%d names)' % len(P.NAMES), not diff, diff)


# ---- RealWorld over a scripted fake host (real event_flow, no rules host)
import event_flow as F             # noqa: E402
import event_packets as ep         # noqa: E402


class Fake:
    def __init__(self, script):
        self.script, self.sent = script, []

    def request(self, m, expect=None, timeout=0):
        self.sent.append(m)
        return [dict(x, ctx=m.get('ctx')) if x.get('ctx') == '$' else x for x in self.script(m)]

    def tick(self, n):
        self.sent.append(dict(type='replay-tick', n=n)); return []


QS = dict(type='quest-state', active=[], completed=[], attuned=[], level=1, job='PGL', jobId=2)


def script(m):
    t = m['type']
    if t == 'quest-sync':
        return [QS]
    if t == 'select':
        return [dict(type='entered', territory=182, x=40.211, y=4.0, z=-151.389, rot=-1.6591)]
    if t == 'quest-op' and m['op'] == 'accept':
        e = dict(slot=0, quest=66130, seq=255, flags=0, acceptJob=2, vars=[0] * 6)
        return [dict(type='quest-update', entry=e), dict(type='quest-result', ctx=-1, op='accept', questId=66130, accepted=False, reason='decoy'),
                dict(type='quest-result', ctx='$', op='accept', questId=66130, accepted=True, slot=0, entry=e),
                dict(type='zone', territory=130, x=1.0, y=2.0, z=3.0, rot=0.0)]
    return []


DATA = os.path.join(K.project_root(), 'data', 'original-client')
host = Fake(script)
w = K.RealWorld(host, F, ep, DATA, P.LIVE_PLAYER)
w.select('kit')
check('K9 select: the mirror is fed by quest-state only (apply_sync), current territory from entered',
      w.cur == 182 and w.mirror.job_id == 2 and [m['type'] for m in host.sent] == ['select', 'quest-sync'])
w.send(182, 766, P.TALK_66130_ISSUER)
w.flow(130)
o = w.send(182, 486, P.RET_66130_S0_ACCEPT)
qr = [m for m in o['answers'] if m.get('type') == 'quest-result']
check('K10 the answer is the result with the SAME ctx (a decoy with another ctx is skipped); the zone in the batch moves to 130, drops the old 130 flow '
      'and is followed by a quest-sync; UpdateQuest comes from the answer',
      len(qr) == 1 and qr[0]['accepted'] is True and w.cur == 130 and 130 not in w.flows and [z['territory'] for z in o['zones']] == [130]
      and host.sent[-2]['type'] == 'quest-sync' and host.sent[-1]['type'] == 'replay-tick' and K.pre(o, 'UpdateQuest') == '000000005202ff000200000000000000',
      (o['answers'], w.cur, [m['type'] for m in host.sent]))
w2 = K.RealWorld(Fake(lambda m: [QS] if m['type'] == 'quest-sync' else ([dict(type='entered', territory=182, x=0, y=0, z=0, rot=0)] if m['type'] == 'select' else [])),
                 F, ep, DATA, P.LIVE_PLAYER)
w2.select('kit2')
w2.send(182, 766, P.TALK_66130_ISSUER)
try:
    w2.send(182, 486, P.RET_66130_S0_ACCEPT); raised = False
except K.HarnessError:
    raised = True
check('K11 no answer with the request ctx -> HarnessError (a harness failure, never a silent pass)', raised)
w3 = K.RealWorld(Fake(lambda m: [dict(type='replay-error', error='X: y')] if m['type'] == 'select' else []), F, ep, DATA, P.LIVE_PLAYER)
try:
    w3.select('kit3'); raised = False
except K.HarnessError:
    raised = True
check('K12 a host Handle exception (replay-error) or a missing entered is a HarnessError', raised)
check('K13 describe() names the path of a zone-line leg', K.describe(dict(zones=[dict(territory=131)], travel=[dict(accepted=True, reason=None, code=1)], logs=[]))
      .startswith('zone->[131] via travel-result') and 'refused' in K.describe(dict(zones=[], travel=[dict(accepted=False, reason='opening-territory', code=4)])))

import shutil  # noqa: E402
shutil.rmtree(root, ignore_errors=True)
print('REAL HOST KIT CHECKS %d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
