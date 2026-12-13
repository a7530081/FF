"""E27 lane x-hw-4 core (read-only on the repo): Heavensward main story slice 4 of 4.

Everything here derives from local data only: data/story/quests/quests/<id>.json (projection of the installed TC Quest/Level/ENpcResident sheets),
data/story/scenes/<id>.json (the client quest scripts, decoded statically, never executed), data/original-client/npcs/<territory>.json (the
territories and NPC placements our server serves). Evidence labels: MEASURED (file read), INFERRED (rule applied to measured data), OPEN.
Imported by build_x_hw_4.py (lane folder) and by the checker inside the patch."""
import glob
import json
import os
import re
from collections import defaultdict

SERVED_CAPS = {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene', 'quest-battle', 'quest-var-sync', 'event-abort-cleanup'}   # event_flow.py SUPPORTED_CAPABILITIES == ClientQuests.cs FrontServedCapabilities
LANE = 'x-hw-4'
SLICES, SLICE_NO = 4, 4


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


# ---------------------------------------------------------------- order and slice
def order_from_projection(root):
    """Heavensward main story = Expansion 1, JournalGenre 3/4/5, present in ScenarioTree; sorted by (ScenarioTree order key, quest id)
    (same rule as work/codex/hw-base/routes/audit.py, re-derived; build_x_hw_4.py cross-checks it against the Quest/ScenarioTree sheets)."""
    rows = []
    for f in glob.glob(os.path.join(root, 'data', 'story', 'quests', 'quests', '*.json')):
        q = load(f)
        if q['expansion']['id'] == 1 and q['journal']['genreId'] in (3, 4, 5) and q.get('scenarioTree'):
            rows.append(q)
    rows.sort(key=lambda q: (q['scenarioTree']['orderKey'], q['id']))
    n = len(rows)
    base, extra = divmod(n, SLICES)
    sizes = [base + (1 if k < extra else 0) for k in range(SLICES)]
    start = sum(sizes[:SLICE_NO - 1])
    ids = [q['id'] for q in rows]
    return dict(total=n, sizes=sizes, start=start, all=ids, slice=ids[start:start + sizes[SLICE_NO - 1]], previousSliceLast=ids[start - 1])


# ---------------------------------------------------------------- served data
class Served:
    def __init__(self, root):
        self.dir = os.path.join(root, 'data', 'original-client', 'npcs')
        self._c = {}

    def territory(self, t):
        if t not in self._c:
            p = os.path.join(self.dir, '%d.json' % t)
            if os.path.isfile(p):
                d = load(p)
                self._c[t] = ({(n['enpcBaseId'], n['instanceId']) for n in d.get('npcs', [])}, {(n['eobjBaseId'], n['instanceId']) for n in d.get('eobjs', [])})
            else:
                self._c[t] = None
        return self._c[t]

    def has_npc(self, t, base, level):
        s = self.territory(t)
        return bool(s) and (base, level) in s[0]


# ---------------------------------------------------------------- hook chain (IsAcceptEvent) alignment
def _strip_not(c):
    prev = None
    while prev != c:
        prev = c
        c = re.sub(r'not \((?:[^()]|\([^()]*\))*\)', '', c)
    return c


def hook_chain(script):
    """[(seqToken, actorToken)] of the IsAcceptEvent entries that return true, in the order the script author wrote them."""
    h = script['hooks'].get('IsAcceptEvent')
    out = []
    for st in (h or {}).get('steps', []):
        c = st.get('condition') or ''
        pos = _strip_not(c)
        sq = re.findall(r'== (SEQ_\w+)', pos)
        ac = re.findall(r'p3 == (ACTOR\d+)', pos)
        if ac and st.get('args') and st['args'][0] is True:
            out.append((sq[-1] if sq else None, ac[-1]))
    return out


def scene_table(script):
    t = {}
    for s in script['scenes']:
        ks = [x['kind'] for x in s['steps']]
        keys = []
        for x in s['steps']:
            if x['kind'] == 'talk' and x.get('speakerKey') and x['speakerKey'] not in keys:
                keys.append(x['speakerKey'])
        t[s['scene']] = dict(talk=ks.count('talk'), keys=keys, kinds=set(ks), offer='quest_offer' in ks, accepted='quest_accepted' in ks,
                             reward='quest_reward' in ks)
    return t


def seq_of_token(tok):
    return 255 if tok == 'SEQ_FINISH' else int(tok[4:]) if tok and tok.startswith('SEQ_') else None


def align(script, issuer_token):
    """Chain entries minus the issuer's SEQ_0 accept entry, and the non-empty talk scenes that are not offer/accepted, in numeric order."""
    ch = [c for c in hook_chain(script) if not (c[1] == issuer_token and c[0] in ('SEQ_0', None))]
    st = scene_table(script)
    elig = [n for n, s in sorted(st.items()) if s['talk'] and not s['offer'] and not s['accepted']]
    return ch, elig, st


def validate_alignment(script, slots, issuer_token):
    """Pair listener row i (client-sheet) with candidate scene i (non-empty talk scenes that are not offer/accepted, numeric order): the mapper's own
    'order-exact' rule (rows == head scenes), applied only when the counts are equal. Corroboration: when the IsAcceptEvent hook lists exactly the
    rows (same actor value and sequence, same count) the hook token is used and hook=True; otherwise the lowest ACTORn define with the row's actor
    value is recorded and hook=False. Every pair is checked against the scene's speaker keys (sheet row name vs script.speakers name joins).
    Returns (pairs, status). pair = dict(slot, seq, actorId, actorToken, scene, verdict, hook).
    verdict: 'name' (a speaker key of the scene is joined by data to the row's name), 'unjoined' (a speaker key without a data name join is present;
    order only), 'conflict' (named speakers only, none is the row's name)."""
    ch, elig, st = align(script, issuer_token)
    if len(slots) != len(elig):
        return [], 'count-mismatch: %d hook entries, %d listener rows, %d candidate scenes' % (len(ch), len(slots), len(elig))
    sp, df = script['speakers'], script['defines']
    hook = len(ch) == len(slots) and all((df.get(c[1]) or {}).get('value') == s['actorId'] and seq_of_token(c[0]) == s['seq'] for c, s in zip(ch, slots))
    pairs, bad = [], []
    for i, n in enumerate(elig):
        s = slots[i]
        tok = ch[i][1] if hook else next((k for k, v in sorted(df.items(), key=lambda kv: (len(kv[0]), kv[0])) if k.startswith('ACTOR') and v.get('value') == s['actorId']), None)
        nm = s['name']
        keys = st[n]['keys']
        joined = {sp[k].get('name') for k in keys if k in sp and sp[k].get('name')}
        unjoined = [k for k in keys if not (sp.get(k) or {}).get('name')]
        if nm and nm in joined:
            v = 'name'
        elif unjoined:
            v = 'unjoined'
        else:
            v = 'conflict'
            bad.append('slot %d scene %d: row %s, speakers %s' % (i, n, nm, sorted(joined)))
        pairs.append(dict(slot=i, seq=s['seq'], actorId=s['actorId'], actorToken=tok, scene=n, verdict=v, hook=hook))
    return pairs, ('ok' if not bad else 'inconsistent: ' + '; '.join(bad[:3]))


# ---------------------------------------------------------------- scene records (original-client-quest-scenes/1)
def scene_record(script, n):
    s = next(x for x in script['scenes'] if x['scene'] == n)
    st = s['steps']
    kinds = [x['kind'] for x in st]
    meth = [x.get('method') for x in st]
    keys = []
    for x in st:
        if x['kind'] not in ('talk', 'system_talk'):
            continue
        k = x.get('speakerKey') or ('SYSTEM' if x['kind'] == 'system_talk' else None)
        if k and k not in keys:
            keys.append(k)
    fades = [x.get('method') for x in st if x['kind'] == 'fade']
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
    empty = not [k for k in kinds if k not in ('return', 'wait')]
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
                isCutscene=bool(cuts), cutscenes=cuts, fadeOutWithoutFadeIn=('FadeOut' in meth and 'FadeIn' not in meth), hasFade=('fade' in kinds),
                handsOverItems=trade, startsQuestBattle=None, speakers=sorted(keys), talkLines=talk, offer=offer, accepted=accepted, reward=reward,
                completed=completed, empty=empty)


