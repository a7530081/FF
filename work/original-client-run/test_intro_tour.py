"""E26-intro engineering checks for the front side of the seven 冒險者入門 quests (switch OF_QUEST_INTRO=1, default off).
No sockets, no client, no rules host: the rules answers come from a small Python model of the host ops (the real host is checked by
tests/Reimagined.IntroTour.Checks and the OriginalFront self-test). Run: python -B test_intro_tour.py (the suite runner does).
Nothing here proves client behaviour; work/e26/live/intro.md lists what the owner has to look at.

Covered: the data file is what its builder writes and agrees with an independent reading of the quest Lua; the switch off is
byte-identical to the module being absent (packets, rules messages, notes), including the yield and rules-answer paths; the switch on
walks accept -> three ToDos in every order -> report for one quest per city in the live scene mode (OF_SCENES_NEW=1 with the real
scene maps); trade cancel, the Gridania four-value trade answer, a yield during the trade, the Aetheryte-handler fallback, repeat
clicks; the start line of both ends; and the static blockers of the next stations (65564, 65998, 66131, 65737, 65999)."""
import hashlib
import importlib.util
import itertools
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
DATA = os.path.join(ROOT, 'data', 'original-client')
for k in ('OF_QUEST_INTRO', 'OF_QUEST_INTRO_FADE_FLAGS', 'OF_QUEST_INTRO_TRADE_AID', 'OF_QUEST_ALLOW_HANDOVER', 'OF_SCENES_NEW', 'OF_OPENING', 'OF_QUEST_CUTSCENE_FLAGS',
          'OF_QUEST_SCENE_FLAGS', 'OF_QUEST_TALK_FLAGS'):
    os.environ.pop(k, None)

import event_flow as F            # noqa: E402
import event_packets as ep        # noqa: E402
import scene_flow as SF           # noqa: E402
import intro_tour as IT           # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def switch(on):
    if on:
        os.environ['OF_QUEST_INTRO'] = '1'
    else:
        os.environ.pop('OF_QUEST_INTRO', None)


def jload(*rel):
    with open(os.path.join(ROOT, *rel), encoding='utf-8') as f:
        return json.load(f)


PLAYABLE_PATH = os.path.join(DATA, 'quests', 'playable.json')
PLAYABLE = {q['questId']: q for q in jload('data', 'original-client', 'quests', 'playable.json')['quests']}
TABLE_DOC = jload('data', 'original-client', 'quests', 'intro-tour.json')
TABLE = {q['questId']: q for q in TABLE_DOC['quests']}
SEVEN = [65621, 65644, 65659, 65660, 66104, 66105, 66106]
DOCS = SF.SceneDocs(os.path.join(DATA, 'quests', 'scenes'))
SHOPS = F.load_shops(os.path.join(DATA, 'items', 'shops.json'))
NPCDOC = {}


def npcdoc(t):
    if t not in NPCDOC:
        NPCDOC[t] = jload('data', 'original-client', 'npcs', '%d.json' % t)
    return NPCDOC[t]


# ============================================================================================== 1. import has no side effects
check('import of intro_tour reads nothing: the table cache is empty and table() is {} while the switch is off', IT._cache == {} and IT.table() == {} and IT._cache == {})
env = dict(os.environ, OF_QUEST_INTRO='1', PYTHONIOENCODING='utf-8')
out = subprocess.run([sys.executable, '-B', '-c',
                      'import event_flow as F, intro_tour as I; print(sorted(F.SUPPORTED_CAPABILITIES), I._cache == {}, F.intro is I)'],
                     cwd=HERE, env=env, capture_output=True, text=True, timeout=120)
check('a process with OF_QUEST_INTRO=1 that only imports event_flow still has the 7-name capability literal (E28 + quest-var-sync, + quest-battle, + event-abort-cleanup) and has not opened the table',
      out.stdout.strip() == "['cutscene', 'event-abort-cleanup', 'guild-join', 'hand-over', 'quest-battle', 'quest-var-sync', 'scene-zone-move'] True True", out.stdout + out.stderr)

# ============================================================================================== 2. data file
spec = importlib.util.spec_from_file_location('build_intro_tour', os.path.join(ROOT, 'work', 'e26', 'tools', 'build_intro_tour.py'))
gen = importlib.util.module_from_spec(spec); spec.loader.exec_module(gen)
with open(os.path.join(DATA, 'quests', 'intro-tour.json'), encoding='utf-8', newline='') as f:
    raw = f.read()
check('intro-tour.json is exactly what work/e26/tools/build_intro_tour.py writes (CRLF)', raw == gen.text().replace('\n', '\r\n'))
check('the table lists exactly the 7 quests of playable.json with capability attune (65645 is not listed there and not built)',
      sorted(TABLE) == SEVEN == sorted(q for q, v in PLAYABLE.items() if 'attune' in (v.get('capabilities') or [])) and 65645 not in PLAYABLE)


def independent(qid):
    """Second reading of the quest Lua, not the builder's: ToDo index -> counter from GetTodoArgs (the builder uses IsAcceptEvent),
    ToDo index -> target from the TC ToDo text of playable.json, the event item from GetEventItems at SEQ_1."""
    story = jload('data', 'story', 'scenes', '%d.json' % qid)
    todo_counter = {}
    for st in story['hooks']['GetTodoArgs']['steps']:
        m = re.search(r'p2 == (\d)$', st.get('condition') or '')
        e = st['args'][0]['expr'] if st.get('args') and isinstance(st['args'][0], dict) else ''
        c = re.search(r'GetQuest(UI8[A-F][LH])', e)
        if m and c and int(m.group(1)) < 3:
            todo_counter[int(m.group(1))] = c.group(1)
    seq1 = next(s for s in PLAYABLE[qid]['steps'] if s['seq'] == 1)
    text = {t['index']: t['text'] for t in seq1['todos']}
    names = {n['enpcBaseId']: n['name'] for n in seq1['targetEnpc']}
    merchant_i = next(i for i, t in text.items() if any(n in t for n in names.values()))
    merchant = next(b for b, n in names.items() if n in text[merchant_i])
    aeth_i = next(i for i, t in text.items() if '乙太之光' in t)
    guild_i = next(i for i in (0, 1, 2) if i not in (merchant_i, aeth_i))
    guild = next(b for b in names if b != merchant)
    gi = story['hooks']['GetEventItems']['steps'][1]
    return dict(aetheryte=todo_counter[aeth_i], guild=(guild, todo_counter[guild_i]), merchant=(merchant, todo_counter[merchant_i]),
                item=(story['defines']['ITEM0']['value'], re.search(r'GetQuest(UI8[A-F][LH])', gi['args'][1]['expr']).group(1)),
                todoCounters=[seq1['todos'][i]['counter'] for i in range(3)], luaTodo=[todo_counter[i] for i in range(3)])


ok, bad = True, []
for qid, row in TABLE.items():
    ind = independent(qid)
    same = (ind['aetheryte'] == row['aetheryte']['counter'] and ind['guild'] == (row['guild']['enpcBaseId'], row['guild']['counter'])
            and ind['merchant'] == (row['merchant']['enpcBaseId'], row['merchant']['counter'])
            and ind['item'] == (row['item']['eventItemId'], row['item']['counter']) and ind['todoCounters'] == ind['luaTodo']
            and len({row['aetheryte']['counter'], row['guild']['counter'], row['merchant']['counter'], row['item']['counter']}) == 4)
    if not same:
        ok = False; bad.append((qid, ind))
