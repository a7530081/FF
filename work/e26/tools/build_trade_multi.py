"""E27-handover (WP-A of work/e26/specs/wp-handover-eobj.md): build the data of the multi-NPC item hand-over trial (switch
OF_QUEST_TRADE_MULTI=1 on both sides, default off; also needs OF_QUEST_ALLOW_HANDOVER=1 and OF_SCENES_NEW=1).

  data/original-client/quests/trade-multi.json   one row per quest: per-step trade rows (mode per-npc = one trade per listed NPC, the step
                                                 advances only when every NPC is credited; mode single = one report trade, never advances),
                                                 the event-item nibble seeds per sequence and, for single report trades whose trade scene the
                                                 scene map does not bind, an in-memory scenePatch (applied by trade_multi.py only while on).
  data/original-client/quests/trial/66207.json   the two true multi-NPC quests in the playable.json per-quest shape + a `trial` block, loaded
  data/original-client/quests/trial/65856.json   by the existing E26-testplay path (OF_QUEST_TRIAL=<ids>). Their capabilities carry the closed
                                                 token `hand-over-multi`, in neither capability list, so with the switch off neither side
                                                 serves them (front: not offered; host: Reachable false).

Reads only project files: definitions-e25d.json, playable.json (key order of a listed quest), scenes/<id>.json, npcs/<territory>.json and
msq-arr.json (the client-lua-static event-item name and scene summary of 66003, whose report trade scene 5 is unbound in the scene map).
Also writes trial/scenes/65856.json. Never writes playable.json, scenes/*, other trials, or work/codex.

Labels (nothing here was played in the client):
  MEASURED-static  NPC ids / names, trade and follow-up scene numbers, event-item ids / names, eventItemVars nibbles, ToDo counters
  INFERRED         one item per NPC trade (the Lua names the item, not the count), every seed count, the 66003 5 -> 94 and 65938 6 -> 90 links
  OPEN             whether the client shows the trade items from the seeded nibbles; who starts the 65938 trade (Codex A17)

Usage: python -B work/e26/tools/build_trade_multi.py [--check]   (--check: exit 1 when a file on disk differs; 66039 is reported as blocked)
"""
import copy
import runpy
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
D = os.path.join(ROOT, 'data', 'original-client')
Q = os.path.join(D, 'quests')
OUT = os.path.join(Q, 'trade-multi.json')
TOKEN = 'hand-over-multi'
SWITCH = 'OF_QUEST_TRADE_MULTI'
SERVED = ('cutscene', 'guild-join', 'hand-over', 'quest-var-sync', 'scene-zone-move')   # = event_flow.SUPPORTED_CAPABILITIES (E28 + quest-var-sync)
CAP_SWITCH = {TOKEN: SWITCH, 'quest-battle': 'OF_QUEST_BATTLE'}

# per-npc: the step's target NPCs each take one trade. single: one report trade at (seq, npc), item count `perTrade`.
ROWS = [
    dict(questId=66207, mode='per-npc', seq=1, trial=True, status='PILOT (hand-over is its only capability)'),
    dict(questId=65856, mode='per-npc', seq=2, trial=True,
         status='TRIAL: scene 16 after four trades; requires the paired QB18 trial, default closed'),
    dict(questId=66003, mode='single', seq=255, npc=1002631, perTrade=3, tradeScene=5, afterScene=94,
         status='INFERRED link 5 -> 94 (msq-arr scenesSummary: scene 5 npcTrade, scene 94 questReward); scene 5 is in unusedScenes'),
    dict(questId=65938, mode='single', seq=255, npc=1003244, perTrade=1, tradeScene=6, afterScene=90, sceneFrom=(1, 2001257),
         status='initiator OPEN (Codex A17): the scene map binds trade scene 6 to EObj 2001257 at seq 1; the NPC variant is a labelled candidate'),
    dict(questId=66039, mode='single', seq=255, npc=1002061, perTrade=3, blocked=True),
]

