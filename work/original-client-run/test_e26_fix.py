"""E26-fix checks (engineering checks only; nothing here was seen in the client).

1. intro merchant trade answered by an EventYield (M2 carrier, unmeasured): with OF_QUEST_INTRO_TRADE_AID=1 the yield is counted as the
   hand-over; without it the session is released by a timer (EventFlow.expire -> intro_tour.expire). OF_QUEST_INTRO unset: nothing changes.
2. the trial after-step move (65643 lift) is requested from the rules host (command "trial move <id>"); the front sends no ActorSetPos itself.
3. bridge_front.r_despawn: the E24 line that Codex's pending fifo-gauge patch uses as context is unchanged byte for byte; the E26-hittiming
   cleanup has its own line; the pending patch (when present in this checkout) applies to the working tree.
4. live step files (work/e26/live/*.md, work/e26/opening-live-steps.md): quest names and territory names next to their ids are the strings of
   the project's TC data; `travel to` is never given as a /say chat command (the front does not forward it).
The harness (Rules model, World, drive) is the one of test_intro_tour.py: its definitions are executed from that file, not copied.
"""
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
SWITCHES = ('OF_QUEST_INTRO', 'OF_QUEST_INTRO_FADE_FLAGS', 'OF_QUEST_INTRO_TRADE_AID', 'OF_QUEST_INTRO_YIELD_RELEASE_S', 'OF_QUEST_ALLOW_HANDOVER', 'OF_SCENES_NEW',
            'OF_OPENING', 'OF_QUEST_CUTSCENE_FLAGS', 'OF_QUEST_TRIAL')
for k in SWITCHES:
    os.environ.pop(k, None)

# ---- the harness of test_intro_tour.py (everything above its section 3), executed quietly
src = open(os.path.join(HERE, 'test_intro_tour.py'), encoding='utf-8').read()
cut = src.index('# ============================================================================================== 3. switch off')
H = {'__file__': os.path.join(HERE, 'test_intro_tour.py'), '__name__': 'intro_harness'}
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(src[:cut], 'test_intro_tour.py (harness)', 'exec'), H)
F, IT, World, Rules, trace, drive, names, notes, npc_target, TABLE = (H[k] for k in ('F', 'IT', 'World', 'Rules', 'trace', 'drive', 'names', 'notes', 'npc_target', 'TABLE'))

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def at_merchant(qid, prev):
    """A world with the quest accepted and the merchant's trade scene open (waiting for its return)."""
    w = World(completed=(prev,))
    w.npc(qid, 'issuer')
    row = TABLE[qid]
    fl = w.flow(row['merchant']['territoryId'])
    log = []
    trace(fl.on_talk(npc_target(row['merchant']['territoryId'], row['merchant']['enpcBaseId']), qid), log)
    return w, fl, row, log