check('MEASURED-static: per quest the ToDo counter of aetheryte / guild / merchant and the event item counter agree between IsAcceptEvent '
      '(builder), GetTodoArgs + TC ToDo text (this file) and playable.json todos; four distinct counters each', ok, bad)
check('the counter of a target differs by city (Ul\'dah: aetheryte BL, guild AL, merchant BH; Gridania: AL, BH, BL; Limsa: BL, AL, BH)',
      {c: next((r['aetheryte']['counter'], r['guild']['counter'], r['merchant']['counter']) for r in TABLE.values() if r['city'] == c) for c in ('uldah', 'gridania', 'limsa')}
      == {'uldah': ('UI8BL', 'UI8AL', 'UI8BH'), 'gridania': ('UI8AL', 'UI8BH', 'UI8BL'), 'limsa': ('UI8BL', 'UI8AL', 'UI8BH')})
ok, bad = True, []
for qid, row in TABLE.items():
    q = PLAYABLE[qid]
    a = row['aetheryte']
    placed = (any(x['aetheryteId'] == a['aetheryteId'] and x['instanceId'] == a['instanceId'] for x in npcdoc(a['territoryId'])['aetherytes'])
              and all(any(n['enpcBaseId'] == row[k]['enpcBaseId'] and n['name'] == row[k]['name'] for n in npcdoc(row[k]['territoryId'])['npcs']) for k in ('guild', 'merchant'))
              and any(n['enpcBaseId'] == row['issuer']['enpcBaseId'] for n in npcdoc(row['issuer']['territoryId'])['npcs'])
              and any(n['enpcBaseId'] == row['receiver']['enpcBaseId'] for n in npcdoc(row['receiver']['territoryId'])['npcs'])
              and (row['issuer']['enpcBaseId'], row['receiver']['enpcBaseId']) == (q['issuer']['enpcBaseId'], q['receiver']['enpcBaseId']))
    if not placed:
        ok = False; bad.append(qid)
check('every target of the table is placed in the npcs file of its territory with the same TC name (aetheryte instance, guild, merchant, issuer, receiver)', ok, bad)
check('the report scene of the table is the scene playable.json already plays at seq 255 (this module does not play it)',
      all([x['scene'] for x in next(s for s in PLAYABLE[q]['steps'] if s['seq'] == 255)['scenes']] == [r['scenes']['report']] for q, r in TABLE.items()))
check('nibble decoder: vars [0x21, 0x43, 0xF5, 0, 0, 0] -> AL 1, AH 2, BL 3, BH 4, CL 5, CH 15 (low nibble first, = event_flow.quest_vars)',
      [IT.nibble([0x21, 0x43, 0xF5, 0, 0, 0], c) for c in ('UI8AL', 'UI8AH', 'UI8BL', 'UI8BH', 'UI8CL', 'UI8CH')] == [1, 2, 3, 4, 5, 15]
      and IT.UI8 == F.UI8_VARS and list(F.quest_vars({'UI8CH': 1, 'UI8BL': 1})) == [0, 1, 0x10, 0, 0, 0])


# ============================================================================================== harness
class Rules:
    """Python model of the host ops this flow sends (accept with the item counter, attune, intro-todo, complete)."""

    def __init__(self, mirror_level=1):
        self.active, self.attuned, self.completed, self.ops = {}, set(), set(), []

    def entry(self, qid):
        p = self.active[qid]
        return dict(slot=0, quest=qid, seq=p['seq'], flags=0, acceptJob=1, vars=list(F.quest_vars(p['c'])))

    def answer(self, r):
        self.ops.append((r['type'], r.get('op'), r.get('kind')))
        if r['type'] == 'aetheryte-op':
            new = r['id'] not in self.attuned
            self.attuned.add(r['id'])
            return dict(type='aetheryte-result', ctx=r['ctx'], accepted=True, reason=None, newlyAttuned=new, id=r['id'])
        qid, op = r['questId'], r['op']

        def no(reason):
            return dict(type='quest-result', ctx=r['ctx'], op=op, questId=qid, accepted=False, reason=reason)
        row = TABLE.get(qid)
        if op == 'accept':
            if qid in self.active:
                return no('already-active')
            self.active[qid] = dict(seq=1, c={row['item']['counter']: 1} if row and IT.enabled() else {})
            return dict(type='quest-result', ctx=r['ctx'], op=op, questId=qid, accepted=True, slot=0, entry=self.entry(qid))
        if op == 'intro-todo':
            if not IT.enabled():
                return no('unknown-op')
            p = self.active.get(qid)
            if p is None or p['seq'] != 1:
                return no('not-at-intro-step')
            k = r['kind']
            if k == 'aetheryte' and (r['aetheryte'] != row['aetheryte']['aetheryteId'] or r['aetheryte'] not in self.attuned):
                return no('attune-first')
            if k in ('guild', 'merchant') and r['npc'] != row[k]['enpcBaseId']:
                return no('wrong-npc')
            if p['c'].get(row[k]['counter']):
                return no('already-credited')
            p['c'][row[k]['counter']] = 1
            p['c'][row['item']['counter']] = 0 if p['c'].get(row['merchant']['counter']) else 1
            if all(p['c'].get(row[x]['counter']) for x in ('aetheryte', 'guild', 'merchant')):
                p['seq'], p['c'] = 255, {}
            return dict(type='quest-result', ctx=r['ctx'], op=op, questId=qid, accepted=True, slot=0, entry=self.entry(qid))
        if op == 'complete':
            if qid not in self.active or self.active[qid]['seq'] != 255:
                return no('not-ready')
            del self.active[qid]; self.completed.add(qid)
            return dict(type='quest-result', ctx=r['ctx'], op=op, questId=qid, accepted=True, slot=0, cleared=True, completeFlag=True)
        return no('unknown-op')


def trace(step, log):
    for name, op, payload in step.packets:
        log.append(('pk', name, op, bytes(payload).hex()))
    for r in step.rules:
        log.append(('rule', json.dumps(r, sort_keys=True)))
    for n in step.notes:
        log.append(('note', n))
    for h in step.finished:
        log.append(('fin', h))
    for t in step.travel:
        log.append(('travel', json.dumps(t, sort_keys=True)))


def last_play(step):
    plays = [ep.decode_event_play(p[2]) for p in step.packets if p[0] == 'EventPlay']
    return plays[-1] if plays else None


def drive(flow, rules, step, log, ret=None, limit=40):
    """Run one event to its end: rules messages are answered by `rules`, each EventPlay is answered with ret(scene) (default [1] plus the
    two-value quest tail for quest handlers). Returns the scenes played."""
    played = []
    for _ in range(limit):
        trace(step, log)
        if step.rules:
            step = flow.on_rules(rules.answer(step.rules[0]))
            continue
        p = last_play(step)
        if p is None:
            return played
        played.append(p['scene'])
        params = (ret or (lambda sc, h: [1, 0, 0] if (h >> 16) == 1 else []))(p['scene'], p['handler'])
        if params is None:
            return played                          # leave the scene open (the caller continues by hand)
        step = flow.on_scene_return(p['handler'], p['scene'], 0, params)
    raise AssertionError('event did not end')


def names(log):
    return [x[1] for x in log if x[0] == 'pk']


def notes(log):
    return [x[1] for x in log if x[0] == 'note']


def npc_target(t, base):
    n = next(x for x in npcdoc(t)['npcs'] if x['enpcBaseId'] == base)
    return n['instanceId'] | (1 << 32)