# Event-item nibble seeds on entering a sequence (the client's key-item list reads these nibbles: eventItemVars, client-lua-static).
# The counts are INFERRED; a "carry" count is the previous sequence's remaining count written explicitly.
SEEDS = {
    66207: [(1, 3, 'INFERRED: 3 NPCs x 1; ToDo counterMax 3'), (255, 0, 'client-lua-static eventItemVars; nothing left after the last trade')],
    65856: [(1, 4, 'INFERRED: 4 children x 1; ToDo qty 4'), (2, 4, 'INFERRED carry: the 4 cookies of seq 1 (nibble changes UI8BH -> UI8CL)')],
    66003: [(255, 3, 'INFERRED carry of the 3 collected soils (ToDo qty 3 at seq 2; nibble UI8CH -> UI8BH)')],
    65938: [(255, 1, 'INFERRED: the seedling picked at seq 1 (the seq-1 EObj trade stays closed)')],
}


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def item_var(scenes, seq):
    for e in scenes.get('eventItemVars', []):
        if e['sequence'] == seq:
            assert len(e['items']) == 1, (scenes['questId'], seq)
            return e['items'][0]
    return None


def loader_throws(q):
    """True when QuestCatalog.Load would throw for this quest (kill row without counter and without an event-enemy Level row, or no BNpcName)."""
    for st in q['steps']:
        for k in st.get('kills', []):
            if not k.get('bnpcNameId'):
                return True
            if not k.get('counter') and not (k.get('eventEnemy') or {}).get('levelRow'):
                return True
    return False


def placed(territory, npc):
    p = os.path.join(D, 'npcs', '%d.json' % territory)
    if not os.path.isfile(p):
        return False
    return any(n['enpcBaseId'] == npc for n in load(p).get('npcs', []))