# ============================================================================================== 1. intro: trade answered by a yield
PREV = {66104: 66130, 65621: 65575, 65644: 65643}
os.environ['OF_QUEST_INTRO'] = '1'
for qid in (66104, 65621, 65644):
    sc = TABLE[qid]['scenes']
    # ---- aid off: timer release
    w, fl, row, log = at_merchant(qid, PREV[qid])
    s1 = fl.on_yield(qid, sc['trade'], 2, [1, 0, 0])
    y1 = []; trace(s1, y1)
    armed = fl.open[qid].ctx['intro'].get('yield_at')
    s2 = fl.on_yield(qid, sc['trade'], 3, [])
    y2 = []; trace(s2, y2)
    check('%d aid off: the first yield step asks the front for a 30 s timer (step.intro_release_s), the second does not' % qid,
          getattr(s1, 'intro_release_s', None) == 30.0 and getattr(s2, 'intro_release_s', None) is None)
    check('%d aid off: a yield during the NpcTrade scene sends nothing and arms the release timer once (a second yield does not restart it)' % qid,
          names(y1) == [] and names(y2) == [] and armed is not None and fl.open[qid].ctx['intro'].get('yield_at') == armed
          and sum('released (result 0) after 30 s' in n for n in notes(y1)) == 1 and not any('released (result 0) after' in n for n in notes(y2)), (y1, y2))
    e1 = []; trace(fl.expire(now=armed + 29.0), e1)
    still = qid in fl.open
    e2 = []; trace(fl.expire(now=armed + 30.5), e2)
    fin = [F.ep.decode_event_finish(bytes.fromhex(x[3])) for x in e2 if x[0] == 'pk' and x[1] == 'EventFinish'] if hasattr(F.ep, 'decode_event_finish') else None
    check('%d aid off: nothing before 30 s; after it exactly one EventFinish closes the session, no rules op, the merchant ToDo is NOT credited' % qid,
          e1 == [] and still and names(e2) == ['EventFinish'] and qid not in fl.open and ('quest-op', 'intro-todo', 'merchant') not in w.rules.ops
          and w.nib(qid, 'merchant') == 0 and w.nib(qid, 'item') == 1 and any('released 30.0 s after its YIELD' in n for n in notes(e2)), (e1, e2))
    e3 = []; trace(fl.expire(now=armed + 99.0), e3)
    played, log2 = w.npc(qid, 'merchant')
    check('%d aid off: a later expire does nothing more, and the merchant can be talked to again (normal hand-over: scenes %s)' % (qid, played),
          e3 == [] and played == [sc['trade']] + sc['tradeOk'] and w.nib(qid, 'merchant') == 1)
    # ---- aid off: a return that arrives after the yield cancels the timer
    w, fl, row, log = at_merchant(qid, PREV[qid])
    trace(fl.on_yield(qid, sc['trade'], 2, [1, 0, 0]), log)
    t0 = fl.open[qid].ctx['intro']['yield_at']
    step = fl.on_scene_return(qid, sc['trade'], 0, [0, 0])           # cancelled trade: the cancel scenes play
    cleared = qid not in fl.open or fl.open[qid].ctx['intro'].get('yield_at') is None
    e = []; trace(fl.expire(now=t0 + 500.0), e)
    check('%d aid off: a scene return after the yield clears the timer; expire then leaves the running session alone' % qid,
          cleared and not any('released' in n for n in notes(e)) and 'EventFinish' not in names(e), e)
    drive(fl, w.rules, step, log)
    # ---- aid on: the yield is the hand-over
    os.environ['OF_QUEST_INTRO_TRADE_AID'] = '1'
    w, fl, row, log = at_merchant(qid, PREV[qid])
    ylog = []
    sy = fl.on_yield(qid, sc['trade'], 2, [1, 0, 0])
    no_timer = getattr(sy, 'intro_release_s', None) is None
    played = drive(fl, w.rules, sy, ylog)
    os.environ.pop('OF_QUEST_INTRO_TRADE_AID')
    check('%d aid on: the yield is counted as the hand-over (TEST AID note): one intro-todo merchant, no follow-up scene, one EventFinish, merchant credited, item counter 0' % qid,
          played == [] and w.rules.ops.count(('quest-op', 'intro-todo', 'merchant')) == 1 and names(ylog).count('EventFinish') == 1 and 'EventPlay' not in names(ylog)
          and qid not in fl.open and w.nib(qid, 'merchant') == 1 and w.nib(qid, 'item') == 0 and any('TEST AID' in n and 'YIELD' in n for n in notes(ylog)) and no_timer, ylog)
    e = []; trace(fl.expire(now=time.monotonic() + 500.0), e)
    check('%d aid on: no timer was armed, expire has nothing to do' % qid, e == [], e)