def validate_constructor(root):
    """scene_record() against every HEAD record of the non-trade, non-cutscene roles in data/original-client/quests/scenes (reference tier:
    those maps were built by work/lane-scenes/scene_mapper.py from the same decoded scripts). Returns (equal, different)."""
    ok = bad = 0
    for f in sorted(glob.glob(os.path.join(root, 'data', 'original-client', 'quests', 'scenes', '[0-9]*.json'))):
        m = load(f)
        sp = os.path.join(root, 'data', 'story', 'scenes', '%d.json' % m['questId'])
        if not os.path.isfile(sp):
            continue
        sc = load(sp)
        for it in m['interactions']:
            for r in it['scenes']:
                if r['role'] not in ('offer', 'accepted', 'reward', 'talk', 'empty-handler'):
                    continue
                s = next((x for x in sc['scenes'] if x['scene'] == r['scene']), None)
                if s is None or any(x['kind'] == 'trade' for x in s['steps']):
                    continue
                mine = scene_record(sc, r['scene'])
                ref = {k: v for k, v in r.items() if k not in ('suggestedSceneFlags', 'promptEvidence')}
                if mine == ref: ok += 1
                else: bad += 1
    return ok, bad


# ---------------------------------------------------------------- per-quest facts
def slots_of(proj):
    """Listener rows in sheet order: the projection lists them per sequence block in row order (verified against the raw rows in the checker)."""
    out = []
    for blk in proj['objectives']['sequences']:
        for l in blk['listeners']:
            out.append(dict(slot=len(out), seq=blk['seq'], actorId=l['id'], role=l['role'], todoIndex=l['todoIndex'], name=l['name']))
    return out


