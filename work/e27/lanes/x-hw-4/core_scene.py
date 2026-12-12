"""x-hw-4: scene-record constructor for data/original-client/quests/scenes/<id>.json (schema original-client-quest-scenes/1).
Rebuilt from the decoded client script data/story/scenes/<id>.json. Validated against every HEAD record of role offer/accepted/reward/talk/empty-handler
by check.py / validate_constructor() (see STATUS.md)."""
import json

def record(script, n):
    s = next(x for x in script['scenes'] if x['scene'] == n)
    st = s['steps']
    kinds = [x['kind'] for x in st]
    meth = [x.get('method') for x in st]
    keys = []
    for x in st:
        if x['kind'] in ('talk', 'system_talk'):
            k = x.get('speakerKey') or ('SYSTEM' if x['kind'] == 'system_talk' else None)
            if k and k not in keys:
                keys.append(k)
    cuts = []
    for x in st:
        if x['kind'] == 'cutscene':
            ids = x.get('cutsceneIds') or []
            for i, a in enumerate(x['args'][:1]):
                if isinstance(a, dict) and 'define' in a:
                    cuts.append(dict(define=a['define'], id=ids[i] if i < len(ids) else None))
    offer, accepted, reward, completed = 'quest_offer' in kinds, 'quest_accepted' in kinds, 'quest_reward' in kinds, 'quest_completed' in kinds
    trade = 'trade' in kinds
    talk = kinds.count('talk') + kinds.count('system_talk')
    meaningful = [k for k in kinds if k not in ('return', 'wait')]
    empty = not meaningful
    if offer: role = 'offer'
    elif accepted: role = 'accepted'
    elif reward: role = 'reward'
    elif completed: role = 'completed'
    elif trade: role = 'item-hand-over'
    elif 'yes_no_battle' in kinds: role = 'quest-battle-prompt'
    elif cuts: role = 'cutscene'
    elif empty: role = 'empty-handler'
    elif talk: role = 'talk'
    else: role = 'other'
    return dict(scene=n, role=role,
                returns=[dict(cond=x.get('condition'), args=json.dumps(x['args'], ensure_ascii=False)) for x in st if x['kind'] == 'return'],
                isCutscene=bool(cuts), cutscenes=cuts,
                fadeOutWithoutFadeIn=('FadeOut' in meth and 'FadeIn' not in meth), hasFade=('fade' in kinds), handsOverItems=trade,
                startsQuestBattle=None, speakers=sorted(keys), talkLines=talk, offer=offer, accepted=accepted, reward=reward, completed=completed, empty=empty)

def validate(root, roles=('offer', 'accepted', 'reward', 'talk', 'empty-handler')):
    import glob, os
    ok = bad = 0; samples = []
    for f in sorted(glob.glob(os.path.join(root, 'data', 'original-client', 'quests', 'scenes', '[0-9]*.json'))):
        m = json.load(open(f, encoding='utf-8'))
        sp = os.path.join(root, 'data', 'story', 'scenes', '%d.json' % m['questId'])
        if not os.path.isfile(sp):
            continue
        sc = json.load(open(sp, encoding='utf-8'))
        for it in m['interactions']:
            for r in it['scenes']:
                if r['role'] not in roles:
                    continue
                mine = record(sc, r['scene'])
                ref = {k: v for k, v in r.items() if k not in ('suggestedSceneFlags', 'promptEvidence')}
                if mine == ref: ok += 1
                else:
                    bad += 1
                    if len(samples) < 6: samples.append((m['questId'], r['scene'], r['role'], {k: (ref[k], mine[k]) for k in ref if ref[k] != mine.get(k)}))
    return ok, bad, samples