# a yield in another intro scene (guild talk) arms nothing and, with the aid, credits nothing
for aid in (False, True):
    if aid:
        os.environ['OF_QUEST_INTRO_TRADE_AID'] = '1'
    w = World(completed=(66130,)); w.npc(66104, 'issuer')
    row = TABLE[66104]
    fl = w.flow(row['guild']['territoryId'])
    log = []
    trace(fl.on_talk(npc_target(row['guild']['territoryId'], row['guild']['enpcBaseId']), 66104), log)
    y = []; trace(fl.on_yield(66104, row['scenes']['guild'][0] if isinstance(row['scenes']['guild'], list) else row['scenes']['guild'], 2, [1]), y)
    e = []; trace(fl.expire(now=time.monotonic() + 500.0), e)
    os.environ.pop('OF_QUEST_INTRO_TRADE_AID', None)
    check('a yield during the guild scene (aid %s) is only logged: one note, no timer, no rules op, expire does nothing' % ('on' if aid else 'off'),
          [x[0] for x in y] == ['note'] and e == [] and 66104 in fl.open and fl.open[66104].ctx['intro'].get('yield_at') is None
          and ('quest-op', 'intro-todo', 'guild') not in w.rules.ops, (y, e))

# the release time is read per call
os.environ['OF_QUEST_INTRO_YIELD_RELEASE_S'] = '5'
w, fl, row, log = at_merchant(66104, 66130)
trace(fl.on_yield(66104, TABLE[66104]['scenes']['trade'], 2, []), log)
t0 = fl.open[66104].ctx['intro']['yield_at']
a = []; trace(fl.expire(now=t0 + 4.0), a)
b = []; trace(fl.expire(now=t0 + 5.5), b)
os.environ['OF_QUEST_INTRO_YIELD_RELEASE_S'] = 'abc'
bad = IT.yield_release_s()
os.environ['OF_QUEST_INTRO_YIELD_RELEASE_S'] = '-3'
neg = IT.yield_release_s()
os.environ.pop('OF_QUEST_INTRO_YIELD_RELEASE_S')
check('OF_QUEST_INTRO_YIELD_RELEASE_S=5 releases after 5 s (read per call); unreadable or negative values fall back to 30',
      a == [] and names(b) == ['EventFinish'] and bad == 30.0 and neg == 30.0 and IT.yield_release_s() == 30.0, (a, b, bad, neg))

# ---- off identity: with OF_QUEST_INTRO unset the expire hook never runs
os.environ.pop('OF_QUEST_INTRO')
calls = []
orig_expire = IT.expire
IT.expire = lambda *a, **k: calls.append(a)
try:
    w = World(completed=(66130,))
    fl = w.flow(TABLE[66104]['merchant']['territoryId'])
    off = []; trace(fl.expire(now=time.monotonic() + 500.0), off)
    os.environ['OF_QUEST_INTRO'] = '1'
    on = []; trace(fl.expire(now=time.monotonic() + 500.0), on)
    os.environ.pop('OF_QUEST_INTRO')
finally:
    IT.expire = orig_expire
check('off: EventFlow.expire does not call intro_tour.expire while OF_QUEST_INTRO is unset (and calls it once when set); both return an empty step here',
      len(calls) == 1 and off == [] and on == [], (calls, off, on))
ef = open(os.path.join(HERE, 'event_flow.py'), encoding='utf-8').read().splitlines()
hook = [i for i, ln in enumerate(ef) if 'intro.expire(' in ln]
lit = [i for i, ln in enumerate(ef) if ln.startswith('SUPPORTED_CAPABILITIES')]
check('event_flow.py: one intro.expire hook, directly under `if intro is not None and intro.enabled():`, far from the SUPPORTED_CAPABILITIES literal',
      len(hook) == 1 and 'if intro is not None and intro.enabled():' in ef[hook[0] - 1] and lit and all(abs(hook[0] - i) > 100 for i in lit), (hook, lit))

# ---- the live path: a real BridgeConn (fake socket and rules link) arms a real timer on the yield and the timer closes the event
import argparse      # noqa: E402
import struct        # noqa: E402
import threading     # noqa: E402
import types         # noqa: E402
import bridge_front as BF     # noqa: E402


class _Conn:
    actor = 0x10000005

    def __init__(self):
        self.sent = []
        self.zs = types.SimpleNamespace(chara={})

    def ipc(self, name, payload, opcode=None, src=None):
        self.sent.append(name)


class _RLink:
    def __init__(self):
        self.msgs, self.conn = [], None

    def send(self, **m):
        self.msgs.append(m)