def npc_ref(a_id, name, pl):
    pl = pl or {}
    return dict(enpcBaseId=a_id, name=name, territoryId=pl.get('territoryId'), levelRow=pl.get('levelId'), position=pl.get('position'), evidence='client-sheet')


def facts(root, qid, served, position):
    q = load(os.path.join(root, 'data', 'story', 'quests', 'quests', '%d.json' % qid))
    sc = load(os.path.join(root, 'data', 'story', 'scenes', '%d.json' % qid))
    steps = defaultdict(list)
    terr = {t['id']: t['name'] for t in q['territories']}
    need_terr = {}
    for t in q['objectives']['todos']:
        steps[t['completesSeq']].append(t)
        for d in t['levelDetails']:
            if d and d.get('territoryId'):
                terr.setdefault(d['territoryId'], d.get('territoryName'))
                need_terr[d['territoryId']] = d.get('territoryName')
    for p in (q['issuer'].get('placement'), q['target'].get('placement')):
        if p and p.get('territoryId'):
            terr.setdefault(p['territoryId'], p.get('territoryName'))
            need_terr[p['territoryId']] = p.get('territoryName')
    f = dict(id=qid, position=position, name=q['name'], nativeId=q['nativeId'], level=q['requirements']['classJobLevel'], genre=q['journal']['genre'],
             previous=[p['id'] for p in q['requirements']['previousQuests']], join=q['requirements']['previousQuestJoinMeaning'],
             issuer=dict(id=q['issuer']['id'], name=q['issuer']['name'], territory=(q['issuer'].get('placement') or {}).get('territoryId'), level=(q['issuer'].get('placement') or {}).get('levelId')),
             receiver=dict(id=q['target']['id'], name=q['target']['name'], territory=(q['target'].get('placement') or {}).get('territoryId'), level=(q['target'].get('placement') or {}).get('levelId')),
             territories={str(t): dict(name=n, served=served.territory(t) is not None, needed=t in need_terr) for t, n in sorted(terr.items())})
    stl = []
    for seq in sorted(steps, key=lambda s: (s is None, s)):
        kinds, tg = set(), []
        for t in steps[seq]:
            roles = {(x['kind'], x['role']) for x in t['targets']}
            for x in t['targets']:
                if x['kind'] == 'ENpcResident' and x['role'] == 'target':
                    pl = [d for d in t['levelDetails'] if d and d.get('object') == x['id']]
                    tg.append(dict(kind='ENpc', id=x['id'], name=x['name'], placements=[[d['territoryId'], d['levelId']] for d in pl],
                                   exact=[served.has_npc(d['territoryId'], x['id'], d['levelId']) for d in pl]))
                elif x['kind'] == 'EObj' and x['role'] != 'area-target':
                    tg.append(dict(kind='EObj', id=x['id'], name=x['name']))
                elif x['kind'] == 'BNpcBase':
                    tg.append(dict(kind='BNpcBase', id=x['id'], name=x.get('name') or ''))
            if ('BNpcBase', 'enemy') in roles: kinds.add('kill')
            if any(k == 'EObj' and rl != 'area-target' for k, rl in roles): kinds.add('interact-eobj')
            if any(rl == 'area-target' for k, rl in roles) or any(d and d.get('levelType') == 51 for d in t['levelDetails']): kinds.add('area')
            if any(k == 'ENpcResident' and rl == 'target' for k, rl in roles): kinds.add('talk')
            if t['standingBy']: kinds.add('standby')
            if '裝備' in t['text']: kinds.add('equip-objective')
            if t['text'].startswith('將〔') and '交給' in t['text']: kinds.add('deliver-item')
        stl.append(dict(seq=seq, kinds=sorted(kinds), todos=[dict(i=t['index'], text=t['text'], qty=t['qty']) for t in steps[seq]], targets=tg))
    f['steps'] = stl
    kinds_flat = {k for s in stl for k in s['kinds']}
    sk = defaultdict(set)
    for s in sc['scenes']:
        for x in s['steps']:
            if x['kind'] in ('trade', 'cutscene', 'menu', 'yes_no', 'yes_no_battle', 'equip', 'screen_image', 'staff_roll', 'gimmick', 'popup_message', 'log_message', 'sound'):
                sk[x['kind']].add(s['scene'])
    f['scriptKinds'] = {k: sorted(v) for k, v in sorted(sk.items())}
    f['cutscenes'] = [dict(instruction=c['instruction'], cutsceneId=c['cutsceneId']) for c in q['cutscenes']]
    f['instances'] = [dict(cfcId=i['cfcId'], instanceContentId=i['instanceContentId'], name=i['name'], territoryId=i['territoryId'], contentType=i['contentType'],
                           levelRequired=i['levelRequired']) for i in q['content']['instanceContent']]
    f['questBattles'] = [dict(questBattleId=b['questBattleId'], territoryIds=b['territoryIds'], note=b.get('note')) for b in q['content']['questBattles']]
    f['enemies'] = len(q['enemies'])
    f['eobjDeclared'] = len(q['scriptEventObjects'])
    caps = set()
    if 'kill' in kinds_flat: caps.add('event-enemies')
    if kinds_flat & {'interact-eobj', 'area'}: caps.add('eobj-interact')
    if 'standby' in kinds_flat: caps.add('event-npc')
    if f['questBattles']: caps.add('quest-battle')
    f['popRanges'] = [x if isinstance(x, str) else x.get('instruction') for x in q['content']['popRanges']]
    f['territoryParams'] = list(q['content']['territoryParams'])
    f['fadeOutScenes'] = [s['scene'] for s in sc['scenes'] if scene_record(sc, s['scene'])['fadeOutWithoutFadeIn']]
    f['sceneEndsFadedOut'] = [s['scene'] for s in sc['scenes'] if ([x.get('method') for x in s['steps'] if x['kind'] == 'fade'] or [None])[-1] == 'FadeOut']
    f['cutsceneScenes'] = [s['scene'] for s in sc['scenes'] if any(x['kind'] == 'cutscene' for x in s['steps'])]
    if f['territoryParams'] or f['fadeOutScenes']: caps.add('scene-zone-move')   # build_playable_e25c.py:179 rule (needsFadeOrZoneMove) plus the quest's TERRITORYTYPE params
    if f['instances']: caps.add('instance-duty')
    if f['cutscenes']: caps.add('cutscene')
    if sk.get('trade') or 'deliver-item' in kinds_flat: caps.add('hand-over')
    f['capabilities'] = sorted(caps)
    f['closedCapabilities'] = sorted(caps - SERVED_CAPS)
    f['slots'] = slots_of(q)
    f['_served'] = served
    f['rewards'] = q['rewards']
    f['proj'] = q
    f['script'] = sc
    return f


