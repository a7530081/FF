"""E27 lane msq-c engineering checks (no client, no server, no listener; writes only to a private temp dir that it deletes).

Run:  python -I -B -X utf8 tools/quest-e27c/test_e27c.py
  1. the builder reproduces the committed files of data/original-client/quests/e27-c byte for byte
  2. check_e27c passes on them (TC sheets + decoded scripts), and fails on each of six planted mistakes
  3. inert until merged: playable.json does not list the quests, so the front's QuestPlans never offers them
  4. merged copy (temp dir only): the front's QuestPlans(scenes_new) + SceneDocs offer each quest once its predecessor is completed and
     a SceneRun plays every rebound interaction in order (head scene, chained scene after any return, reward on [1])
ENGINEERING CHECK ONLY: says nothing about what the original client does.
"""
import copy
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('E27C_ROOT') or os.path.abspath(os.path.join(HERE, '..', '..'))
QDIR = os.path.join(ROOT, 'data', 'original-client', 'quests')
E27C = os.environ.get('E27C_DIR') or os.path.join(QDIR, 'e27-c')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'work', 'original-client-run'))
import build_e27c as B   # noqa: E402
import check_e27c as K   # noqa: E402

PASS, FAIL = [], []


def check(name, ok, detail=''):
    (PASS if ok else FAIL).append(name)
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  ' + str(detail)[:400]))
    return ok


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def rbytes(p):
    with open(p, 'rb') as f:
        return f.read().replace(b'\r\n', b'\n')     # git core.autocrlf may check the files out with CRLF


