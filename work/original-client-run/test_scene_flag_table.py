"""E26-cutflags part A engineering checks: per-(quest, scene) EventPlay flag table (switch OF_QUEST_SCENE_FLAGS, default off).
No sockets, no client, no rules host. Run: python -B test_scene_flag_table.py (the suite runner does).
Nothing here proves client behaviour: every table value is INFERRED (3.3 reference scripts); work/e26/live/cutflags.md lists what
the owner has to look at.

Covered: the switch parsing; off = byte-identical to the module being absent for every interaction a SceneRun can play (packets,
notes, rules) and the data file is not even opened; mode 1 / mode 2 values through EventFlow._scene_begin; rows never applied
(unreachable, literal / composite, conflict); precedence over OF_QUEST_CUTSCENE_FLAGS; coverage of every cutscene scene of
playable.json with reachable / unreachable counts; a missing or corrupt file; the data file is what its builder writes."""
import copy
import itertools
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
DATA = os.path.join(ROOT, 'data', 'original-client')
for k in ('OF_QUEST_SCENE_FLAGS', 'OF_QUEST_CUTSCENE_FLAGS', 'OF_QUEST_INTRO', 'OF_QUEST_INTRO_FADE_FLAGS', 'OF_QUEST_ALLOW_HANDOVER',
          'OF_SCENES_NEW', 'OF_OPENING', 'OF_OPENING_EXIT', 'OF_QUEST_TRIAL', 'OF_SCENE_PROBE'):
    os.environ.pop(k, None)

import event_flow as F            # noqa: E402
import event_packets as ep        # noqa: E402
import scene_flow as SF           # noqa: E402
import scene_flag_table as T      # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def switch(v):
    if v is None:
        os.environ.pop(T.SWITCH, None)
    else:
        os.environ[T.SWITCH] = str(v)


def global_flag(v):
    if v is None:
        os.environ.pop('OF_QUEST_CUTSCENE_FLAGS', None)
    else:
        os.environ['OF_QUEST_CUTSCENE_FLAGS'] = v


with open(os.path.join(DATA, 'quests', 'playable.json'), encoding='utf-8') as f:
    PLAYABLE = {q['questId']: q for q in json.load(f)['quests']}
with open(T.TABLE_PATH, encoding='utf-8') as f:
    DOC = json.load(f)
ROWS = {(r['quest'], r['scene']): r for r in DOC['rows']}
DOCS = SF.SceneDocs(os.path.join(DATA, 'quests', 'scenes'))


def begin(qid, it, scene=None, base=1):
    """EventFlow._scene_begin over interaction `it` (play plan forced to `scene` when given), as test_codex_cutscene.py builds it."""
    it = copy.deepcopy(it)
    if scene is not None:
        it['playPlan'] = [dict(scene=scene, playAfter=None, when=None)]
    f = F.EventFlow.__new__(F.EventFlow)
    f.open = {}
    f._ctx = itertools.count(1)
    s = F.Session('Quest', qid, 0x41000001, quest=qid, base=base)
    f.open[s.handler] = s
    step = F.Step()
    f._scene_begin(s, step, it, 'talk')
    return step


def play_flags(qid, it, scene):
    step = begin(qid, it, scene)
    pl = [p for n, _, p in step.packets if n == 'EventPlay']
    return ep.decode_event_play(pl[0])['flags'] if pl else None


def interaction_with(qid, scene):
    doc = DOCS.get(qid)
    return next(it for it in doc['interactions'] if any(sd['scene'] == scene for sd in it['scenes']))


def step_key(step):
    return ([(n, o, bytes(p)) for n, o, p in step.packets], list(step.notes), list(step.rules), list(step.finished))


# ============================================================================================== 1. switch parsing, no side effects
check('import reads nothing: the table cache is empty', T._cache == {})
check('switch parsing: unset, 0, empty, text, 0x1 are off; 1 through 4 are the modes (never raises)',
      [T.mode({}), T.mode({T.SWITCH: '0'}), T.mode({T.SWITCH: ''}), T.mode({T.SWITCH: '4'}), T.mode({T.SWITCH: 'on'}), T.mode({T.SWITCH: '0x1'}),
       T.mode({T.SWITCH: '1'}), T.mode({T.SWITCH: ' 2 '}), T.mode({T.SWITCH: '3'})] == [0, 0, 0, 4, 0, 0, 1, 2, 3])

