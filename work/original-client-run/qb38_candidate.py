"""Offline-only 66087 route hypothesis. Never register the quest or alter the supplied map."""
from copy import deepcopy


def candidate(doc, script, lane):
    if (doc['questId'], script['questId'], lane['questId']) != (66087,)*3:
        raise ValueError('wrong quest')
    listeners = [(x['actorSpawnSeq'], x['listener']) for x in lane['listenersRaw']]
    scenes = {x['scene']: x['steps'] for x in script['scenes']}
    actors = script['defines']
    point, = lane['definition']['steps'][2]['targetEobj']
    if not (listeners[1:5] == [(1, 1004002), (2, 2001427), (2, 1004002), (3, 5020000)]
            and (point['eobjId'], point['territoryId'], point['levelRow']) == (2001427, 141, 3978247)
            and (actors['ACTOR2']['value'], actors['EOBJECT0']['value'], actors['QUESTBATTLE0']['value']) == (1004002, 2001427, 38)
            and actors['CUT_SCENE_QIB_AFTER_01']['value'] == 196
            and any(x['method'] == 'NpcTrade' for x in scenes[4])
            and any(x['method'] == 'YesNoQuestBattle' for x in scenes[8])
            and any(x['method'] == 'FadeOut' and x['condition'] == 'ret#0' for x in scenes[8])
            and any(x.get('speakerKey') == 'OWYNE' for x in scenes[9])
            and any(x.get('cutsceneIds') == [196] for x in scenes[10])):
        raise ValueError('review QB38 source changes')
    data = deepcopy(doc)
    rows = {(x['sequence'], x['actor']['id']): x for x in data['interactions']}
    trade, wait, reminder = rows[1, 1004002], rows[2, 2001427], rows[2, 1004002]
    if [[s['scene'] for s in x['scenes']] for x in (trade, wait, reminder)] != [[4, 5, 8], [9], [10]]:
        raise ValueError('review QB38 alignment')
    prompt = trade['scenes'].pop()
    if prompt['startsQuestBattle']['questBattleId'] != 38 or trade['tradeItems'][0]['eventItemId'] != 2000398:
        raise ValueError('review QB38 item and prompt')
    trade.update(playPlan=trade['playPlan'][:2], startsQuestBattle=None, needsFadeOrZoneMove=False,
                 basis=['structure:trade', 'candidate:stop-after-briefing'])
    after, = reminder['scenes']
    for it, scene, clue in ((reminder, wait['scenes'][0], 'speaker OWYNE'),
                            (wait, prompt, 'sequence 2 objective 3978247')):
        it.update(headScene=scene['scene'], scenes=[scene], hasCutscene=False,
                  playPlan=[dict(scene=scene['scene'], playAfter=None, when=None)],
                  needsFadeOrZoneMove=scene['fadeOutWithoutFadeIn'], startsQuestBattle=scene['startsQuestBattle'],
                  confidence='order-dp', basis=['INFERRED: '+clue], completesStep=False, nextSequenceOnComplete=None)
    # The duty listener has no established playback carrier. Never play 196 before a win.
    data['pendingAfterWin'] = dict(scene=after, sequence=3, status='OPEN')
    data['readiness'] = dict(mappedForPlay=False, mappedButUnconfirmed=True, stepsWithoutMapping=[3])
    return data