class World:
    """Plans + mirror + rules for one configuration; a fresh EventFlow per territory like the live front builds one per zone."""

    def __init__(self, scenes_new=True, level=1, completed=(), acn=False):
        self.plans = F.QuestPlans.load(PLAYABLE_PATH, scenes_new=scenes_new)
        self.mirror = F.QuestMirror(); self.mirror.level = level; self.mirror.completed = set(completed)
        if acn:
            with patch.dict(os.environ, OF_QUEST_TRIAL='65645,65643', OF_SCENES_NEW='1', OF_QUEST_ALLOW_HANDOVER='1'):
                assert trial.apply(self.plans) == [65643,65645]
            self.mirror.job_id = 26
        self.rules = Rules()
        self.flows, self.scenes_new, self.logs = {}, scenes_new, []

    def flow(self, t):
        if t not in self.flows:
            self.flows[t] = F.EventFlow(F.NpcTable.load(os.path.join(DATA, 'npcs', '%d.json' % t)), self.plans, self.mirror, SHOPS,
                                        scene_docs=DOCS if self.scenes_new else None, log=self.logs.append)
        return self.flows[t]

    def talk(self, t, target, handler, ret=None):
        log = []
        fl = self.flow(t)
        played = drive(fl, self.rules, fl.on_talk(target, handler), log, ret)
        return played, log

    def npc(self, qid, key, ret=None):
        row = TABLE[qid]
        return self.talk(row[key]['territoryId'], npc_target(row[key]['territoryId'], row[key]['enpcBaseId']), qid, ret)

    def aetheryte(self, qid, ret=None, handler=None):
        a = TABLE[qid]['aetheryte']
        return self.talk(a['territoryId'], a['instanceId'] | (1 << 32), qid if handler is None else handler, ret)

    def seq(self, qid):
        return self.mirror.active.get(qid, {}).get('seq')

    def nib(self, qid, key):
        return IT.nibble(self.mirror.active[qid]['vars'], TABLE[qid][key]['counter'])


PREV = {66104: 66130, 65621: 65575, 65644: 65643}     # 65643 is not in playable.json: completed by hand here (a test grant in play)
ONE_PER_CITY = (66104, 65621, 65644)

# ============================================================================================== 3. switch off = module absent
sha_before = hashlib.sha256(open(PLAYABLE_PATH, 'rb').read()).hexdigest()


def off_scenario(scenes_new):
    """Everything the intro hooks sit on, with the switch unset: accept attempt, seq-1 talks, the aetheryte on both handlers with its
    rules answer and menu return, a yield on a quest session, a quest-result for a quest session, the report."""
    out = []
    for qid in ONE_PER_CITY:
        row = TABLE[qid]
        w = World(scenes_new=scenes_new, completed=(PREV[qid],))
        out.append(('caps', qid, tuple(w.plans.get(qid)['capabilities']), next(s for s in w.plans.get(qid)['steps'] if s['seq'] == 1).get('scenesBlocked')))
        out.append(('available', qid, F._available(w.plans, w.mirror, qid)))
        out += w.npc(qid, 'issuer')[1]                                   # not offered
        w.mirror.apply_entry(dict(slot=0, quest=qid, seq=1, flags=0, acceptJob=1, vars=[0] * 6))     # as if it were active at seq 1
        w.rules.active[qid] = dict(seq=1, c={})
        out += w.npc(qid, 'guild')[1]
        out += w.npc(qid, 'merchant')[1]
        out += w.aetheryte(qid)[1]                                       # quest handler on the aetheryte
        a = row['aetheryte']
        played, log = w.talk(a['territoryId'], a['instanceId'] | (1 << 32), 0x50000 | a['aetheryteId'], ret=lambda sc, h: [])   # Aetheryte handler
        out += log
        fl = w.flow(a['territoryId'])
        # a yield for a quest session that waits for a return (flat path) and for no session
        st = fl.on_talk(npc_target(row['receiver']['territoryId'], row['receiver']['enpcBaseId']), qid) if a['territoryId'] == row['receiver']['territoryId'] else None
        if st is not None:
            trace(st, out)
        trace(fl.on_yield(qid, 3, 7, [1, 2]), out)
        trace(fl.release_all(), out)
        # report path
        w.mirror.apply_entry(dict(slot=0, quest=qid, seq=255, flags=0, acceptJob=1, vars=[0] * 6))
        w.rules.active[qid] = dict(seq=255, c={})
        out += w.npc(qid, 'receiver')[1]
        out.append(('done', qid, qid in w.mirror.completed, sorted(w.rules.ops)))
    # a non-intro quest through accept + rules answer + report (66130 in 182), the quest-result branch of on_rules
    w = World(scenes_new=scenes_new)
    q = PLAYABLE[66130]
    out += w.talk(182, npc_target(182, q['issuer']['enpcBaseId']), 66130)[1]
    out += w.talk(182, npc_target(182, q['receiver']['enpcBaseId']), 66130)[1]
    return out


switch(False)
with_module = {m: off_scenario(m) for m in (True, False)}
saved = F.intro
F.intro = None
try:
    without_module = {m: off_scenario(m) for m in (True, False)}
finally:
    F.intro = saved
for m in (True, False):
    check('switch OFF, scene mode %s: %d trace items (packets byte for byte, rules messages, notes, finishes) are identical to event_flow without the module'
          % ('OF_SCENES_NEW=1' if m else 'default', len(with_module[m])), with_module[m] == without_module[m] and len(with_module[m]) > 60,
          next(((a, b) for a, b in zip(with_module[m], without_module[m]) if a != b), None))
off = with_module[True]
check('switch OFF: the seven quests keep capability attune, seq 1 keeps scenesBlocked in OF_SCENES_NEW=1 mode and none is offered',
      all(x[2] == ('attune',) and x[3] for x in off if x[0] == 'caps') and not any(x[2] for x in off if x[0] == 'available')
      and not any(F._available(World(completed=(66130, 65575, 65643)).plans, World(completed=(66130, 65575, 65643)).mirror, q) for q in SEVEN))
check('switch OFF: no intro note, no intro-todo op, the table file was never opened', not any('intro' in n for n in notes(off)) and
      not any('intro-todo' in x[1] for x in off if x[0] == 'rule') and IT._cache == {})