TMP = tempfile.mkdtemp(prefix='e27c-')
try:
    # ---------------------------------------------------------------- 1. reproducible
    out = os.path.join(TMP, 'built')
    B.build(out)
    names = sorted(f for f in os.listdir(E27C) if f.endswith('.json')) + sorted('scenes/' + f for f in os.listdir(os.path.join(E27C, 'scenes')))
    rebuilt = sorted(f for f in os.listdir(out) if f.endswith('.json')) + sorted('scenes/' + f for f in os.listdir(os.path.join(out, 'scenes')))
    check('builder output has the same file list as e27-c (%d files)' % len(names), names == rebuilt, (names, rebuilt))
    check('builder reproduces every e27-c file byte for byte (line ends normalised)', all(rbytes(os.path.join(E27C, n)) == rbytes(os.path.join(out, n)) for n in names))
    reg = jload(os.path.join(E27C, 'register.json'))
    ids = [r['questId'] for r in reg['quests']]
    check('register.json lists 3 quests, disabled (enabled=false, registered=false)', ids == [66426, 66058, 65614] and not reg['enabled'] and not reg['registered'], ids)

    # ---------------------------------------------------------------- 2. checker, positive and negative
    QS, EN, LV = K.sheets()
    keys = set()
    for qid in ids:
        keys |= {K.first_speaker(sc) for sc in jload(os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % qid))['scenes']} - {None}
    SPK = K.speaker_names(keys)
    SR = K.sapphire()
    MS = SR.load_methods()
    SAP = {q: SR.parse_quest(MS[q]) for q in ids if q in MS}
    check('SapphireServer reference scripts exist for 66426 and 66058 only', sorted(SAP) == [66058, 66426], sorted(SAP))
    errs, notes = K.check(E27C, QS, EN, LV, SPK, SAP)
    check('check_e27c: 0 failures on e27-c', not errs, errs)

    def planted(label, mutate, want='', level=None):
        d = os.path.join(TMP, 'm-%d' % len(PASS + FAIL))
        shutil.copytree(E27C, d)
        mutate(d)
        e, _ = K.check(d, QS, EN, level or LV, SPK, SAP)
        check('check_e27c rejects: ' + label, any(want in x for x in e), e or 'no failure reported')

    def edit(d, rel, fn):
        p = os.path.join(d, rel)
        o = jload(p)
        fn(o)
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(o, f, ensure_ascii=False)

    def step(o, seq):
        return next(s for s in o['steps'] if s['seq'] == seq)

    planted('quest name not verbatim', lambda d: edit(d, '66426.json', lambda o: o.__setitem__('name', o['name'] + '_')), 'Quest.Name')
    planted('NPC name not verbatim', lambda d: edit(d, '66058.json', lambda o: step(o, 1)['targetEnpc'][0].__setitem__('name', '巴薩羅')), 'ENpcResident')
    planted('placement moved off its Level row', lambda d: edit(d, '65614.json', lambda o: o['receiver']['position'].__setitem__(0, 0.0)), 'Level row')
    planted('scene id absent from the decoded script', lambda d: edit(d, '66426.json', lambda o: step(o, 1)['interactions'][0]['playPlan'][1].__setitem__('scene', 99)), 'not in the decoded script')

    def wrong_head(d):      # bind 弗朗塞爾 to 奧爾什方's greeting scene 5 in both files: speaker HAURCHEFANT != 弗朗塞爾
        def q(o):
            it = step(o, 1)['interactions'][0]
            it['headScene'] = 5
            it['playPlan'] = [{'scene': 5, 'playAfter': None, 'when': None}]
        def m(o):
            it = next(i for i in o['interactions'] if i['sequence'] == 1)
            it['headScene'] = 5
            it['playPlan'] = [{'scene': 5, 'playAfter': None, 'when': None}]
            it['scenes'] = [s for s in next(i for i in o['interactions'] if i['sequence'] == 255)['scenes'] if s['scene'] == 5]
        edit(d, '66426.json', q)
        edit(d, 'scenes/66426.json', m)
    planted('join head scene spoken by another actor', wrong_head, 'resolves to')

    def short_report(d):    # report of 66426 bound to the reward scene 6 alone: structure passes, the reference trigger (scene 5) does not
        def q(o):
            it = step(o, 255)['interactions'][0]
            it['headScene'] = 6
            it['playPlan'] = [{'scene': 6, 'playAfter': None, 'when': None}]
        def m(o):
            it = next(i for i in o['interactions'] if i['sequence'] == 255)
            it['headScene'] = 6
            it['playPlan'] = [{'scene': 6, 'playAfter': None, 'when': None}]
            it['scenes'] = [s for s in it['scenes'] if s['scene'] == 6]
            o['unusedScenes'].append({'scene': 5, 'role': 'talk'})
        edit(d, '66426.json', q)
        edit(d, 'scenes/66426.json', m)
    planted('rebound head differs from the SapphireServer trigger', short_report, 'SapphireServer onTalk')
    planted('step scenes[] id absent from the decoded script', lambda d: edit(d, '65614.json', lambda o: step(o, 3)['scenes'][0].__setitem__('scene', 98)), 'step scene 98')
    planted('idle actor without a Level placement', lambda d: None, 'no Level row',
            level={k: v for k, v in LV.items() if v['Object'] != 1010011})
    planted('closed capability (emote)', lambda d: edit(d, '65614.json', lambda o: o['capabilities'].append('emote')), 'not all served')
    planted('previous quest not the route predecessor', lambda d: edit(d, '66058.json', lambda o: o['requirements'].__setitem__('previous', [66056])), 'PreviousQuest')

    # ---------------------------------------------------------------- 3. inert until merged
    import event_flow as F   # noqa: E402
    import scene_flow as SF  # noqa: E402
    base = F.QuestPlans.load(os.path.join(QDIR, 'playable.json'), scenes_new=True)
    check('inert: none of the 3 is in playable.json (QuestPlans has no plan for them)', all(base.get(q) is None for q in ids))

    # ---------------------------------------------------------------- 4. merged copy in a temp dir
    mq = os.path.join(TMP, 'quests')
    os.makedirs(os.path.join(mq, 'scenes'))
    pl = jload(os.path.join(QDIR, 'playable.json'))
    for qid in ids:
        o = jload(os.path.join(E27C, '%d.json' % qid))
        o['sceneMapFile'] = 'scenes/%d.json' % qid
        pl['quests'].append(o)
        shutil.copy(os.path.join(E27C, 'scenes', '%d.json' % qid), os.path.join(mq, 'scenes', '%d.json' % qid))
    with open(os.path.join(mq, 'playable.json'), 'w', encoding='utf-8') as f:
        json.dump(pl, f, ensure_ascii=False)
    plans = F.QuestPlans(jload(os.path.join(mq, 'playable.json')), scenes_new=True, legacy=None)
    docs = SF.SceneDocs(os.path.join(mq, 'scenes'))
    plans.scene_docs = docs
    for qid in ids:
        q = plans.get(qid)
        mir = F.QuestMirror()
        mir.level = q['level']
        check('%d: not offered before its predecessor %s is completed' % (qid, q['requirements']['previous']), not F._available(plans, mir, qid))
        mir.completed = set(q['requirements']['previous'])
        check('%d: offered once the predecessor is completed (level %d, capabilities %s)' % (qid, q['level'], q['capabilities']), F._available(plans, mir, qid))
        mir.level = q['level'] - 1
        check('%d: not offered below its level' % qid, not F._available(plans, mir, qid))
        check('%d: every step has a playable scene interaction (no scenesBlocked left)' % qid,
              all(not st.get('scenesBlocked') or F.scene_interaction(docs, qid, st) is not None for st in q['steps']))
        for ch in q['e27c']['changes']:
            if ch['action'] != 'rebound':
                continue
            st = plans.step(qid, ch['seq'])
            it = F.scene_interaction(docs, qid, st, base=ch['actorId'])
            want = ch['after']['scenes']
            if not check('%d seq %d %s: the front picks the rebound interaction %s' % (qid, ch['seq'], ch['actorName'], want),
                         it is not None and [p['scene'] for p in it['playPlan']] == want, it and it['playPlan']):
                continue
            run = SF.SceneRun(qid, it, 0x10000 | qid, 0x1000000 | ch['actorId'], npc=ch['actorId'])
            s = run.start()
            played = [run.cur]
            rules = []
            for _ in range(len(want) + 1):
                if run.done:
                    break
                sd = run.by_scene[run.cur]
                ret = [1, 0] if sd['role'] in ('reward', 'offer') else []
                s = run.on_return(run.cur, ret)
                rules += [m.get('op') for m in s.rules]
                if not run.done:
                    played.append(run.cur)
            ops = ['complete'] if ch['seq'] == 255 else []
            check('%d seq %d: SceneRun plays %s then finishes (rules ops %s)' % (qid, ch['seq'], want, ops), played == want and run.done and
                  [o for o in rules if o in ('complete', 'accept')] == ops, (played, rules))
finally:
    shutil.rmtree(TMP, ignore_errors=True)

print('test_e27c: %d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