# ============================================================================================== 2. off = module absent, byte for byte
ALL = []        # (quest, interaction) of every interaction a SceneRun can play today (the front's own rule), plus every cutscene interaction
for qid, q in sorted(PLAYABLE.items()):
    doc = DOCS.get(qid)
    if not doc:
        continue
    seen = set()
    for st in q['steps']:
        for n in st.get('targetEnpc', []):
            it = F.scene_interaction(DOCS, qid, st, n['enpcBaseId'])
            if it is not None and id(it) not in seen:
                seen.add(id(it))
                ALL.append((qid, it))
    for it in doc['interactions']:
        if any(sd['isCutscene'] for sd in it['scenes']) and id(it) not in seen:
            seen.add(id(it))
            ALL.append((qid, it))
CUT = [(qid, it, sd) for qid, q in sorted(PLAYABLE.items()) if DOCS.get(qid) for it in DOCS.get(qid)['interactions'] for sd in it['scenes'] if sd['isCutscene']]
CUT_KEYS = sorted({(qid, sd['scene']) for qid, _, sd in CUT})

switch(None)
check('off: for_interaction is None for all %d interactions and the data file was never opened' % len(ALL),
      all(T.for_interaction(qid, it) is None for qid, it in ALL) and T._cache == {})
for gf in (None, '0xC01'):
    global_flag(gf)
    with_module = [step_key(begin(qid, it)) for qid, it in ALL]
    saved, F.sft = F.sft, None
    try:
        without = [step_key(begin(qid, it)) for qid, it in ALL]
    finally:
        F.sft = saved
    check('off (OF_QUEST_CUTSCENE_FLAGS %s): %d _scene_begin steps are identical with the module present and with event_flow.sft = None (packets, notes, rules, finished)'
          % (gf or 'unset', len(ALL)), with_module == without and len(ALL) > 100, len(ALL))
    want = F.cutscene_flags()
    bad = []
    for qid, it, sd in CUT:
        step = begin(qid, it, sd['scene'])
        got = [bytes(p) for n, _, p in step.packets if n == 'EventPlay']
        if got != [bytes(ep.event_play(0x41000001, qid, sd['scene'], [], want)[1])]:
            bad.append((qid, sd['scene']))
    check('off (OF_QUEST_CUTSCENE_FLAGS %s): the EventPlay of each of the %d cutscene scenes equals event_play(..., flags=cutscene_flags()=%#x)'
          % (gf or 'unset', len(CUT_KEYS), want), not bad and len(CUT_KEYS) == len(CUT), bad)
global_flag(None)
check('off: still nothing read from the data file after the walks', T._cache == {})
for junk in ('0', '5', 'yes'):
    switch(junk)
    check('switch value %r is off: no table flags and no file read' % junk, all(T.for_interaction(q, it) is None for q, it in ALL[:40]) and T._cache == {})

# ============================================================================================== 3. mode 1
switch(1)
it255 = DOCS.interaction(66130, 255)
it0 = DOCS.interaction(66130, 0)
check('mode 1: 66130 scene 4 (cutscene 188, seq 255 report, reachable) is sent with 0xC02', play_flags(66130, it255, 4) == 0xC02, play_flags(66130, it255, 4))
check('mode 1: 66130 scene 1 (plain talk scene, class other) still sends 0', play_flags(66130, it0, 1) == 0, play_flags(66130, it0, 1))
check('mode 1: 66130 scene 5 (reward, no row) sends 0', (66130, 5) not in ROWS and play_flags(66130, it255, 5) == 0)
step = begin(66130, it255)
check('mode 1: the real 66130 report interaction notes the table flags once and plays its first scene with them',
      sum(1 for n in step.notes if n.startswith('sceneflags: quest 66130')) == 1
      and ep.decode_event_play(next(p for n, _, p in step.packets if n == 'EventPlay'))['flags'] == ROWS[(66130, it255['playPlan'][0]['scene'])]['value'],
      step.notes)
plain = next((qid, it) for qid, it in ALL if not any((qid, sd['scene']) in ROWS for sd in it['scenes']) and it['playPlan'])
step = begin(*plain)
check('mode 1: a talk interaction of a quest with no row (%d) sends 0 and carries no sceneflags note' % plain[0],
      ep.decode_event_play(next(p for n, _, p in step.packets if n == 'EventPlay'))['flags'] == 0 and not any(n.startswith('sceneflags') for n in step.notes))