def real_front(territory, state):
    b = object.__new__(BF.BridgeConn)
    b.c = _Conn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = _RLink(); b.a = argparse.Namespace(territory=territory, e3_load=set(), e3_move=False)
    b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (0.0, 0.0, 0.0); b.rot = 0.0
    b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None; b.player = 0x10000005
    b.send = lambda name, payload, src=None: b.c.sent.append(name)
    b.r_quest_state(state)
    b.c.sent.clear(); b.link.msgs.clear(); b.logs.clear()
    return b


YIELD_OP = F.ep.EVENT_YIELD[0][1]
row = TABLE[66104]
vars1 = list(F.quest_vars({row['item']['counter']: 1}))
STATE = dict(type='quest-state', active=[dict(slot=0, quest=66104, seq=1, flags=0, acceptJob=1, vars=vars1)], completed=[66130], attuned=[], level=1, jobId=1)
for arm_env in ('OF_OPENING', 'OF_SCENES_NEW'):
    os.environ.pop(arm_env, None)
os.environ['OF_QUEST_INTRO'] = '1'
os.environ['OF_QUEST_INTRO_YIELD_RELEASE_S'] = '0.2'
b = real_front(row['merchant']['territoryId'], STATE)
b._events_client(766, struct.pack('<QII', npc_target(row['merchant']['territoryId'], row['merchant']['enpcBaseId']), 66104, 0))
opened = b.c.sent.count('EventPlay') == 1 and 66104 in b.evflow.open
b._events_client(YIELD_OP, F.ep.encode_client(YIELD_OP, (66104, row['scenes']['trade'], 2, [1])))
held = 66104 in b.evflow.open and 'EventFinish' not in b.c.sent
deadline = time.monotonic() + 5.0
while 66104 in b.evflow.open and time.monotonic() < deadline:
    time.sleep(0.05)
os.environ.pop('OF_QUEST_INTRO_YIELD_RELEASE_S')
check('live path (real BridgeConn, real timer, 0.2 s): the trade scene opens, the yield keeps the event open, then the timer armed by _events_apply closes it with one EventFinish and no rules op',
      opened and held and 66104 not in b.evflow.open and b.c.sent.count('EventFinish') == 1 and not [m for m in b.link.msgs if m.get('type') == 'quest-op']
      and any('released' in x and 'YIELD' in x for x in b.logs), (opened, held, b.c.sent, b.logs[-4:]))
os.environ.pop('OF_QUEST_INTRO')
bfsrc = open(os.path.join(HERE, 'bridge_front.py'), encoding='utf-8').read()
check('bridge_front.py: exactly one use of intro_release_s pair (test + timer), guarded by the attribute being present',
      bfsrc.count('intro_release_s') == 2 and "if getattr(step, 'intro_release_s', None) is not None:" in bfsrc)

# ============================================================================================== 2. trial move goes through the host
import quest_trial as qtr     # noqa: E402


class _Link:
    def __init__(self):
        self.msgs = []

    def send(self, **kw):
        self.msgs.append(kw)


class _Front:
    def __init__(self, link=True):
        self.logs, self.warps = [], []
        if link:
            self.link = _Link()

    def L(self, s):
        self.logs.append(s)

    def r_warp(self, m):
        self.warps.append(m)


TALK = dict(type='quest-result', accepted=True, op='talk', questId=65643, entry=dict(quest=65643, seq=255))
os.environ['OF_QUEST_TRIAL'] = '65643'
f = _Front()
from types import SimpleNamespace
step = SimpleNamespace(lift_reply=TALK)
r = qtr.after_rules(f, TALK, step)
check('trial 65643: reusing the same completed step cannot request another lift', not qtr.after_rules(f, TALK, step))
check('trial 65643: the accepted talk that reached seq 255 sends exactly the command "trial move 65643" and the front itself does not warp',
      r is True and f.link.msgs == [dict(type='command', name='trial move 65643')] and f.warps == [] and any('asked the rules host' in x and 'INFERRED' in x for x in f.logs), (f.link.msgs, f.logs))
