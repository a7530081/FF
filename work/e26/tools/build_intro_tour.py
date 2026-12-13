"""E26-intro: build data/original-client/quests/intro-tour.json (switch OF_QUEST_INTRO=1, default off).

Reads only project files (no game install, no network):
  data/story/scenes/<id>.json                 the client Lua of each quest as a scene map (defines, hooks, scenes)
  data/original-client/quests/playable.json   issuer / receiver / step target NPCs and ToDo rows (client-sheet)
  data/original-client/npcs/<T>.json          the aetheryte layout instance of each city

Labels used in the output (never client behaviour, nothing here was run in the client):
  MEASURED-static  read from the files above (ToDo nibble per target from IsAcceptEvent, aetheryte id, ITEM0, Gridania scene numbers
                   from its SEQ_n defines, accept scene 50 of Ul'dah / Gridania from SEQ_0_ACTOR0_LQ)
  INFERRED         the seq-1 scene numbers of Ul'dah and every scene number of Limsa (no SEQ_n defines: bound by scene content,
                   see SCENES below), the scene order, every scene flag, the NpcTrade answer shape
  OPEN             needs the client (work/e26/live/intro.md)

Usage: python -B work/e26/tools/build_intro_tour.py [--check]   (--check: exit 1 when the file on disk differs)
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
OUT = os.path.join(ROOT, 'data', 'original-client', 'quests', 'intro-tour.json')

# quest ids of the seven listed variants (playable.json capability "attune"); 65645 (Limsa ACN) is not in playable.json and is not built
CITIES = {
    'uldah': dict(quests=[66104, 66105, 66106], cityTerritory=130),
    'gridania': dict(quests=[65621, 65659, 65660], cityTerritory=132),
    'limsa': dict(quests=[65644], cityTerritory=128),
}
# scene plan per city. Gridania: its SEQ_n defines (checked in derive()). Ul'dah / Limsa: bound by content (checked in derive()):
#   aetheryte = [the Wait-only scene, the scene with ScreenImage], guild = the Talk-only scene of the guild NPC's speaker,
#   trade = the scene with NpcTrade, tradeOk = the scene after it, accept = the scene with QuestAccepted, report = the one with QuestReward
SCENES = {
    'uldah': dict(offer=0, accept=50, aetheryte=[1, 2], guild=[3], trade=4, tradeOk=[5], tradeCancel=[], report=8),
    'gridania': dict(offer=0, accept=50, aetheryte=[51, 1], guild=[2], trade=3, tradeOk=[100], tradeCancel=[99], report=5),
    'limsa': dict(offer=0, accept=1, aetheryte=[2, 3], guild=[6], trade=4, tradeOk=[5], tradeCancel=[], report=7),
}
SCENE_LABEL = {
    'uldah': 'accept 50 MEASURED-static (define SEQ_0_ACTOR0_LQ); scenes 1-5 and 8 INFERRED from scene content',
    'gridania': 'MEASURED-static (defines SEQ_0_ACTOR0_LQ, SEQ_1_ACTOR1, SEQ_1_ACTOR1_WAIT, SEQ_1_ACTOR2, SEQ_1_ACTOR3, SEQ_1_ACTOR3_NPCTRADEOK, SEQ_1_ACTOR3_NPCTRADENO, SEQ_2_ACTOR4)',
    'limsa': 'INFERRED from scene content (the Lua has no SEQ_n defines)',
}


def load(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return json.load(f)


def accept_nibbles(story):
    """IsAcceptEvent: {define name of the target: UI8 counter} for the seq-1 targets ("... p3 == X and 1 <= p1:GetQuestUI8xx(...)")."""
    out = {}
    for st in story['hooks']['IsAcceptEvent']['steps']:
        m = re.search(r'p3 == (\w+) and 1 <= p1:GetQuest(UI8[A-F][LH])\(', st.get('condition') or '')
        if m and 'SEQ_1' in st['condition']:
            out[m.group(1)] = m.group(2)
    return out


def methods(story, scene):
    sc = next(s for s in story['scenes'] if s['scene'] == scene)
    return [x.get('method') for x in sc['steps']]


def fade_out_last(story, scene):
    fades = [m for m in methods(story, scene) if m in ('FadeIn', 'FadeOut')]
    return bool(fades) and fades[-1] == 'FadeOut'


def derive(playable, npc_docs):
    quests = {q['questId']: q for q in playable['quests']}
    rows = []
    for city, c in CITIES.items():
        plan = SCENES[city]
        for qid in c['quests']:
            q, story = quests[qid], load('data/story/scenes/%d.json' % qid)
            d = {k: v.get('value') for k, v in story['defines'].items()}
            nib = accept_nibbles(story)
            seq1 = next(s for s in q['steps'] if s['seq'] == 1)
            todo = {t['index']: t for t in seq1['todos']}
            # the aetheryte target: AETHERYTE0 (Ul'dah, Limsa) or the actor define whose value is an Aetheryte row, not an ENpc (Gridania ACTOR1 = 2)
            a_def = 'AETHERYTE0' if 'AETHERYTE0' in d else next(k for k in nib if k.startswith('ACTOR') and d[k] < 1000000)
            aid = d[a_def]
            inst = next(a for a in npc_docs[city]['aetherytes'] if a['aetheryteId'] == aid)
            targets = {n['enpcBaseId']: n for n in seq1['targetEnpc']}
            by_counter = {nib[k]: d[k] for k in nib if k != a_def}                 # counter -> ENpc base id
            # merchant = the target the trade scene's ToDo names (ToDo text carries that NPC's name, client-sheet); guild = the other one
            merchant_id = next(i for i, n in targets.items() if any(n['name'] in t['text'] for t in todo.values()))
            guild_id = next(i for i in targets if i != merchant_id)
            counter_of = {v: k for k, v in by_counter.items()}
            assert set(by_counter.values()) == set(targets), (qid, by_counter, list(targets))
            assert todo[0]['counter'] == nib[a_def], (qid, 'aetheryte ToDo counter')
            item_counter = re.search(r'GetQuest(UI8[A-F][LH])', json.dumps(story['hooks']['GetEventItems']['steps'][1])).group(1)
            assert 'SEQ_1' in story['hooks']['GetEventItems']['steps'][1]['condition']
            # scene content checks behind the plan
            assert 'QuestOffer' in methods(story, plan['offer']) and 'QuestAccepted' in methods(story, plan['accept']), qid
            assert methods(story, plan['aetheryte'][0]) == ['Wait', 'return'] and 'ScreenImage' in methods(story, plan['aetheryte'][1]), qid
            assert 'NpcTrade' in methods(story, plan['trade']) and 'QuestReward' in methods(story, plan['report']), qid
            assert 'Talk' in methods(story, plan['guild'][0]) and 'NpcTrade' not in methods(story, plan['guild'][0]), qid
            if city == 'gridania':
                assert (d['SEQ_0_ACTOR0_LQ'], [d['SEQ_1_ACTOR1_WAIT'], d['SEQ_1_ACTOR1']], [d['SEQ_1_ACTOR2']], d['SEQ_1_ACTOR3'], [d['SEQ_1_ACTOR3_NPCTRADEOK']],
                        [d['SEQ_1_ACTOR3_NPCTRADENO']], d['SEQ_2_ACTOR4']) == (plan['accept'], plan['aetheryte'], plan['guild'], plan['trade'], plan['tradeOk'], plan['tradeCancel'], plan['report']), qid
            if city == 'uldah':
                assert d['SEQ_0_ACTOR0_LQ'] == plan['accept'], qid
            every = [plan['offer'], plan['accept']] + plan['aetheryte'] + plan['guild'] + [plan['trade']] + plan['tradeOk'] + plan['tradeCancel'] + [plan['report']]

            def npc(i):
                n = targets[i]
                return dict(enpcBaseId=i, name=n['name'], territoryId=n['territoryId'], counter=counter_of[i])
            rows.append(dict(
                questId=qid, nativeId=q['nativeId'], name=q['name'], city=city, startClassJobId=q['requirements']['startClassJobId'],
                issuer=dict(enpcBaseId=q['issuer']['enpcBaseId'], name=q['issuer']['name'], territoryId=q['issuer']['territoryId']),
                receiver=dict(enpcBaseId=q['receiver']['enpcBaseId'], name=q['receiver']['name'], territoryId=q['receiver']['territoryId']),
                aetheryte=dict(aetheryteId=aid, instanceId=inst['instanceId'], territoryId=npc_docs[city]['territory'], counter=nib[a_def], define=a_def),
                guild=npc(guild_id), merchant=npc(merchant_id),
                item=dict(eventItemId=d['ITEM0'], counter=item_counter),
                scenes=dict(plan), sceneLabel=SCENE_LABEL[city],
                lastFadeIsFadeOut=sorted(s for s in set(every) if fade_out_last(story, s)),
            ))
    return rows


def build():
    playable = load('data/original-client/quests/playable.json')
    # the city aetheryte stands in the main city territory or its second half (Limsa lower decks 129)
    npc_docs = {}
    for city, terrs in (('uldah', (130, 131)), ('gridania', (132, 133)), ('limsa', (128, 129))):
        want = {'uldah': 9, 'gridania': 2, 'limsa': 8}[city]
        for t in terrs:
            doc = load('data/original-client/npcs/%d.json' % t)
            if any(a['aetheryteId'] == want for a in doc['aetherytes']):
                npc_docs[city] = doc
    rows = derive(playable, npc_docs)
    return dict(
        schema=1,
        switch='OF_QUEST_INTRO',
        builtBy='work/e26/tools/build_intro_tour.py',
        status='engineering data for a default-off switch; nothing here was accepted by the client',
        labels={
            'MEASURED-static': 'counter (ToDo nibble) per target, aetheryte id and layout instance, event item, NPC ids / names / territories; Gridania scene numbers; accept scene 50 of Ul\'dah',
            'INFERRED': 'Ul\'dah seq-1 scene numbers, every Limsa scene number, the scene order, scene flags (0), the NpcTrade answer [1, ...] = handed over',
            'OPEN': 'handler the client sends for the aetheryte at seq 1, NpcTrade answer carrier (M2), whether a scene whose last fade is a FadeOut returns the screen with flags 0 (M3)',
        },
        itemRule='the event item count the client reads at seq 1 is the item counter (GetEventItems): 1 after accept, 0 after the hand-over',
        sceneFlags={},
        sceneFlagsNote='optional {"<questId>:<scene>": flags}; default 0 for every scene (INFERRED). OF_QUEST_INTRO_FADE_FLAGS=<int> overrides the scenes of lastFadeIsFadeOut that this module plays',
        quests=rows,
    )


def text():
    return json.dumps(build(), ensure_ascii=False, indent=1) + '\n'


if __name__ == '__main__':
    t = text().replace('\n', '\r\n')
    if '--check' in sys.argv:
        with open(OUT, encoding='utf-8', newline='') as f:
            same = f.read() == t
        print('intro-tour.json %s' % ('up to date' if same else 'DIFFERS from the builder'))
        sys.exit(0 if same else 1)
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        f.write(t)
    print('wrote %s: %d quests' % (OUT, len(build()['quests'])))