it65575 = interaction_with(65575, 4)
r65575 = ROWS[(65575, 4)]
check('mode 1: 65575 scene 4 has the reference value 0x2C02 but is NOT reachable (EObj-triggered), so the row is not applied (hand-built run sends 0)',
      r65575['value'] == 0x2C02 and r65575['reachable'] is False and T.for_interaction(65575, it65575) is None and play_flags(65575, it65575, 4) == 0)
m1 = [r for r in DOC['rows'] if T.applies(r, 1)]
m2 = [r for r in DOC['rows'] if T.applies(r, 2)]
check('mode 1 applies only class cutscene rows (%d), each reachable' % len(m1),
      m1 and all(r['class'] == 'cutscene' and r['reachable'] for r in m1) and len(m1) == DOC['counts']['appliedMode1'])
bad = []
for r in m1:
    it = next(it for qid, it in ALL if qid == r['quest'] and any(sd['scene'] == r['scene'] for sd in it['scenes']))
    if play_flags(r['quest'], it, r['scene']) != r['value']:
        bad.append((r['quest'], r['scene']))
check('mode 1: every applied row reaches the wire with its value through _scene_begin (%d rows)' % len(m1), not bad, bad)

# ============================================================================================== 4. mode 2
switch(2)
check('mode 2: 66130 scene 1 is sent with 0x80C02 (FADE_OUT|CONDITION_CUTSCENE|HIDE_UI|DISABLE_SKIP)', play_flags(66130, it0, 1) == 0x80C02, play_flags(66130, it0, 1))
check('mode 2: 66130 scene 4 keeps 0xC02 and scene 0 (offer, no row) keeps 0', play_flags(66130, it255, 4) == 0xC02 and play_flags(66130, it0, 0) == 0)
check('mode 2 applies the mode 1 rows plus class other rows of source ref-sapphire-3.3 (%d rows)' % len(m2),
      len(m2) == DOC['counts']['appliedMode2'] and all(r in m2 for r in m1)
      and all(r['class'] == 'other' and r['source'] == 'ref-sapphire-3.3' and r['reachable'] for r in m2 if r not in m1) and len(m2) > len(m1))
rewards = sorted((r['quest'], r['scene']) for r in m2 if r['role'] == 'reward')
print('INFO mode 2 puts CONDITION_CUTSCENE|HIDE_UI on %d reward scenes (OPEN: does the reward window still show?): %s' % (len(rewards), rewards))

# ============================================================================================== 5. what may be applied
bits = DOC['flagBits']
single = 0
for v in bits.values():
    single |= v
check('flagBits are %d distinct single bits and agree with event_packets.SCENE_FLAGS on its %d names' % (len(bits), len(ep.SCENE_FLAGS)),
      all(v > 0 and v & (v - 1) == 0 for v in bits.values()) and len(set(bits.values())) == len(bits)
      and all(bits.get(k) == v for k, v in ep.SCENE_FLAGS.items()))
check('every applied value is a union of measured single bits and equals the union of its names',
      all(r['value'] & ~single == 0 and r['value'] == sum(bits[n] for n in r['names']) for r in m2))
never = [r for r in DOC['rows'] if r['source'] in ('ref-literal-or-composite', 'ref-conflict')]
check('rows of source ref-literal-or-composite / ref-conflict (%d) carry no value and are applied in no mode' % len(never),
      never and all(r['value'] is None and not T.applies(r, 2) for r in never))
check('every row is labelled INFERRED and unreachable rows are applied in no mode',
      all(r['label'] == 'INFERRED' for r in DOC['rows']) and not any(T.applies(r, 2) for r in DOC['rows'] if not r['reachable']))

# ============================================================================================== 6. coverage and counts
missing = [k for k in CUT_KEYS if k not in ROWS or ROWS[k]['class'] != 'cutscene']
check('coverage: every isCutscene scene of every playable.json quest has a class cutscene row (%d scenes)' % len(CUT_KEYS), not missing, missing)
cut_rows = [r for r in DOC['rows'] if r['class'] == 'cutscene']
reach = [r for r in cut_rows if r['reachable']]
unreach = sorted((r['quest'], r['scene']) for r in cut_rows if not r['reachable'])
cap = {qid for qid, q in PLAYABLE.items() if 'cutscene' in (q.get('capabilities') or [])}
cut_quests = {k[0] for k in CUT_KEYS}
c = DOC['counts']
check('counts from the data: %d cutscene scenes in %d quests, %d reachable by a SceneRun, %d not (%s); the file\'s counts block agrees'
      % (len(cut_rows), len(cut_quests), len(reach), len(unreach), unreach),
      (c['cutsceneRows'], c['cutsceneQuests'], c['cutsceneReachable']) == (len(cut_rows), len(cut_quests), len(reach)) and len(cut_rows) == len(CUT_KEYS))