# ============================================================================================== 4. switch on
switch(True)
w0 = World(completed=(66130, 65575, 65643))
check('switch ON: install lifts attune and the seq-1 scenesBlocked of the 7 quests in memory only (literal, playable.json bytes unchanged) and the 7 are offered',
      all(w0.flow(182).plans.get(q)['capabilities'] == [] and not next(s for s in w0.plans.get(q)['steps'] if s['seq'] == 1).get('scenesBlocked') for q in SEVEN)
      and all(F._available(w0.plans, w0.mirror, q) for q in SEVEN) and F.SUPPORTED_CAPABILITIES == {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene', 'quest-var-sync', 'quest-battle', 'event-abort-cleanup'}
      and hashlib.sha256(open(PLAYABLE_PATH, 'rb').read()).hexdigest() == sha_before and w0.plans.intro_quests == set(SEVEN))
check('switch ON: one log line per plans object names the switch and the quests', len([x for x in w0.logs if x.startswith('intro: OF_QUEST_INTRO=1 serves 7 quests') and 'OF_QUEST_INTRO_FADE_FLAGS=- OF_QUEST_INTRO_TRADE_AID=-' in x]) == 1 and
      (w0.flow(130), len([x for x in w0.logs if x.startswith('intro: OF_QUEST_INTRO=1')]))[1] == 1, w0.logs)
wq = World(completed=(66130, 65575)); wq.flow(182)
check('switch ON: a quest whose prerequisite is not completed (65644 needs 65643, not listed) is still not offered',
      not F._available(wq.plans, wq.mirror, 65644) and F._available(wq.plans, wq.mirror, 66104))

import quest_trial as trial
from unittest.mock import patch
with patch.dict(os.environ, OF_QUEST_TRIAL='65645,65643', OF_SCENES_NEW='1', OF_QUEST_ALLOW_HANDOVER='1'):
    PREV[65645] = 65643
    TABLE[65645] = trial.load(65645)['trial']['introTourRow']
    for key in ('OF_QUEST_INTRO', 'OF_SCENES_NEW', 'OF_QUEST_ALLOW_HANDOVER'):
        with patch.dict(os.environ, {key:'0'}):
            probe = World()
            check('ACN disabled without ' + key, trial.apply(probe.plans) == [65643])
    with patch.dict(os.environ, OF_QUEST_TRIAL='65645'):
        check('ACN requires the first quest', not trial.apply(World().plans))

for qid in ONE_PER_CITY + (65645,):
    row = TABLE[qid]; sc = row['scenes']; city = row['city']
    # ---- decline
    w = World(completed=(PREV[qid],), acn=qid == 65645)
    played, log = w.npc(qid, 'issuer', ret=lambda s, h: [0, 0, 0])
    check('%s %d decline: offer scene %d only, no rules op, one EventStart / one EventFinish' % (city, qid, sc['offer']),
          played == [sc['offer']] and not w.rules.ops and names(log).count('EventStart') == 1 and names(log).count('EventFinish') == 1 and qid not in w.mirror.active, (played, names(log)))
    # ---- accept: offer -> accept scene -> accept op
    w = World(completed=(PREV[qid],), acn=qid == 65645)
    played, log = w.npc(qid, 'issuer')
    kinds = [x[0] if x[0] != 'pk' else x[1] for x in log if x[0] in ('pk', 'rule')]
    check('%s %d accept (OF_SCENES_NEW=1, real scene maps): scenes %s in the opening territory %d, then ONE accept op after the accept scene, UpdateQuest + EventFinish on its answer; '
          'item counter %s = 1 in the mirror' % (city, qid, [sc['offer'], sc['accept']], row['issuer']['territoryId'], row['item']['counter']),
          played == [sc['offer'], sc['accept']] and w.rules.ops == [('quest-op', 'accept', None)]
          and kinds == ['EventStart', 'EventPlay', 'EventPlay', 'rule', 'UpdateQuest', 'QuestTracker', 'EventFinish']
          and w.seq(qid) == 1 and w.nib(qid, 'item') == 1 and not w.flow(row['issuer']['territoryId']).open, (played, kinds, w.rules.ops))
    # Simulate a delayed first-zone reply after the second objective and again after the third.
    probe = World(completed=(PREV[qid],), acn=qid == 65645)
    recorded = []
    original_answer = probe.rules.answer
    def record(r):
        result = original_answer(r)
        recorded.append(result)
        return result
    probe.rules.answer = record
    probe.npc(qid, 'issuer')
    accepted = recorded[-1]
    probe.aetheryte(qid)
    attuned = recorded[-1]
    probe.npc(qid, 'guild')
    next_flow = probe.flow(row['guild']['territoryId'])
    for label, stale in [('attune',attuned), ('accept',accepted),
                         ('wrong outer id',dict(accepted,questId=0))]:
        echo = next_flow.on_rules(stale)
        check('%d stale %s after zone transition preserves both credits' % (qid,label),
              not echo.packets and not echo.finished and probe.nib(qid,'guild')==probe.nib(qid,'aetheryte')==1)
    probe.npc(qid, 'merchant')
    echo = next_flow.on_rules(attuned)
    check('%d old credit cannot reopen a finished step' % qid, probe.seq(qid)==255 and not echo.packets)

    # Simulate a wrong, but correctly numbered, result while the guild is waiting.
    probe = World(completed=(PREV[qid],), acn=qid == 65645)
    probe.npc(qid, 'issuer')
    guild = row['guild']
    gf = probe.flow(guild['territoryId'])
    step = gf.on_talk(npc_target(guild['territoryId'],guild['enpcBaseId']),qid)
    for _ in range(10):
        if step.rules:
            break
        play = last_play(step)
        step = gf.on_scene_return(qid,play['scene'],0,[1,0,0])
    valid = probe.rules.answer(step.rules[0])
    e = valid['entry']
    malformed = [dict(valid,op='accept'),dict(valid,questId=0),dict(valid,ctx=True),
                 dict(valid,entry=dict(e,slot=7)),dict(valid,entry=dict(e,seq=255)),
                 dict(valid,entry=dict(e,quest=0)),dict(valid,entry=dict(e,vars=[0]*6))]
    ignored = [gf.on_rules(bad) for bad in malformed]
    check('%d wrong guild replies do not consume the pending request' % qid,
          all(not x.packets and not x.finished for x in ignored) and qid in gf.open and probe.nib(qid,'guild')==0)
    good = gf.on_rules(valid)
    check('%d valid guild reply still applies once' % qid,
          good.finished==[qid] and probe.nib(qid,'guild')==1 and not gf.open)

    # ---- each ToDo alone does not advance; all six orders reach 255 only on the third
    acts = {'aetheryte': lambda w: w.aetheryte(qid), 'guild': lambda w: w.npc(qid, 'guild'), 'merchant': lambda w: w.npc(qid, 'merchant')}
    want = {'aetheryte': sc['aetheryte'], 'guild': sc['guild'], 'merchant': [sc['trade']] + sc['tradeOk']}
    ok, info = True, []
    for order in itertools.permutations(('aetheryte', 'guild', 'merchant')):
        w = World(completed=(PREV[qid],), acn=qid == 65645)
        w.npc(qid, 'issuer')
        for i, k in enumerate(order):
            played, log = acts[k](w)
            nm = names(log)
            good = (played == want[k] and nm.count('EventStart') == 1 and nm.count('EventFinish') == 1 and nm.count('UpdateQuest') == 1
                    and (w.seq(qid) == (1 if i < 2 else 255))
                    and (i == 2 or (w.nib(qid, k) == 1 and w.nib(qid, 'item') == (0 if 'merchant' in order[:i + 1] else 1)))
                    and (k != 'aetheryte' or nm.count('ActorControlSelf') == 1)
                    and not any(fl.open for fl in w.flows.values()))
            if not good:
                ok = False; info.append((order, k, played, nm, w.seq(qid)))
        ok = ok and w.mirror.active[qid]['vars'] == [0] * 6 and [o for o in w.rules.ops if o[1] == 'intro-todo'] == [('quest-op', 'intro-todo', k) for k in order]
    check('%s %d seq 1: the three ToDos in all 6 orders: each plays its scenes (aetheryte %s, guild %s, merchant %s), sets only its own counter, '
          'the event item counter drops at the hand-over, seq stays 1 until the third and is then 255 with cleared vars'
          % (city, qid, want['aetheryte'], want['guild'], want['merchant']), ok, info[:2])
    # ---- already attuned still credits, without the learn packet
    w = World(completed=(PREV[qid],), acn=qid == 65645); w.npc(qid, 'issuer')
    w.rules.attuned.add(row['aetheryte']['aetheryteId']); w.mirror.attuned.add(row['aetheryte']['aetheryteId'])
    played, log = w.aetheryte(qid)
    check('%s %d: an aetheryte that is already attuned still credits the ToDo (no learn-teleport packet)' % (city, qid),
          played == sc['aetheryte'] and w.nib(qid, 'aetheryte') == 1 and 'ActorControlSelf' not in names(log), (played, names(log)))
    # ---- repeat click on a credited target
    played2, log2 = w.aetheryte(qid)
    check('%s %d: a second click on the credited aetheryte plays nothing and sends no op (one EventStart / one EventFinish)' % (city, qid),
          played2 == [] and not any(x[0] == 'rule' for x in log2) and names(log2) == ['EventStart', 'EventFinish'], names(log2))
    # ---- trade cancel leaves the state
    played, log = w.npc(qid, 'merchant', ret=lambda s, h: [0, 0])          # Lua returns nothing: only the two-value quest tail
    check('%s %d trade cancel (return = tail only): scenes %s, no intro-todo, merchant counter 0, item counter still 1' % (city, qid, [sc['trade']] + sc['tradeCancel']),
          played == [sc['trade']] + sc['tradeCancel'] and ('quest-op', 'intro-todo', 'merchant') not in w.rules.ops and w.nib(qid, 'merchant') == 0 and w.nib(qid, 'item') == 1
          and names(log).count('EventFinish') == 1, (played, names(log)))
    # ---- a yield during the trade scene is logged and answers nothing; the later return still works
    fl = w.flow(row['merchant']['territoryId'])
    log = []
    st = fl.on_talk(npc_target(row['merchant']['territoryId'], row['merchant']['enpcBaseId']), qid); trace(st, log)
    y = fl.on_yield(qid, sc['trade'], 2, [1, 0, 0]); ylog = []; trace(y, ylog)
    still_open = qid in fl.open and fl.open[qid].waiting == 'return'
    played = [sc['trade']] + drive(fl, w.rules, fl.on_scene_return(qid, sc['trade'], 0, [1, 5, 6, 7, 0, 0] if city == 'gridania' else [1, 0, 0]), log)
    check('%s %d: a yield during the NpcTrade scene is only logged (no packet, session keeps waiting; E26-fix adds the release-timer note); the scene return %s then hands over: scenes %s, merchant credited'
          % (city, qid, '[1, a, b, c] + tail' if city == 'gridania' else '[1] + tail', played),
          [x[0] for x in ylog] == ['note', 'note'] and 'released (result 0) after' in ylog[1][1] and 'YIELD' in ylog[0][1] and 'yield id 2' in ylog[0][1] and still_open
          and played == [sc['trade']] + sc['tradeOk'] and w.nib(qid, 'merchant') == 1 and w.nib(qid, 'item') == 0, (ylog, played))
    # ---- other NPC at seq 1: the existing answer
    played, log = w.npc(qid, 'receiver')
    check('%s %d seq 1 at the receiver: the existing "nothing to do" answer, no scene' % (city, qid), played == [] and any('nothing to do with NPC' in n for n in notes(log)), notes(log))
    # ---- the last ToDo, then the report through the existing path
    w.npc(qid, 'guild')
    played, log = w.npc(qid, 'receiver')
    check('%s %d report (OF_SCENES_NEW=1): seq 255, the existing flat path plays scene %d and completes the quest (one complete op, QuestCompleteFlag, one EventFinish)' % (city, qid, sc['report']),
          w.rules.ops[-1] == ('quest-op', 'complete', None) and played == [sc['report']] and qid in w.mirror.completed and 'QuestCompleteFlag' in names(log)
          and names(log).count('EventFinish') == 1 and not any('intro' in n for n in notes(log)), (played, names(log), notes(log)))
    # ---- Aetheryte-handler fallback
    w = World(completed=(PREV[qid],), acn=qid == 65645); w.npc(qid, 'issuer')
    a = row['aetheryte']
    played, log = w.talk(a['territoryId'], a['instanceId'] | (1 << 32), 0x50000 | a['aetheryteId'], ret=lambda s, h: [])
    menu = [ep.decode_event_play(bytes.fromhex(x[3])) for x in log if x[0] == 'pk' and x[1] == 'EventPlay']
    check('%s %d fallback: the client sends the Aetheryte handler %#x: attune + intro-todo credit, quest scenes skipped (noted), then the normal menu scene 0 (flags 0x2000) and its close'
          % (city, qid, 0x50000 | a['aetheryteId']),
          w.rules.ops[-2:] == [('aetheryte-op', 'attune', None), ('quest-op', 'intro-todo', 'aetheryte')] and w.nib(qid, 'aetheryte') == 1 and played == [0]
          and menu[0]['flags'] == 0x2000 and names(log).count('EventFinish') == 1 and any('quest scenes skipped' in n for n in notes(log)), (played, w.rules.ops, names(log)))
    played, log = w.talk(a['territoryId'], a['instanceId'] | (1 << 32), 0x50000 | a['aetheryteId'], ret=lambda s, h: [])
    check('%s %d: the next click on the Aetheryte handler is the plain menu again (no rules op)' % (city, qid), played == [0] and not any(x[0] == 'rule' for x in log), names(log))

del TABLE[65645]
check('ACN trial never leaks into the shared table', sorted(IT.table()) == SEVEN)
# Gridania's report NPC 繆恩 1000100 @132 sits on a quest layer (spawn policy quest-gated); Ul'dah's 莫莫蒂 1001353 @130 is standing
w = World(completed=(65575,))
tb = w.flow(132).table
vis = lambda: any(n['enpcBaseId'] == 1000100 for n in tb.visible(w.mirror, w.plans))
v0 = vis()                                   # 65659 is available (prerequisite done) -> listed
w.npc(65659, 'issuer'); v1 = vis()            # active at seq 1
w.npc(65659, 'guild'); w.aetheryte(65659); w.npc(65659, 'merchant'); v2 = w.seq(65659) == 255 and vis()
gate = next(n for n in npcdoc(132)['npcs'] if n['enpcBaseId'] == 1000100)['spawn']
check('gridania report NPC 繆恩 1000100 @132 is quest-gated: the front lists her for spawning while an intro quest is available / active / at report, '
      '65564 (station 3) is on the same gate (the list is only SENT with OF_NPC_SPAWN=1; whether the client shows her itself is OPEN); '
      "Ul'dah's 莫莫蒂 1001353 @130 is standing",
      gate['policy'] == 'quest-gated' and {65621, 65659, 65660, 65564} <= set(gate['questIds']) and (v0, v1, v2) == (True, True, True)
      and next(n for n in npcdoc(130)['npcs'] if n['enpcBaseId'] == 1001353)['spawn']['policy'] == 'standing', (v0, v1, v2))

# every one of the seven, shortest walk (accept, three ToDos, report)
ok, info = True, []
for qid in SEVEN:
    w = World(completed=(66130, 65575, 65643))
    w.npc(qid, 'issuer'); w.npc(qid, 'guild'); w.aetheryte(qid); w.npc(qid, 'merchant'); w.npc(qid, 'receiver')
    if qid not in w.mirror.completed or [o[1:] for o in w.rules.ops] != [('accept', None), ('intro-todo', 'guild'), ('attune', None), ('intro-todo', 'aetheryte'), ('intro-todo', 'merchant'), ('complete', None)]:
        ok = False; info.append((qid, w.rules.ops))
check('all 7 quests: accept, guild, aetheryte, merchant, report complete the quest with exactly 6 rules ops each', ok, info)

# default scene mode (no OF_SCENES_NEW=1): the module does not depend on SceneRun
w = World(scenes_new=False, completed=(66130,))
w.npc(66104, 'issuer'); w.npc(66104, 'guild'); w.aetheryte(66104); w.npc(66104, 'merchant'); w.npc(66104, 'receiver')
check('default scene mode with the switch on: 66104 walks the same way (the flat scene plumbing only)', 66104 in w.mirror.completed)

# switch on does not change anything else: a non-intro quest and an aetheryte with no intro quest waiting
switch(False); wa = World(); a_off = wa.talk(182, npc_target(182, PLAYABLE[66130]['issuer']['enpcBaseId']), 66130)[1] + \
    wa.talk(130, 3885037 | (1 << 32), 0x50009, ret=lambda s, h: [])[1]
switch(True); wb = World(); a_on = wb.talk(182, npc_target(182, PLAYABLE[66130]['issuer']['enpcBaseId']), 66130)[1] + \
    wb.talk(130, 3885037 | (1 << 32), 0x50009, ret=lambda s, h: [])[1]
check('switch ON: the first quest 66130 and an aetheryte click with no intro quest waiting produce the same %d trace items as with the switch off' % len(a_off),
      a_on == a_off and len(a_off) > 10, next(((x, y) for x, y in zip(a_on, a_off) if x != y), None))

# scene flags: 0 unless OF_QUEST_INTRO_FADE_FLAGS is set, then only the scenes whose last fade is a FadeOut
w = World(completed=(66130,)); _, log = w.npc(66104, 'issuer')
flags0 = [ep.decode_event_play(bytes.fromhex(x[3]))['flags'] for x in log if x[0] == 'pk' and x[1] == 'EventPlay']
os.environ['OF_QUEST_INTRO_FADE_FLAGS'] = '0xC02'
w = World(completed=(66130,)); _, log = w.npc(66104, 'issuer'); _, log2 = w.npc(66104, 'guild')
flags1 = [ep.decode_event_play(bytes.fromhex(x[3]))['flags'] for x in log + log2 if x[0] == 'pk' and x[1] == 'EventPlay']
os.environ.pop('OF_QUEST_INTRO_FADE_FLAGS')
check('scene flags are 0 (INFERRED); OF_QUEST_INTRO_FADE_FLAGS=0xC02 changes only scenes whose last fade is a FadeOut (accept scene 50, not the offer or the guild talk)',
      flags0 == [0, 0] and flags1 == [0, 0xC02, 0] and 50 in TABLE[66104]['lastFadeIsFadeOut'] and 3 not in TABLE[66104]['lastFadeIsFadeOut'], (flags0, flags1))

# E27 talk stage: OF_QUEST_SCENE_FLAGS=3 gives the plain offer / guild-talk scenes OF_QUEST_TALK_FLAGS (default 0x800); fade scenes keep FADE_FLAGS
ROLES_ALL = ('offer', 'accept', 'talk', 'trade', 'after', 'cancel', 'aetheryte', None)
def all_flags():
    return [IT._flags(TABLE[q], sc, role) for q in SEVEN for sc in sorted({x for v in TABLE[q]['scenes'].values() for x in (v if isinstance(v, list) else [v])})
            for role in ROLES_ALL]
base_all = all_flags()
same = []
for v in (None, '1', '2', 'invalid'):
    for fade in (None, '0xC02'):
        if v is None:
            os.environ.pop('OF_QUEST_SCENE_FLAGS', None)
        else:
            os.environ['OF_QUEST_SCENE_FLAGS'] = v
        if fade:
            os.environ['OF_QUEST_INTRO_FADE_FLAGS'] = fade
        cur = all_flags()
        os.environ.pop('OF_QUEST_INTRO_FADE_FLAGS', None)
        os.environ.pop('OF_QUEST_SCENE_FLAGS', None)
        if fade:
            os.environ['OF_QUEST_INTRO_FADE_FLAGS'] = fade
        ref = all_flags()
        os.environ.pop('OF_QUEST_INTRO_FADE_FLAGS', None)
        same.append(cur == ref)
check('E27 talk stage off: OF_QUEST_SCENE_FLAGS unset / 1 / 2 / invalid leaves every intro scene flag (%d scene x role pairs, with and without FADE_FLAGS) unchanged' % len(base_all),
      all(same) and not any(base_all), same)
os.environ['OF_QUEST_SCENE_FLAGS'] = '3'
w = World(completed=(66130,)); _, log = w.npc(66104, 'issuer'); _, log2 = w.npc(66104, 'guild')
flags3 = [ep.decode_event_play(bytes.fromhex(x[3]))['flags'] for x in log + log2 if x[0] == 'pk' and x[1] == 'EventPlay']
os.environ['OF_QUEST_INTRO_FADE_FLAGS'] = '0xC02'
w = World(completed=(66130,)); _, log = w.npc(66104, 'issuer'); _, log2 = w.npc(66104, 'guild')
flags3f = [ep.decode_event_play(bytes.fromhex(x[3]))['flags'] for x in log + log2 if x[0] == 'pk' and x[1] == 'EventPlay']
os.environ.pop('OF_QUEST_INTRO_FADE_FLAGS')
check('E27 OF_QUEST_SCENE_FLAGS=3: offer 0 and guild talk 3 send 0x800, accept 50 (fade) stays 0; with FADE_FLAGS=0xC02 accept 50 gets 0xC02 (compatible)',
      flags3 == [0x800, 0, 0x800] and flags3f == [0x800, 0xC02, 0x800], (flags3, flags3f))
for fade in ('0', '0xC02'):
    for talk in ('0x800', '0x2000'):
        os.environ['OF_QUEST_INTRO_FADE_FLAGS'] = fade
        os.environ['OF_QUEST_TALK_FLAGS'] = talk
        os.environ['OF_QUEST_SCENE_FLAGS'] = '3'
        expected = all_flags()
        os.environ['OF_QUEST_SCENE_FLAGS'] = '4'
        check('intro mode 4 inherits mode 3 on seven quests, fade=%s talk=%s' % (fade, talk), all_flags() == expected)
        w = World(completed=(66130,))
        _, start = w.npc(66104, 'issuer')
        _, guild = w.npc(66104, 'guild')
        actual = [ep.decode_event_play(bytes.fromhex(x[3]))['flags'] for x in start + guild if x[0] == 'pk' and x[1] == 'EventPlay']
        check('mode 4 preserves offer, fade and guild flags', actual == [int(talk,0), int(fade,0), int(talk,0)], actual)
os.environ.pop('OF_QUEST_INTRO_FADE_FLAGS')
os.environ.pop('OF_QUEST_TALK_FLAGS')
os.environ['OF_QUEST_SCENE_FLAGS'] = '3'
on3 = {(q, sc, role): IT._flags(TABLE[q], sc, role) for q in SEVEN for role in ROLES_ALL
       for sc in sorted({x for v in TABLE[q]['scenes'].values() for x in (v if isinstance(v, list) else [v])})}
leak = sorted(k for k, v in on3.items() if v and (k[2] not in ('offer', 'talk') or k[1] in TABLE[k[0]]['lastFadeIsFadeOut']))
hit = sorted({(q, sc) for (q, sc, role), v in on3.items() if v})
check('E27 OF_QUEST_SCENE_FLAGS=3 on all seven intro quests: only offer / talk roles of non-fade scenes are flagged (trade, after, cancel, aetheryte, accept never)',
      not leak and all(on3[(q, TABLE[q]['scenes']['offer'], 'offer')] == 0x800 for q in SEVEN), (leak, hit))
os.environ['OF_QUEST_TALK_FLAGS'] = '0x2000'
check('E27 OF_QUEST_TALK_FLAGS=0x2000 switches the intro talk value to HIDE_HOTBAR', IT._flags(TABLE[66104], 3, 'talk') == 0x2000)
os.environ.pop('OF_QUEST_TALK_FLAGS'); os.environ.pop('OF_QUEST_SCENE_FLAGS')

# labelled test aid for the merchant: off = a cancelled trade credits nothing (checked per city above); on = it is counted and says so
os.environ['OF_QUEST_INTRO_TRADE_AID'] = '1'
w = World(completed=(66130,)); w.npc(66104, 'issuer')
played, log = w.npc(66104, 'merchant', ret=lambda s, h: [0, 0])
os.environ.pop('OF_QUEST_INTRO_TRADE_AID')
check('TEST AID OF_QUEST_INTRO_TRADE_AID=1 (default off): a trade scene that returned without a hand-over is counted as handed over, with a TEST AID note',
      played == [4, 5] and w.nib(66104, 'merchant') == 1 and any('TEST AID' in n for n in notes(log)), (played, notes(log)))

# a missing table with the switch on serves nothing (and does not raise)
real = IT.TABLE_PATH
IT.TABLE_PATH = os.path.join(HERE, 'no-such-intro-tour.json')
try:
    w = World(completed=(66130,))
    check('switch ON with a missing data file: nothing is lifted, 66104 is not offered, no exception',
          w.flow(182).plans.get(66104)['capabilities'] == ['attune'] and not F._available(w.plans, w.mirror, 66104) and w.plans.intro_quests == set())
finally:
    IT.TABLE_PATH = real
    IT._cache.pop(os.path.join(HERE, 'no-such-intro-tour.json'), None)
switch(False)

# ============================================================================================== 5. start line of both ends
line = IT.switch_line({'OF_QUEST_INTRO': '1', 'OF_OPENING': '1', 'OF_SCENES_NEW': '1', 'OF_QUEST_CUTSCENE_FLAGS': '0', 'OF_EVENTS': ''})
cs = open(os.path.join(ROOT, 'src', 'Reimagined.Runs', 'IntroTour.cs'), encoding='utf-8').read()
cs_names = re.findall(r'"(OF_[A-Z0-9_]+)"', re.search(r'Names = \[(.*?)\];', cs, re.S).group(1))
check('start line: "QUEST switches: NAME=value ..." with - for unset; the name list and order equal QuestSwitches.Names of the rules host',
      line == 'QUEST switches: OF_QUEST_INTRO=1 OF_OPENING=1 OF_SCENES_NEW=1 OF_QUEST_ALLOW_HANDOVER=- OF_QUEST_CUTSCENE_FLAGS=0 OF_QUEST_TEST_AID=- '
              'OF_QUEST_LOCK_INTERIM=- OF_QUEST_EXP_V0=- OF_NO_QUESTS=- OF_EVENTS=- '
              'OF_QUEST_VARS=- OF_QUEST_VARS_COMPLETE=- OF_QUEST_VARS_SEED=- OF_QUEST_VARS_ADVANCE=- OF_QUEST_VARS_RETALK=- '
              'OF_QB_PROMPT=- OF_QB_PROMPT_WIRE=-' and cs_names == list(IT.QUEST_SWITCHES)
      and '"QUEST switches: "' in cs, (line, cs_names))
zc = open(os.path.join(HERE, 'zone_c.py'), encoding='utf-8').read()
pg = open(os.path.join(ROOT, 'src', 'Reimagined.OriginalFront', 'Program.cs'), encoding='utf-8').read()
check('both ends print the line once at process start (zone_c.main after START; Program.Main before the Bridge), not per zone-in or per Bridge.Load',
      zc.count('switch_line()') == 1 and pg.count('QuestSwitches.Line()') == 1 and 'QuestSwitches.Line()' in pg[pg.index('public static int Main'):pg.index('public sealed record Args')])

# ============================================================================================== 6. next stations: static blockers
exp = jload('data', 'original-client', 'quests', 'quest-exp.json') if os.path.isfile(os.path.join(DATA, 'quests', 'quest-exp.json')) else None
items = {r['id']: r for r in jload('data', 'original-client', 'items', 'items.json')['rows']}
shops_doc = {s['shop']: s for s in jload('data', 'original-client', 'items', 'shops.json')['shops']}
slots = jload('data', 'original-client', 'items', 'items.json')['slotIndexNames']
st3 = {66131: (66104, 66105, 66106), 65564: (65621, 65659, 65660), 65998: (65644, 65645)}
check('stations 3 (66131 烏, 65564 格, 65998 利): level 4, no capability, prerequisite = any intro variant of the city; issuer = the intro quest\'s receiver',
      all(PLAYABLE[q]['level'] == 4 and not PLAYABLE[q]['capabilities'] and tuple(PLAYABLE[q]['requirements']['previous']) == p and PLAYABLE[q]['requirements']['previousJoin'] == 'any'
          and PLAYABLE[q]['issuer']['enpcBaseId'] == TABLE[p[0]]['receiver']['enpcBaseId'] for q, p in st3.items()),
      {q: (PLAYABLE[q]['level'], PLAYABLE[q]['capabilities'], PLAYABLE[q]['requirements']) for q in st3})
check('stations 4 (65737 格, 65999 利): level 4, no capability, previous = station 3, issuer = receiver; 66207 (烏 4) and 65643 / 65645 (利 1 / ACN 2) are not in playable.json',
      all(PLAYABLE[q]['level'] == 4 and not PLAYABLE[q]['capabilities'] and PLAYABLE[q]['requirements']['previous'] == [p] and PLAYABLE[q]['issuer']['enpcBaseId'] == PLAYABLE[q]['receiver']['enpcBaseId']
          for q, p in ((65737, 65564), (65999, 65998))) and not any(q in PLAYABLE for q in (66207, 65643, 65645)))
gear_check = {q: json.dumps(jload('data', 'story', 'scenes', '%d.json' % q)).count('checkEquippedItemLevel') for q in (65737, 65999, 66131, 65564, 65998)}
check('stations 4 carry a client-side equipped-item-level check in their Lua (checkEquippedItemLevel); stations 3 do not',
      gear_check[65737] > 0 and gear_check[65999] > 0 and not any(gear_check[q] for q in (66131, 65564, 65998)), gear_check)
FIVE = ('Head', 'Body', 'Hands', 'Legs', 'Feet')
cost = {}
for sid in (262227, 262292):
    best = {}
    for l in shops_doc[sid]['items']:
        r = items[l['item']]
        if r.get('ilvl', 0) >= 5 and r.get('cjc') == 1 and l['price'] > 0:
            for s in r['slots']:
                n = slots[s]
                if n in FIVE and l['price'] < best.get(n, (10 ** 9,))[0]:
                    best[n] = (l['price'], r['name'], r['ilvl'])
    cost[sid] = (sum(v[0] for v in best.values()), sorted(best))
gil_two = sum(PLAYABLE[q]['rewards']['gil'] for q in (66130, 66104))
check('station 4 gear: the armour shops next to the issuers (262227 @148, 262292 @134) sell an all-class item-level-5 piece for each of the five slots; '
      'cheapest set 588 gil each, against 210 gil of rewards after the first two main quests',
      all(c == (588, sorted(FIVE)) for c in cost.values()) and gil_two == 210 and shops_doc[262227]['sellers'][0]['sceneTerritories'][0]['territoryId'] == 148
      and shops_doc[262292]['sellers'][0]['sceneTerritories'][0]['territoryId'] == 134, (cost, gil_two))
# Both Limsa variants share the same journal across 128 -> 134. Model only the
# accept/complete acknowledgments. The client-side equipment condition is not replayed.
class FarmRules(Rules):
    def __init__(self):
        super().__init__()
        self.claims = []

    def answer(self, r):
        q = r['questId']
        if r['op'] == 'complete':
            self.claims.append((q, r['npc'], r['choice']))
        reply = super().answer(r)
        if r['op'] == 'accept' and reply['accepted']:
            self.active[q]['seq'] = 255
            reply['entry'] = self.entry(q)
        return reply


for prev, job in ((65644, 3), (65645, 26)):
    for modern in (False, True):
        # Legacy starts from a completed journal, never enabling the ACN intro trial.
        with patch.dict(os.environ, OF_QUEST_INTRO='1' if modern else '0'):
            farm = World(scenes_new=modern, level=4, completed=(65643, prev), acn=modern and job == 26)
        farm.mirror.job_id = job
        farm.rules = FarmRules()
        for q, t, base, report in ((65998, 128, 1000972, 2), (65999, 134, 1002626, 1)):
            tag = '%s/%s/new=%s' % (prev, q, modern)
            plays, log = farm.talk(t, npc_target(t, base), q)
            check(tag+' accept only', plays == [0] and farm.seq(q) == 255 and not farm.flow(t).open, (plays, notes(log)))
            target = npc_target(134, 1002626)
            size = len(PLAYABLE[q]['rewards']['optionalItems'])
            before = list(farm.rules.claims)
            for label, args in [('declined', [0]), ('missing choice', [1]), ('out of range', [1,size]),
                                ('extra field', [1,0,1]), ('unsigned sentinel', [1,0xffffffff])]:
                plays, log = farm.talk(134, target, q, lambda *_: args+[11,22])
                check(tag+' '+label+' leaves claim pending',
                      plays == [report] and farm.rules.claims == before and farm.seq(q) == 255
                      and not farm.flow(134).open, (plays, notes(log), farm.rules.claims))
            choice = 0 if job == 3 else size-1
            if modern:
                choice = PLAYABLE[q]['rewards']['optionalItems'][choice]['itemId']
            plays, log = farm.talk(134, target, q, lambda *_: [1,choice,11,22])
            check(tag+' explicit reward after retry', plays == [report] and q in farm.mirror.completed
                  and farm.rules.claims == before+[(q,1002626,choice)] and not farm.flow(134).open, (plays, notes(log)))
            again = farm.flow(134).on_scene_return(q, report, 0, [1,choice,11,22])
            check(tag+' duplicate return ignored', not again.rules and not again.packets)

for modern in (False,True):
    ladder = World(scenes_new=modern,level=10,completed=(66005,))
    ladder.rules = FarmRules()
    first, log = ladder.talk(128,npc_target(128,1000972),65933)
    check('65933 offered after city return', first==[0] and ladder.seq(65933)==255, notes(log))
    receiver = npc_target(134,1003239)
    for args in ([0],[1],[1,3317]):
        opened, log = ladder.talk(134,receiver,65933,lambda *_: args+[0,0])
        check('65933 retry after %s' % args, opened==[2] and not ladder.rules.claims and ladder.seq(65933)==255)
    opened, log = ladder.talk(134,receiver,65933,lambda *_:[1,3318,0,0])
    check('65933 cross-zone reward', opened==[2] and ladder.rules.claims==[(65933,1003239,3318)]
          and 65933 in ladder.mirror.completed and not ladder.flow(134).open)

# 66001: one shared counter, five distinct talk scenes, no dialogue choice.
def farmer_flow():
    w = World(level=5, completed=(66079,))
    w.mirror.apply_entry(dict(slot=2, quest=66001, seq=1, vars=[0]*6))
    return w.flow(134)


def farmer_talk(f, index):
    return f.on_talk(npc_target(134, 1002634+index), 66001)


f = farmer_flow()
with patch.object(f.scene_docs, 'interaction', return_value=None):
    missing = farmer_talk(f, 4)
    check('66001 missing mapping cannot fall back to the first farmer', not last_play(missing) and not f.open)
f = farmer_flow()
farmer_talk(f, 3)
bad = f.on_scene_return(66001,3,0,[1,0,0])
check('66001 unexpected dialogue reply gives no credit', not bad.rules and not f.open)
f = farmer_flow()
old = None
for n, index in enumerate((5,2,1,4,3),1):
    play = last_play(farmer_talk(f,index))
    check('66001 actor %d plays own scene' % index, play and play['scene']==index)
    op, = f.on_scene_return(66001,index,0,[11,22]).rules
    check('66001 actor %d request' % index, (op['op'],op['npc'],op['seq'])==('talk',1002634+index,1))
    row = dict(slot=2,quest=66001,seq=255 if n==5 else 1,vars=[n if n<5 else 0,0,0,0,0,0])
    reply = dict(type='quest-result',op='talk',questId=66001,ctx=op['ctx'],accepted=True,slot=2,entry=row)
    if old:
        stale = f.on_rules(old)
        check('66001 stale reply while waiting %d' % n, stale.ignored_reply and not stale.packets and 66001 in f.open)
    invalid = [dict(reply, slot=3), dict(reply, entry=dict(row, quest=66002)),
               dict(reply, entry=dict(row, vars=[0]*5)), dict(reply, accepted=False)]
    if n<5:
        invalid.append(dict(reply, entry=dict(row, seq=255)))
    rejected = [f.on_rules(x) for x in invalid]
    check('66001 actor %d invalid replies do not consume the request' % index,
          all(x.ignored_reply and not x.packets for x in rejected) and 66001 in f.open)
    done = f.on_rules(reply)
    check('66001 actor %d updates once' % index, done.finished==[66001] and f.mirror.active[66001]['seq']==row['seq'])
    if n==1:
        old = reply
late = f.on_rules(old)
check('66001 late credit cannot reopen report', late.ignored_reply and f.mirror.active[66001]['seq']==255)
report = last_play(f.on_talk(npc_target(134,1002626),66001))
check('66001 report scene', report and report['scene']==6)

print('STATION NOTES (static; level / gil after the intro quest are MEASURED in the rules by the OriginalFront self-test: level 3, gil 210):')
for q in (66131, 65564, 65998, 65737, 65999):
    p = PLAYABLE[q]
    print('  %d %s: level %d, previous %s (%s), caps %s, issuer %s @%d -> receiver %s @%d, reward gil %d expFactor %d' % (
        q, p['name'], p['level'], p['requirements']['previous'], p['requirements']['previousJoin'], p['capabilities'], p['issuer']['name'], p['issuer']['territoryId'],
        p['receiver']['name'], p['receiver']['territoryId'], p['rewards']['gil'], p['rewards']['expFactor']))

print('INTRO TOUR FRONT CHECKS %d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