def issuer_token(f):
    return next((k for k, v in f['script']['defines'].items() if k.startswith('ACTOR') and v.get('value') == f['issuer']['id']), 'ACTOR0')


def dispatch(f):
    """(pairs, status) for the quest's hook-chain alignment."""
    return validate_alignment(f['script'], f['slots'], issuer_token(f))


def blockers(f, tracked):
    """[(kind, text)] that keep the quest from being registered. Empty list = registrable from data (never played)."""
    out = []
    if f['closedCapabilities']:
        out.append(('unserved-capability', 'closed capability: ' + ', '.join(f['closedCapabilities']) + ('' if 'event-npc' not in f['closedCapabilities'] else ' (event-npc here = INFERRED mapping of a ToDo standingBy flag; work/e25d/tools/build_playable_e25d.py:291 assigns event-npc for Level-row-only placements, a different trigger)')))
    need = [(t, v) for t, v in f['territories'].items() if v['needed'] and not v['served']]
    if need:
        out.append(('unserved-territory', 'no data/original-client/npcs/<t>.json for: ' + ', '.join('%s %s' % (t, v['name']) for t, v in need)))
    miss = []
    for who in ('issuer', 'receiver'):
        r = f[who]
        if r['territory'] is not None and f['territories'][str(r['territory'])]['served'] and not Served_has(f, r['territory'], r['id'], r['level']):
            miss.append('%s %s %s Level %s' % (who, r['name'], r['id'], r['level']))
    for s in f['steps']:
        for t in s['targets']:
            if t['kind'] == 'ENpc':
                for (tt, lv), ok in zip(t['placements'], t['exact']):
                    if f['territories'][str(tt)]['served'] and not ok:
                        miss.append('seq %s %s %s Level %s' % (s['seq'], t['name'], t['id'], lv))
    if miss:
        out.append(('placement', 'served territory but (ENpc, Level row) absent from its npcs file: ' + '; '.join(miss)))
    for i in f['instances']:
        have = 'duty file data/original-client/duties/cfc-%d.json %s' % (i['cfcId'], 'tracked' if 'data/original-client/duties/cfc-%d.json' % i['cfcId'] in tracked else 'absent at HEAD')
        out.append(('instance-duty', 'duty %s (CFC %d, IC %d, territory %d, %s); %s' % (i['name'], i['cfcId'], i['instanceContentId'], i['territoryId'], i['contentType'], have)))
    for b in f['questBattles']:
        out.append(('quest-battle', 'QUESTBATTLE0 %d: %s (territoryIds %s)' % (b['questBattleId'], b['note'] or 'sheet row', b['territoryIds'])))
    if 'equip-objective' in {k for s in f['steps'] for k in s['kinds']}:
        out.append(('objective', 'a ToDo asks the player to equip items (text with 裝備); no front or rules path'))
    feat = {k: v for k, v in f['scriptKinds'].items() if k in ('trade', 'yes_no', 'yes_no_battle', 'equip', 'screen_image', 'staff_roll', 'gimmick', 'popup_message', 'log_message')}
    pairs, st = dispatch(f)
    if st != 'ok':
        out.append(('scene-dispatch', 'hook chain / listener rows / scenes: ' + st))
    else:
        used = {p['scene'] for p in pairs} | {0, 1}
        hit = {k: sorted(set(v) & used) for k, v in feat.items() if set(v) & used}
        stall = [(n, n + 1) for n in sorted(used) if n in f['sceneEndsFadedOut'] and (n + 1) in f['cutsceneScenes'] and (n + 1) not in used]
        zm = sorted(set(f['fadeOutScenes']) & used)
        if hit:
            out.append(('scene-feature', 'assigned scenes contain: ' + ', '.join('%s %s' % (k, v) for k, v in hit.items())))
        elif stall or zm or f['territoryParams']:
            why = []
            if stall: why.append('assigned scene %s ends in FadeOut and the cutscene %s that follows is not dispatched (msq-c stall shape, e.g. st122 66056)' % (stall[0][0], stall[0][1]) + (' (+%d more)' % (len(stall) - 1) if len(stall) > 1 else ''))
            if zm: why.append('assigned scene(s) %s fade out without a fade-in (zone move)' % zm)
            if f['territoryParams']: why.append('quest has TERRITORYTYPE params %s (zone move)' % f['territoryParams'])
            out.append(('scene-feature', '; '.join(why)))
        else:
            tgt = [p for p in pairs if f['slots'][p['slot']]['role'] == 'target']
            last = [p for p in tgt if p['seq'] == 255]
            ok_reward = len(last) == 1 and scene_table(f['script'])[last[0]['scene']]['reward']
            if not ok_reward:
                out.append(('scene-dispatch', 'the seq-255 target slot does not land on the QuestReward scene'))
    if not out and [s['seq'] for s in f['steps']] and any(k not in ('talk',) for s in f['steps'] for k in s['kinds']):
        out.append(('objective', 'step kinds other than talk'))
    return out