SPEC = dict(rows=36, quests=30, reachable=29, capability=29)      # the critique's static recount (work/e26/specs/cutscene-flags-arrival.md)
now = dict(rows=len(cut_rows), quests=len(cut_quests), reachable=len(reach), capability=len(cap))
print('%s counts vs the spec critique %s: now %s' % ('INFO same' if now == SPEC else 'MISMATCH (data moved since the critique, not a failure)', SPEC, now))
print('INFO quests with a cutscene scene but no `cutscene` capability: %s; capability without a cutscene scene: %s' % (sorted(cut_quests - cap), sorted(cap - cut_quests)))
check('reachable is what the front rule gives now: each reachable cutscene row is in the play plan of a scene_interaction result',
      all(any(qid == r['quest'] and any(e['scene'] == r['scene'] for e in it['playPlan']) for qid, it in ALL[:]) for r in reach))

# ============================================================================================== 7. missing / corrupt file
switch(1)
tmp = tempfile.mkdtemp(prefix='sceneflags-')
bad_json = os.path.join(tmp, 'corrupt.json')
with open(bad_json, 'w', encoding='utf-8') as f:
    f.write('{"rows": [{"quest": "x"')
no_rows = os.path.join(tmp, 'norows.json')
with open(no_rows, 'w', encoding='utf-8') as f:
    f.write('{"schema": 1}')
check('a missing, corrupt or row-less data file gives None and does not raise',
      T.for_interaction(66130, it255, path=os.path.join(tmp, 'absent.json')) is None and T.for_interaction(66130, it255, path=bad_json) is None
      and T.for_interaction(66130, it255, path=no_rows) is None)
check('a malformed interaction gives None and does not raise', T.for_interaction(66130, {'scenes': [{}]}) is None and T.for_interaction('x', it255) is None)

# ============================================================================================== 8. precedence over OF_QUEST_CUTSCENE_FLAGS
global_flag('0xC01')
switch(1)
check('both switches: an applied table row wins (66130 scene 4 sends 0xC02, not 0xC01)', play_flags(66130, it255, 4) == 0xC02)
check('both switches: a cutscene scene whose row is not applied (65575 scene 4) falls back to OF_QUEST_CUTSCENE_FLAGS (0xC01)', play_flags(65575, it65575, 4) == 0xC01)
switch(None)
check('OF_QUEST_CUTSCENE_FLAGS=0xC01 with the new switch off still sends 0xC01 on 66130 scene 4', play_flags(66130, it255, 4) == 0xC01)
global_flag('1')
try:
    F.cutscene_flags()
    ok = False
except ValueError:
    ok = True
check('the whitelist of cutscene_flags() is unchanged (1 is rejected)', ok)
global_flag(None)

# ============================================================================================== 9. builder, existing check, describe
PY = sys.executable
env = dict(os.environ, PYTHONIOENCODING='utf-8')
r = subprocess.run([PY, '-B', os.path.join(ROOT, 'tools', 'original-client', 'quests', 'build_scene_flags.py'), '--check'], capture_output=True, text=True, env=env, cwd=ROOT)
check('data/original-client/quests/scene-flags.json is what its builder writes (--check)', r.returncode == 0, r.stdout + r.stderr)
r = subprocess.run([PY, '-B', os.path.join(HERE, 'test_codex_cutscene.py')], capture_output=True, text=True, env=dict(env, OF_OPENING='1', OF_OPENING_EXIT='1'), cwd=HERE)
check('the existing test_codex_cutscene.py passes with this module present (new switch unset; the opening switches set)', r.returncode == 0 and '12/12' in r.stdout, r.stdout + r.stderr)
switch(2)
line = T.describe()
check('describe() names the switch, the mode and the applied row count', 'OF_QUEST_SCENE_FLAGS=2' in line and ('applies %d of %d' % (len(m2), len(DOC['rows']))) in line, line)
switch(None)

