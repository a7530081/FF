"""Three envoy routes. Candidate interactions for isolated replay, never registered at startup."""
from copy import deepcopy
import re


def project(doc, script, quest):
    qid = quest['questId']
    if qid not in (66043, 66064, 66082) or doc['questId'] != qid or script['questId'] != qid:
        raise ValueError('envoy sources disagree')
    scenes = {r['scene']: r['steps'] for r in script['scenes']}
    steps = {r['seq']: r for r in quest['steps']}
    defs = script['defines']
    recipients = {}
    for row in script['hooks']['GetNpcTradeItemInfo']['steps']:
        if not row.get('condition'):
            continue
        gate = re.search(r'p2 == SEQ_(5|FINISH) and p3 == (ACTOR\d+)$', row['condition'])
        if not gate:
            raise ValueError('envoy trade gate changed')
        seq = 5 if gate[1] == '5' else 255
        token = 'ITEM0' if seq == 5 else 'ITEM1'
        if seq in recipients or row['args'] != [dict(expr='{1={1=%s, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]' % token)]:
            raise ValueError('envoy trade amount changed')
        recipients[seq] = (defs[gate[2]]['value'], token, defs[token]['value'])

    def scene(n, role):
        methods = {x['method'] for x in scenes[n]}
        required = {'confirm': {'YesNo','CancelEventScene'}, 'item-hand-over': {'NpcTrade'},
                    'cutscene': {'PlayCutScene'}, 'talk': {'Talk'}, 'reward': {'QuestReward','QuestCompleted'}}
        if not methods.issuperset(required[role]):
            raise ValueError('envoy scene changed: %s' % n)
        cuts = [dict(id=c) for x in scenes[n] for c in x.get('cutsceneIds', [])]
        return dict(scene=n, role=role, isCutscene=bool(cuts), cutscenes=cuts, handsOverItems=role=='item-hand-over',
                    reward=role=='reward', startsQuestBattle=None)

    result = deepcopy(doc)
    for seq, start in ((2,4),(3,7),(5,16),(6,24),(7,29),(255,42)):
        step = steps[seq]
        boarding = seq in (3,7)
        if boarding:
            point, = [p for p in step['targetEobj'] if p.get('levelRow')]
            actor = point['eobjId']
        else:
            target, = step['targetEnpc']
            actor = target['enpcBaseId']
        row, = [r for r in result['interactions'] if r['sequence']==seq and r['actor']['id']==actor]
        items = []
        if seq in (5,255):
            recipient, token, item = recipients[seq]
            if recipient != actor:
                raise ValueError('envoy recipient changed')
            items = [dict(define=token, eventItemId=item)]
            roles = ['item-hand-over','talk','cutscene'] + (['reward'] if seq==255 else [])
        else:
            roles = ['confirm','cutscene'] if boarding else ['confirm']
        parts = [scene(start+i, role) for i, role in enumerate(roles)]
        plan = [dict(scene=start+i, playAfter=start+i-1 if i else None,
                     when=dict(returnIndex=0, op='==', value=1) if i==1 else None) for i in range(len(parts))]
        row.update(scenes=parts, headScene=start, playPlan=plan, handsOverItems=bool(items), tradeItems=items,
                   hasCutscene=any(s['isCutscene'] for s in parts), needsFadeOrZoneMove=boarding,
                   startsQuestBattle=None, completesStep=not boarding, confidence='order-dp',
                   nextSequenceOnComplete=None if boarding or seq==255 else seq+1,
                   basis=['INFERRED: paired city route; explicit confirmation in offline replay only'])
        if boarding:
            row['pendingArrival'] = dict(levelRow=point['levelRow'], origin=point['territoryId'],
                                         destination=steps[seq+1]['targetEnpc'][0]['territoryId'])
        if seq==5:
            row['stepType']='deliver-item'
    result['readiness']=dict(mappedForPlay=False, mappedButUnconfirmed=True)
    return result