def Served_has(f, t, base, level):
    return f['_served'].has_npc(t, base, level) if '_served' in f else True


# ---------------------------------------------------------------- registered quest: definition + scene map
def build_registered(root, f, served, needs_grant, prereq_in_list):
    q, sc = f['proj'], f['script']
    pairs, st = dispatch(f)
    assert st == 'ok', st
    by_slot = {p['slot']: p for p in pairs}
    seqs = sorted({s['seq'] for s in f['steps'] if s['seq'] is not None and s['seq'] != 255}) + [255]
    seqs = [0] + seqs
    nxt = {a: b for a, b in zip(seqs, seqs[1:])}
    itok = issuer_token(f)
    issuer_pl = q['issuer'].get('placement')
    receiver_pl = q['target'].get('placement')
    A = npc_ref(q['issuer']['id'], q['issuer']['name'], issuer_pl)
    R = npc_ref(q['target']['id'], q['target']['name'], receiver_pl)
    tmpl = {}   # scene records
    def rec(n):
        if n not in tmpl:
            tmpl[n] = scene_record(sc, n)
        return tmpl[n]
    inter = []   # scene-file interactions
    # accept interaction
    inter.append(dict(sequence=0, actor=dict(id=A['enpcBaseId'], define=itok, name=A['name'], listenerKind='offer', listenerRow=None, condition=None),
                      trigger='talk-issuer', stepType='accept', headScene=0, scenes=[rec(0), rec(1)], confidence='structure',
                      basis=['structure:offer (QuestOffer in scene 0, QuestAccepted in scene 1)'], alignCost=0.0, completesStep=True,
                      nextSequenceOnComplete=nxt[0],
                      playPlan=[dict(scene=0, playAfter=None, when=None), dict(scene=1, playAfter=0, when=dict(returnIndex=0, op='==', value=1, meaning='offer accepted'))],
                      hasCutscene=False, needsFadeOrZoneMove=False, handsOverItems=False, tradeItems=[], startsQuestBattle=None,
                      label='client-sheet (slot) + client-lua-static (scene) + INFERRED (e27 hook-chain alignment)'))
    names = f['script']['defines']
    for s in f['slots']:
        p = by_slot[s['slot']]
        r = rec(p['scene'])
        completes = s['role'] == 'target'
        reward_scene = r['reward']
        basis = ['e27:listener row %d (%s %s) = candidate scene %d; %d listener rows = %d candidate scenes%s (client-sheet, client-lua-static)'
                 % (s['slot'], 'SEQ_FINISH' if s['seq'] == 255 else 'SEQ_%d' % s['seq'], p['actorToken'], p['scene'], len(f['slots']), len(f['slots']),
                    ' = %d IsAcceptEvent entries, same actors and sequences' % len(f['slots']) if p['hook'] else '; the IsAcceptEvent hook does not list every row'),
                 {'name': 'e27:speaker key of the scene is joined by data to %s' % s['name'],
                  'unjoined': 'e27:scene speaker key has no data name join (romanisation only); order is the grounding'}[p['verdict']]]
        conf = 'order-exact'
        if completes and s['seq'] == 255 and reward_scene:
            conf = 'structure'
            basis.insert(0, 'structure:reward (QuestReward in this scene)')
        inter.append(dict(sequence=s['seq'], actor=dict(id=s['actorId'], define=p['actorToken'], name=s['name'], listenerKind='npc', listenerRow=s['slot'], condition=[0, 0]),
                          trigger='talk', stepType='report' if s['seq'] == 255 else 'talk', headScene=p['scene'], scenes=[r], confidence=conf, basis=basis, alignCost=0.0,
                          completesStep=completes, nextSequenceOnComplete=(nxt.get(s['seq']) if completes else None),
                          playPlan=[dict(scene=p['scene'], playAfter=None, when=None)], hasCutscene=False,
                          needsFadeOrZoneMove=bool(r['fadeOutWithoutFadeIn']), handsOverItems=False, tradeItems=[], startsQuestBattle=None,
                          label='client-sheet (slot) + client-lua-static (scene) + INFERRED (e27 hook-chain alignment)'))
    used = {x['scene'] for it in inter for x in it['scenes']}
    unused = [dict(scene=s['scene'], role=scene_record(sc, s['scene'])['role']) for s in sc['scenes']
              if s['scene'] not in used and scene_record(sc, s['scene'])['role'] != 'empty-handler']
    smap = dict(schema='original-client-quest-scenes/1', questId=f['id'], nativeId=f['nativeId'], name=f['name'], level=f['level'],
                method='work/e27/lanes/x-hw-4 core.py (listener rows = IsAcceptEvent hook entries = talk scenes, equal counts, in order; speaker names checked)',
                evidence=dict(slots='client-sheet', scenes='client-lua-static', alignment='INFERRED',
                              validationKeys='speaker-key name joins inside the quest script only; no SapphireServer reference; not TC 7.3 truth'),
                sequences=seqs, interactions=inter, noScene=[], unusedScenes=unused,
                readiness=dict(stepsWithoutMapping=[], stepsWithOrderDpOnly=[], mappedForPlay=True, mappedButUnconfirmed=True),
                alignCost=0.0, previousBuildDisagreements=[], override=None, sapphireReferenceChain=None, questBattleIds=[], eventItemVars=[])
    # definition (playable-entry shape, as work/e25c/tools/build_playable_e25c.py plan())
    journal = {r['key']: r['text'] for r in q['text']['journal']}
    steps = []
    for i, seq in enumerate(seqs):
        its = [m for m in inter if m['sequence'] == seq]
        flat = []
        if len(its) == 1 or seq == 0:
            flat = [dict(scene=x['scene'], offer=x['offer'], accepted=x['accepted'], reward=x['reward'], completed=x['completed']) for x in its[0]['scenes']]
        if seq == 0:
            targets, todos, typ = [A], [], 'accept'
        elif seq == 255:
            targets, typ = [R], 'report'
            todos = [dict(index=t['index'], text=t['text'], qty=t['qty'], counter='UI8AL', counterMax=0) for t in q['objectives']['todos'] if t['completesSeq'] == 255]
        else:
            typ = 'talk'
            targets = []
            todos = []
            for t in q['objectives']['todos']:
                if t['completesSeq'] != seq:
                    continue
                todos.append(dict(index=t['index'], text=t['text'], qty=t['qty'], counter='UI8AL', counterMax=0))
                for x in t['targets']:
                    if x['kind'] == 'ENpcResident' and x['role'] == 'target':
                        pl = next(d for d in t['levelDetails'] if d and d.get('object') == x['id'])
                        targets.append(npc_ref(x['id'], x['name'], pl))
        steps.append(dict(seq=seq, type=typ, targetEnpc=targets, todos=todos, kills=[], scenes=flat,
                          interactions=[dict(actorId=m['actor']['id'], actorName=m['actor']['name'], trigger=m['trigger'], headScene=m['headScene'], confidence=m['confidence'],
                                             playPlan=m['playPlan'], hasCutscene=m['hasCutscene'], handsOverItems=m['handsOverItems'], tradeItems=m['tradeItems'],
                                             startsQuestBattle=m['startsQuestBattle'], completesStep=m['completesStep'],
                                             **({'e27Basis': m['basis']} if m['confidence'] != 'structure' or m['sequence'] != 0 else {})) for m in its],
                          targetEobj=[], areaRows=[], journalText=journal.get('SEQ_%02d' % i)))
    rw = q['rewards']
    cat = q['requirements']['classJobCategory']
    d = dict(questId=f['id'], name=f['name'], nativeId=f['nativeId'], level=f['level'], genre=f['genre'], groups=['msq:heavensward'],
             requirements=dict(categoryName=cat['name'], categoryId=cat['id'], startClassJobId=None, previous=f['previous'], previousJoin=f['join'], evidence='client-sheet'),
             issuer=A, receiver=R, steps=steps,
             rewards=dict(gil=rw['gil'], expFactor=rw['expFactor'], expAmount=None, items=[dict(itemId=i['itemId'], name=i['name'], count=i['count']) for i in rw['items']],
                          optionalItems=[dict(itemId=i['itemId'], name=i['name'], count=i['count']) for i in rw['optionalItems']], systemRewards=rw['systemReward'], evidence='client-sheet'),
             sceneDispatch='inferred', clientEvidenceComplete=False, routeOrder=f['position'], questBattles=[], instances=[], capabilities=[], tier='A',
             sceneMapFile='scenes/%d.json' % f['id'], sceneSchema=2, needsTestGrant=needs_grant, prerequisitesInList=prereq_in_list)
    return d, smap