# ============================================================================================== 10. E27 mode 3: talk stage (HIDE_UI on plain dialogue)
os.environ.pop(T.TALK_SWITCH, None)
ALLDOCS = []
for fn in sorted(os.listdir(os.path.join(DATA, 'quests', 'scenes'))):
    if fn.endswith('.json') and fn[:-5].isdigit():
        with open(os.path.join(DATA, 'quests', 'scenes', fn), encoding='utf-8') as f:
            d = json.load(f)
        for it in d.get('interactions', []):
            ALLDOCS.append((int(d['questId']), it))
NSCENES = len({(q, sd['scene']) for q, it in ALLDOCS for sd in it['scenes']})


def old_for(qid, it, m):
    """for_interaction as it was before E27 (mode 1 / 2 only), re-stated from the pre-E27 source."""
    out = {}
    for sd in it.get('scenes', []):
        r = ROWS.get((qid, int(sd['scene'])))
        if r is None or not r.get('reachable') or not isinstance(r.get('value'), int) or isinstance(r.get('value'), bool):
            continue
        if r.get('source') not in T.APPLIED_SOURCES:
            continue
        if r.get('class') == 'cutscene' or (m >= 2 and r.get('class') == 'other' and r.get('source') == 'ref-sapphire-3.3'):
            out[int(sd['scene'])] = int(r['value'])
    return out or None


for m in (1, 2):
    switch(m)
    diff = [(q, it['sequence']) for q, it in ALLDOCS if T.for_interaction(q, it) != old_for(q, it, m)]
    check('mode %d is unchanged by E27: for_interaction equals the pre-E27 rule on all %d interactions (%d distinct scenes of %d quest docs)'
          % (m, len(ALLDOCS), NSCENES, len({q for q, _ in ALLDOCS})), not diff and NSCENES > 5000, diff[:5])
switch(3)
m3 = [r for r in DOC['rows'] if T.applies(r, 3)]
check('mode 3 applies exactly the mode 1 rows (class cutscene); no class other row (several are reward scenes)', m3 == m1, len(m3))
talk, cut_kept, bad, roles = [], [], [], {}
for q, it in ALLDOCS:
    got = T.for_interaction(q, it) or {}
    base = old_for(q, it, 1) or {}
    for sd in it['scenes']:
        sc = int(sd['scene'])
        if sc in base:
            cut_kept.append(got.get(sc) == base[sc])
        elif sc in got:
            talk.append((q, sc))
            roles[sd['role']] = roles.get(sd['role'], 0) + 1
            if got[sc] != T.HIDE_UI or not T.talk_scene(sd):
                bad.append((q, sc, got[sc]))
excl = [(q, sd['scene'], sd['role']) for q, it in ALLDOCS for sd in it['scenes'] if (T.for_interaction(q, it) or {}).get(int(sd['scene'])) == T.HIDE_UI
        and (sd['role'] in ('reward', 'item-hand-over', 'quest-battle-prompt', 'empty-handler', 'cutscene', 'system-message', 'fade-transition', 'other')
             or sd.get('reward') or sd.get('handsOverItems') or sd.get('startsQuestBattle') or sd.get('isCutscene') or sd.get('hasFade')
             or sd.get('fadeOutWithoutFadeIn') or sd.get('empty'))]
print('INFO mode 3 talk rule: %d scene slots get %#x, by role %s' % (len(talk), T.HIDE_UI, dict(sorted(roles.items()))))
check('mode 3: the mode-1 row values are kept on every row scene (%d) and every talk-rule scene (%d) carries 0x800 and passes talk_scene()' % (len(cut_kept), len(talk)),
      all(cut_kept) and cut_kept and talk and not bad and set(roles) <= set(T.TALK_ROLES), bad[:5])
check('mode 3 never flags a reward window, NpcTrade, quest-battle prompt, empty handler, cutscene, fade or system scene', not excl, excl[:5])
check('mode 3 through _scene_begin: 66130 offer scene 0 -> 0x800; scene 1 (hasFade, mode-2 row 0x80C02) -> 0; cutscene scene 4 -> 0xC02; reward scene 5 -> 0',
      [play_flags(66130, it0, 0), play_flags(66130, it0, 1), play_flags(66130, it255, 4), play_flags(66130, it255, 5)] == [0x800, 0, 0xC02, 0],
      [play_flags(66130, it0, 0), play_flags(66130, it0, 1), play_flags(66130, it255, 4), play_flags(66130, it255, 5)])
