"""x-hw-4 hook-chain scene alignment (read-only helper, imported by build/check). Evidence: the IsAcceptEvent hook of the decoded client script lists
(sequence, actor) pairs in the order the script author wrote the OnScene handlers. Rule: pairs that return true, minus the issuer pair (scenes 0/1),
align one-to-one with the non-empty talk scenes that are not offer/accepted, in numeric order; leftover talk scenes are repeat/post-completion scenes.
Cutscene-only scenes are never chain members. Each alignment is validated against named speaker keys; a quest passes only if every pair is consistent."""
import json, re

def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)

def strip_not(c):
    prev = None
    while prev != c:
        prev = c
        c = re.sub(r'not \((?:[^()]|\([^()]*\))*\)', '', c)
    return c

def chain(script):
    """[(seqToken, actorToken, returnValue, guardUI8AL)] from IsAcceptEvent"""
    h = script['hooks'].get('IsAcceptEvent')
    out = []
    if not h:
        return out
    for st in h['steps']:
        c = st.get('condition') or ''
        pos = strip_not(c)
        sq = re.findall(r'== (SEQ_\w+)', pos)
        ac = re.findall(r'p3 == (ACTOR\d+)', pos)
        if not ac:
            continue
        out.append(dict(seq=sq[-1] if sq else None, actor=ac[-1], value=st['args'][0] if st['args'] else None, guard=('GetQuestUI8AL' in c)))
    return out

def scene_table(script):
    t = {}
    for s in script['scenes']:
        ks = [x['kind'] for x in s['steps']]
        keys = []
        for x in s['steps']:
            if x['kind'] == 'talk' and x.get('speakerKey') and x['speakerKey'] not in keys:
                keys.append(x['speakerKey'])
        t[s['scene']] = dict(talk=ks.count('talk'), keys=keys, offer='quest_offer' in ks, accepted='quest_accepted' in ks, reward='quest_reward' in ks,
                             completed='quest_completed' in ks, cut='cutscene' in ks, trade='trade' in ks, yes_no='yes_no' in ks, yes_no_battle='yes_no_battle' in ks,
                             menu='menu' in ks, equip='equip' in ks, staff='staff_roll' in ks)
    return t

def align(script, issuer_actor_token='ACTOR0'):
    ch = [c for c in chain(script) if c['value'] is True]
    ch = [c for c in ch if not (c['actor'] == issuer_actor_token and c['seq'] in ('SEQ_0', None))]
    st = scene_table(script)
    elig = [n for n, s in sorted(st.items()) if s['talk'] and not s['offer'] and not s['accepted']]
    return ch, elig, st

def validate_alignment(script, issuer_token='ACTOR0'):
    """Return (pairs, status): pairs = [(seqToken, actorToken, scene, verdict)], status 'ok'/'count-mismatch'/'inconsistent'.
    verdict: 'name' (a speaker key of the scene is joined by data to the actor name), 'unjoined' (scene speakers have no data name join, order only), 'conflict'."""
    ch, elig, st = align(script, issuer_token)
    if len(ch) != len(elig):
        return [], 'count-mismatch %d entries vs %d scenes' % (len(ch), len(elig))
    sp = script['speakers']; df = script['defines']
    pairs = []; bad = 0
    for c, n in zip(ch, elig):
        nm = (df.get(c['actor']) or {}).get('name')
        keys = st[n]['keys']
        joined = {sp[k].get('name') for k in keys if k in sp and sp[k].get('name')}
        if nm and nm in joined: v = 'name'
        elif not joined: v = 'unjoined'
        else: v = 'conflict'; bad += 1
        pairs.append((c['seq'], c['actor'], n, v))
    return pairs, ('ok' if not bad else 'inconsistent: %d conflicts' % bad)