def build():
    defs = {q['questId']: q for q in load(os.path.join(Q, 'definitions-e25d.json'))['quests']}
    listed = {q['questId']: q for q in load(os.path.join(Q, 'playable.json'))['quests']}
    msq = {q['questId']: q for q in load(os.path.join(Q, 'msq-arr.json'))['quests']}
    shape = listed[66130]
    files, rows, blocked = {}, [], []
    for spec in ROWS:
        qid = spec['questId']
        q = defs[qid]
        if spec.get('blocked') or loader_throws(q):
            assert loader_throws(q), qid
            blocked.append(dict(questId=qid, name=q['name'],
                                why='QuestCatalog.Load throws (kill row without BNpcName / counter); wait for Codex B5/A13 data; no row, no trial file'))
            continue
        assert qid not in listed, '%d is in playable.json' % qid
        scenes = load(os.path.join(Q, 'scenes', '%d.json' % qid))
        st = next(s for s in q['steps'] if s['seq'] == spec['seq'])
        iv = item_var(scenes, spec['seq'])
        assert iv is not None, (qid, spec['seq'], 'no eventItemVars row')
        if spec['mode'] == 'per-npc':
            assert st['type'] == 'deliver-item', (qid, st['type'])
            npcs = []
            for n in st['targetEnpc']:
                it = next((m for m in scenes['interactions'] if m['sequence'] == spec['seq'] and m['actor']['id'] == n['enpcBaseId']), None)
                assert it is not None, (qid, n['enpcBaseId'], 'no interaction at the trade seq')
                trade = [sc['scene'] for sc in it['scenes'] if sc['role'] == 'item-hand-over']
                assert len(trade) == 1 and it.get('handsOverItems'), (qid, n['enpcBaseId'], 'no item-hand-over scene')
                after = [p['scene'] for p in it['playPlan'] if p['playAfter'] == trade[0] and (p['when'] or {}).get('value') == 1]
                assert len(after) == 1, (qid, n['enpcBaseId'], 'no confirmed follow-up scene')
                assert [t['eventItemId'] for t in it['tradeItems']] == [iv['eventItemId']], (qid, n['enpcBaseId'])
                npcs.append(dict(enpc=n['enpcBaseId'], name=n['name'], tradeScene=trade[0], afterScene=after[0], perTrade=1,
                                 placed=placed(n['territoryId'], n['enpcBaseId']), confidence=it['confidence']))
            todo = next(t for t in st['todos'] if t.get('counter'))
            need = max(todo['qty'] or 0, todo['counterMax'] or 0)
            assert need == len(npcs), (qid, need, len(npcs), 'need != number of NPCs')
            items = [dict(eventItemId=iv['eventItemId'], name=next(m for m in scenes['interactions'] if m['tradeItems'])['tradeItems'][0]['name'])]
            trade_row = dict(seq=spec['seq'], mode='per-npc', counter=todo['counter'], need=need, itemVar=iv['var'], npcs=npcs,
                             basis='definitions-e25d.json step %d targetEnpc + ToDo %s; scenes/%d.json item-hand-over interactions' % (spec['seq'], todo['counter'], qid))
            patch = None
        else:
            assert st['type'] == 'report' and spec['npc'] in [n['enpcBaseId'] for n in st['targetEnpc']], (qid, st['type'])
            it = next(m for m in scenes['interactions'] if m['sequence'] == spec['seq'] and m['actor']['id'] == spec['npc'])
            assert spec['afterScene'] in [sc['scene'] for sc in it['scenes']] and spec['tradeScene'] not in [sc['scene'] for sc in it['scenes']], qid
            if 'sceneFrom' in spec:
                fseq, factor = spec['sceneFrom']
                src = next(m for m in scenes['interactions'] if m['sequence'] == fseq and m['actor']['id'] == factor)
                record = copy.deepcopy(next(sc for sc in src['scenes'] if sc['scene'] == spec['tradeScene']))
                assert record['role'] == 'item-hand-over' and record['handsOverItems'], qid
                items = [dict(eventItemId=t['eventItemId'], name=t['name']) for t in src['tradeItems']]
                record['label'] = 'copied from scenes/%d.json seq %d actor %d (trade-multi scenePatch; the source interaction is unchanged)' % (qid, fseq, factor)
            else:
                assert any(u['scene'] == spec['tradeScene'] and u['role'] == 'item-hand-over' for u in scenes['unusedScenes']), qid
                summ = next(s for s in msq[qid]['scenesSummary'] if s['scene'] == spec['tradeScene'])
                assert summ.get('npcTrade'), (qid, summ)
                record = dict(scene=spec['tradeScene'], role='item-hand-over', returns=[], isCutscene=False, cutscenes=[], fadeOutWithoutFadeIn=False,
                              hasFade=False, handsOverItems=True, startsQuestBattle=None, speakers=[], talkLines=summ.get('talkLines', 0), offer=False,
                              accepted=False, reward=False, completed=False, empty=False,
                              label='NEW record (trade-multi scenePatch): unusedScenes role item-hand-over + msq-arr.json scenesSummary npcTrade')
                items = lua_items(msq[qid])
            assert [i['eventItemId'] for i in items] == [iv['eventItemId']], (qid, items, iv)
            npcs = [dict(enpc=spec['npc'], name=it['actor']['name'], tradeScene=spec['tradeScene'], afterScene=spec['afterScene'], perTrade=spec['perTrade'],
                         placed=placed(next(n['territoryId'] for n in st['targetEnpc'] if n['enpcBaseId'] == spec['npc']), spec['npc']), confidence='INFERRED')]
            trade_row = dict(seq=spec['seq'], mode='single', counter=None, need=1, itemVar=iv['var'], npcs=npcs,
                             basis='report trade of quantity %d (spec A-2); the reward scene\'s complete op ends the quest' % spec['perTrade'])
            patch = [dict(seq=spec['seq'], actorId=spec['npc'],
                          playPlan=[dict(scene=spec['tradeScene'], playAfter=None, when=None),
                                    dict(scene=spec['afterScene'], playAfter=spec['tradeScene'],
                                         when=dict(returnIndex=0, op='==', value=1, meaning='hand-over confirmed (INFERRED link, trade-multi)'))],
                          scenes=[record], tradeItems=[dict(define='ITEM0', eventItemId=i['eventItemId'], name=i['name']) for i in items],
                          basis=spec['status'])]
        seeds = []
        for seq, count, basis in SEEDS[qid]:
            v = item_var(scenes, seq)
            assert v is not None and v['eventItemId'] == iv['eventItemId'], (qid, seq)
            seeds.append(dict(seq=seq, var=v['var'], count=count, basis=basis))
        rows.append(dict(questId=qid, name=q['name'], status=spec['status'],
                         evidence='definitions-e25d.json + scenes/%d.json (client-lua-static eventItemVars)' % qid,
                         trial=bool(spec.get('trial')), items=items, trades=[trade_row], seeds=seeds, scenePatch=patch))
        if spec.get('trial'):
            t = copy.deepcopy(q)
            t.pop('gates', None)
            t.update(needsTestGrant=[p for p in t['requirements']['previous'] if p not in listed], order=-1,
                     prerequisitesInList=all(p in listed for p in t['requirements']['previous']))
            assert set(t) == set(shape), (qid, sorted(set(t) - set(shape)), sorted(set(shape) - set(t)))
            assert all(not s.get('kills') for s in t['steps']), qid
            t = {k: t[k] for k in shape}
            t['capabilities'] = list(t['capabilities']) + [TOKEN]
            closed = [c for c in t['capabilities'] if c not in SERVED]
            t['trial'] = {
                'switch': 'OF_QUEST_TRIAL',
                'status': 'TRIAL (E27-handover), not part of playable.json; engineering data, nothing was played in the client',
                'order': 'generated (definitions-e25d.json as is; order-dp / structure bindings are INFERRED)',
                'source': 'definitions-e25d.json quest object, unchanged except the playable.json list keys and the closed token %s' % TOKEN,
                'capabilities': closed,
                'capabilitySwitches': {c: CAP_SWITCH[c] for c in closed},
                'unverified': ['the quest is offered only with %s=1 and OF_QUEST_ALLOW_HANDOVER=1 (token %s)' % (SWITCH, TOKEN),
                               'trade window carrier (cancel [] / confirm [1] measured only for the intro NpcTrade of 66104)',
                               'event-item display from the seeded nibbles; one item per trade'],
                'pilot': spec['status'],
            }
            if qid == 65856:
                cookie = runpy.run_path(os.path.join(ROOT, 'work', 'codex', 'takeover3', 'arr-uldah', 'cookie_trial.py'))
                files[os.path.join(Q, 'trial', 'scenes', '65856.json')] = cookie['upgrade'](t)
            files[os.path.join(Q, 'trial', '%d.json' % qid)] = t
    files[OUT] = {
        'schema': 1,
        'status': 'E27-handover TRIAL data (switch %s=1 on both sides, default off; needs OF_QUEST_ALLOW_HANDOVER=1 and OF_SCENES_NEW=1). '
                  'Engineering data: nothing was played in the client.' % SWITCH,
        'generatedBy': 'work/e26/tools/build_trade_multi.py',
        'token': TOKEN,
        'quests': rows,
        'blocked': blocked,
    }
    return files


def lua_items(m):
    """client-lua-static event items of a msq-arr.json quest record (luaEventItems of any step)."""
    out = []
    for st in m.get('steps', []):
        for x in st.get('luaEventItems') or []:
            if x['eventItemId'] not in [o['eventItemId'] for o in out]:
                out.append(dict(eventItemId=x['eventItemId'], name=x['name']))
    return out


def text(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=1) + '\n').replace('\n', '\r\n')


if __name__ == '__main__':
    built = build()
    outs = {p: text(o) for p, o in built.items()}
    for b in built[OUT]['blocked']:
        print('%d blocked: %s' % (b['questId'], b['why']))
    if '--check' in sys.argv:
        bad = 0
        for p, t in sorted(outs.items()):
            try:
                with open(p, encoding='utf-8', newline='') as f:
                    same = f.read() == t
            except OSError:
                same = False
            print('%s %s' % ('up to date' if same else 'DIFFERS', os.path.relpath(p, ROOT).replace('\\', '/')))
            bad += not same
        sys.exit(1 if bad else 0)
    for p, t in sorted(outs.items()):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(t)
        print('wrote %s' % os.path.relpath(p, ROOT).replace('\\', '/'))