f2 = _Front(link=False)
check('trial 65643: without a rules link nothing is sent and nothing moves (one log line)', qtr.after_rules(f2, TALK, SimpleNamespace(lift_reply=TALK)) is False and f2.warps == [] and len(f2.logs) == 1, f2.logs)
os.environ.pop('OF_QUEST_TRIAL')
f3 = _Front()
check('trial off: after_rules sends nothing', qtr.after_rules(f3, TALK) is False and f3.link.msgs == [] and f3.warps == [] and f3.logs == [])
cs = open(os.path.join(ROOT, 'src', 'Reimagined.OriginalFront', 'QuestTrial.cs'), encoding='utf-8').read()
pg = open(os.path.join(ROOT, 'src', 'Reimagined.OriginalFront', 'Program.cs'), encoding='utf-8').read()
check('the command prefix is the same on both ends, and the host case is guarded by the trial ids',
      ('public const string LiftCommand = "%s";' % qtr.MOVE_COMMAND) in cs
      and 'case var tl when QuestTrialIds.Count > 0 && tl.StartsWith(QuestTrial.LiftCommand, StringComparison.Ordinal):' in pg)
check('Program.cs: the E26-duty guards are behind OF_OPENING_NO_EXIT (read in Main only, like OF_QUEST_TRIAL)',
      pg.count('Environment.GetEnvironmentVariable(Bridge.OpeningNoExitSwitch)') == 1 and 'public const string OpeningNoExitSwitch = "OF_OPENING_NO_EXIT";' in pg
      and 'if (openingOn && OpeningNoExit) dutyHost.InOpening' in pg and 'if (OpeningNoExit && IsOpeningTerritory(territory) && Environment' in pg
      and 'if (openingOn) dutyHost.InOpening' not in pg)

# ============================================================================================== 3. r_despawn and Codex's pending patch
bf = open(os.path.join(HERE, 'bridge_front.py'), 'rb').read()
E24 = b"        for k in ('hp_q', 'death_q', 'hit_at'):      # E24 timing: nothing held for a removed actor\r\n            self.__dict__.get(k, {}).pop(m['id'], None)\r\n"
check('bridge_front.r_despawn: the E24 cleanup lines are unchanged byte for byte and the E26-hittiming cleanup follows on its own line',
      bf.count(E24) == 1 and bf.split(E24)[1].startswith(b"        self.__dict__.get('ht', {}).pop(m['id'], None)") and b"'hit_at', 'ht')" not in bf)
patch = os.path.join(ROOT, 'work', 'codex', 'pack11', 'fifo-gauge.patch')
if os.path.isfile(patch):
    def applies(*extra):
        return subprocess.run(['git', 'apply', '--check'] + list(extra) + [patch], cwd=ROOT, capture_output=True, text=True, timeout=300)
    tree = applies()
    if tree.returncode != 0 and applies('-R').returncode == 0:
        print('NOTE fifo-gauge.patch is already applied to the working tree (git apply --check -R passes): nothing to check')
    elif 'bridge_front.py' in tree.stderr or tree.returncode == 0:
        check('the pending Codex patch work/codex/pack11/fifo-gauge.patch applies to the working tree (git apply --check, read-only)', tree.returncode == 0, tree.stderr[-400:])
    else:
        print('NOTE fifo-gauge.patch does not apply for a reason outside bridge_front.py (superseded?): %s' % tree.stderr.strip()[-200:])
else:
    print('NOTE work/codex/pack11/fifo-gauge.patch is not in this checkout: patch applicability not checked')

# ============================================================================================== 4. names and commands in the live step files
def jload(*rel):
    with open(os.path.join(ROOT, *rel), encoding='utf-8') as fh:
        return json.load(fh)


QNAME = {}
for rel in (('data', 'original-client', 'quests', 'definitions-e25d.json'), ('data', 'original-client', 'quests', 'playable.json')):
    for q in jload(*rel)['quests']:
        QNAME.setdefault(q['questId'], q['name'])