step = begin(66130, it0, 0)
check('mode 3: the sceneflags note is written for the talk scene', any(n.startswith('sceneflags: quest 66130 table flags {0: \'0x800\', 2: \'0x800\'}') for n in step.notes), step.notes)
os.environ[T.TALK_SWITCH] = '0x2000'
check('mode 3 with OF_QUEST_TALK_FLAGS=0x2000: the talk scene sends HIDE_HOTBAR, the cutscene row is unchanged',
      play_flags(66130, it0, 0) == 0x2000 and play_flags(66130, it255, 4) == 0xC02)
vals = []
for v in ('0xC02', '0x400', 'abc', '2048', ' 0x800 '):
    os.environ[T.TALK_SWITCH] = v
    vals.append((T.talk_value()[0], T.talk_value()[1] is None))
check('OF_QUEST_TALK_FLAGS: only 0x800 / 0x2000 are taken; 0xC02, 0x400 (CONDITION_CUTSCENE), text fall back to 0x800 with a note',
      vals == [(0x800, False), (0x800, False), (0x800, False), (0x800, True), (0x800, True)], vals)
os.environ.pop(T.TALK_SWITCH, None)
check('talk values are single exe bits of flagBits (HIDE_UI, HIDE_HOTBAR)', T.TALK_VALUES == (bits['HIDE_UI'], bits['HIDE_HOTBAR']))
line = T.describe()
check('describe() in mode 3 names the talk rule and its value', 'OF_QUEST_SCENE_FLAGS=3' in line and 'talk rule OF_QUEST_TALK_FLAGS=0x800' in line, line)
check('talk_flag_intro: offer / talk roles only, fade scenes and scenes missing from the doc excluded',
      [T.talk_flag_intro(66104, 0, 'offer', [2, 5, 8, 50]), T.talk_flag_intro(66104, 3, 'talk', [2, 5, 8, 50]), T.talk_flag_intro(66104, 50, 'accept', [2, 5, 8, 50]),
       T.talk_flag_intro(66104, 3, 'talk', [3]), T.talk_flag_intro(66104, 4, 'trade', []), T.talk_flag_intro(66104, 77, 'talk', []),
       T.talk_flag_intro(66104, 8, 'talk', [])] == [0x800, 0x800, None, None, None, None, None])
switch(2)
check('talk_flag_intro is None outside mode 3', T.talk_flag_intro(66104, 0, 'offer', []) is None)
switch(None)

with open(os.path.join(ROOT, 'data/original-client/quests/trial/scenes/65643.json'), encoding='utf-8') as fp:
    limsa = next(it for it in json.load(fp)['interactions'] if it['sequence'] == 255 and it['headScene'] == 11)
os.environ.pop(T.DEFAULT_SWITCH, None)
switch(3)
check('legacy report has no cutscene flag', not (T.for_interaction(65643, limsa) or {}).get(11))
switch(4)
notes = []
check('Limsa report hides HUD for 202 only, reward 12 unaffected', T.for_interaction(65643, limsa, notes=notes) == {11: 0xc02}
      and 'runtime cutscene default' in notes[0] and 'OF_QUEST_SCENE_FLAGS=4' in T.describe(), notes)
check('65643 SceneRun cutscene and reward flags', [play_flags(65643, limsa, i) for i in (11, 12)] == [0xc02, 0])
check('intro keeps measured talk handling', T.talk_flag_intro(66104, 0, 'offer', []) == 0x800)
for raw, want in [('0', 0), ('0xc01', 0xc01), ('0x2c02', 0x2c02), ('invalid', 0xc02)]:
    os.environ[T.DEFAULT_SWITCH] = raw
    check('cinematic override ' + raw, T.for_interaction(65643, limsa) == {11: want})
os.environ.pop(T.DEFAULT_SWITCH, None)
for key in ('reward', 'empty', 'handsOverItems', 'startsQuestBattle', 'promptEvidence', 'fadeOutWithoutFadeIn'):
    check('protected ' + key, T.for_interaction(65643, {'scenes':[{'scene':11, 'isCutscene':True, key:True}]}) is None)
switch(None)

print('SCENE FLAG TABLE CHECKS %d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
