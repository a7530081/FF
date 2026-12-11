"""E24: per quest, would the original-client front offer it? Uses the front's own gate (event_flow.QuestPlans + EventFlow scene docs +
event_flow._available) offline, by import only (no front file is changed, no socket, no client). The mirror has every previous quest and alias
completed and level 50, so the answer is the front's per-quest gate (capabilities, scenesBlocked / SceneRun, hand-over switch), not chain
reachability. Modes: live-batch default (OF_SCENES_NEW=1, OF_QUEST_ALLOW_HANDOVER=1) and the plain default (no env).
Usage: python -I -B front_offer_check.py [playable.json]   -> work/e24/front-offer.tsv"""
import os, sys, json
ROOT = 'D:/Download/remake'
sys.path.insert(0, ROOT + '/work/original-client-run')
import event_flow as F   # noqa: E402
import scene_flow as SF   # noqa: E402

path = sys.argv[1] if len(sys.argv) > 1 else ROOT + '/data/original-client/quests/playable.json'
out = {}
for mode, env in (('scenesNew+handover', {'OF_SCENES_NEW': '1', 'OF_QUEST_ALLOW_HANDOVER': '1'}), ('default', {})):
    for k in ('OF_SCENES_NEW', 'OF_QUEST_ALLOW_HANDOVER'):
        os.environ.pop(k, None)
    os.environ.update(env)
    plans = F.QuestPlans.load(path, scenes_new=(mode != 'default'))
    if plans.scenes_new:
        plans.scene_docs = SF.SceneDocs(ROOT + '/data/original-client/quests/scenes')
    for qid, q in plans.quests.items():
        m = F.QuestMirror()
        m.level = 50
        m.completed = set(q['requirements']['previous']) | {a for p in q['requirements']['previous'] for a in plans.aliases.get(p, set())}
        ok = F._available(plans, m, qid)
        why = ''
        if not ok:
            unsup = F.unsupported_capabilities(q)
            blocked_steps = [st['seq'] for st in q['steps'] if st.get('scenesBlocked') and F.scene_interaction(getattr(plans, 'scene_docs', None), qid, st) is None]
            why = ('capability ' + '+'.join(unsup)) if unsup else ('scenesBlocked seq %s' % blocked_steps) if blocked_steps else 'hand-over off' if 'hand-over' in (q.get('capabilities') or []) else 'other'
        out.setdefault(qid, {})[mode] = (ok, why)
for k in ('OF_SCENES_NEW', 'OF_QUEST_ALLOW_HANDOVER'):
    os.environ.pop(k, None)
with open(ROOT + '/work/e24/front-offer.tsv', 'w', encoding='utf-8') as o:
    o.write('quest\tofferedLiveBatchMode\twhyNot\tofferedDefaultMode\twhyNotDefault\n')
    for qid in sorted(out):
        a, b = out[qid]['scenesNew+handover'], out[qid]['default']
        o.write('%d\t%s\t%s\t%s\t%s\n' % (qid, a[0], a[1], b[0], b[1]))
print('quests', len(out), 'offered (OF_SCENES_NEW=1+handover)', sum(v['scenesNew+handover'][0] for v in out.values()),
      'offered (default)', sum(v['default'][0] for v in out.values()))