tdir = os.path.join(ROOT, 'data', 'original-client', 'quests', 'trial')
for fn in sorted(os.listdir(tdir)) if os.path.isdir(tdir) else []:
    if fn.endswith('.json'):
        q = jload('data', 'original-client', 'quests', 'trial', fn)
        QNAME.setdefault(q['questId'], q['name'])
TNAME = {t['territory']: t['name'] for t in jload('data', 'original-client', 'travel', 'territories.json')['territories'] if t.get('name')}
LIVE = os.path.join(ROOT, 'work', 'e26', 'live')
docs = sorted(os.path.join(LIVE, x) for x in os.listdir(LIVE) if x.endswith('.md')) if os.path.isdir(LIVE) else []
steps = os.path.join(ROOT, 'work', 'e26', 'opening-live-steps.md')
if os.path.isfile(steps):
    docs.append(steps)
CJK = '一-鿿・！？、，·'
QPAT = re.compile(r'(?<![\d.])(6\d{4})\s*「([^」\n]+)」')    # 66079「名稱」
QCELL = re.compile(r'^(6\d{4})\s+(\S.*)$')                              # a cell `66079 名稱` in a table column headed 任務
TPAT = re.compile(r'([%s]{2,})\s*(?:（|\()?\s*(\d{3,4})(?:）|\))?(?![\d.])' % CJK)   # 名稱 148 / 名稱（148）
quest_bad, terr_bad, say_bad, pairs, tpairs = [], [], [], 0, 0
KNOWN_WRONG = ('威斯柏灣', '黑衫森林', '尋找莉莉菈大小姐', '以太之光')     # the three names the E26 review found + the aetheryte spelling (TC data: 乙太之光)
for p in docs:
    text = open(p, encoding='utf-8').read()
    base = os.path.basename(p)
    found = [(int(m.group(1)), m.group(2).strip()) for m in QPAT.finditer(text)]
    col = None
    for ln in text.splitlines():
        cells = [c.strip() for c in ln.strip().strip('|').split('|')] if ln.lstrip().startswith('|') else None
        if cells is None:
            col = None
        elif '任務' in cells:
            col = cells.index('任務')
        elif col is not None and col < len(cells) and QCELL.match(cells[col]):
            found.append((int(QCELL.match(cells[col]).group(1)), QCELL.match(cells[col]).group(2).strip()))
    for qid, name in found:
        if qid in QNAME:
            pairs += 1
            if name != QNAME[qid]:
                quest_bad.append((base, qid, name, QNAME[qid]))
    for m in TPAT.finditer(text):
        name, tid = m.group(1), int(m.group(2))
        full = TNAME.get(tid)
        if full is None or not any(name.endswith(t[-2:]) for t in TNAME.values()):
            continue                     # the text before the number is not a territory name
        tpairs += 1
        if not name.endswith(full):
            terr_bad.append((base, tid, name, full))
    for w in KNOWN_WRONG:
        if w in text:
            terr_bad.append((base, 'known wrong name', w, ''))
    for i, ln in enumerate(text.splitlines(), 1):
        if re.search(r'/say\s+travel to\b', ln):
            say_bad.append((base, i))
if docs:
    check('live step files (%d files): every quest id that is followed by a name (%d pairs) carries the name of the project TC data' % (len(docs), pairs),
          pairs >= 10 and not quest_bad, quest_bad[:8])
    check('live step files: every territory name written right before its id (%d pairs) is the territories.json string, and the names found wrong in E26 (review + fix stage) are gone' % tpairs,
          tpairs > 5 and not terr_bad, terr_bad[:8])
    check('live step files: `travel to` is never written as a /say chat command (the front forwards only travel unlock-mount / mount / dismount from chat)',
          not say_bad, say_bad[:8])
    fwd = open(os.path.join(HERE, 'bridge_front.py'), encoding='utf-8').read()
    check('bridge_front.py still has no chat forward for `travel to` (so the rule above is the right one)', "'travel to" not in fwd and '"travel to' not in fwd)
else:
    print('NOTE work/e26/live is not in this checkout: live step files not checked')

print('E26 FIX FRONT CHECKS %d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
