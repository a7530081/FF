"""Build the isolated SubSea117 trial. No changes to the original scene alignment."""
from copy import deepcopy
import json
from pathlib import Path

root = Path('data/original-client/quests')
def read(path):
    return json.loads((root/path).read_bytes())

q = read('e27-gap-data-1/65950.json')
doc = read('scenes/65950.json')
story = read('../../story/scenes/65950.json')
msq = read('../../story/msq/quests/65950.json')
qb = read('../quest-battles/24.json')
assert q['questId'] == doc['questId'] == story['questId'] == qb['quest']['id'] == 65950
assert q['requirements']['previous'] == [65949] and q['level'] == 14
assert qb['entry']['basis'] == ['weak:battle-prompt-by-proximity']
assert qb['territory']['territoryTypeIds'] == [249] and qb['questBattleId'] == 24
assert [s['seq'] for s in q['steps']] == [0,1,2,3,4,255]
offer, guards, pirate, report, aftermath, reward = q['steps']
listeners = {s['seq']:s['listeners'] for s in msq['objectives']['sequences']}
assert [[(a['id'],a['role']) for a in listeners[n]] for n in (2,3,4)] == [
    [(1002651,'area-target')], [(1002237,'target'),(2001730,'present')], [(1002238,'target')]]
assert listeners[3][1]['todoIndex'] == 255
hooks = story['hooks']
gates = [s.get('condition','') for s in hooks['IsAcceptEvent']['steps'] if s['args']==[False]]
assert any('SEQ_3' in c and 'p3 == ACTOR0 and 1 <= p1:GetQuestUI8AL' in c for c in gates)
assert any('SEQ_3' in s.get('condition','') and 'EOBJECT0' in s['condition'] and s['args']==[False]
           for s in hooks['IsTargetingPossible']['steps'])
decoded = {s['scene']:s['steps'] for s in story['scenes']}
assert any(s['method']=='WalkOut' for s in decoded[3])
assert [(n,s['args']) for n,ss in decoded.items() for s in ss if s['method']=='YesNoQuestBattle'] == [
    (4,[{'define':'QUESTBATTLE0'}])]
assert all(s['method']=='return' for n in (5,6) for s in decoded[n])
assert any(s.get('speakerKey')=='AHTBYRM' for s in decoded[7])
assert any(s['method']=='QuestReward' for s in decoded[8])

# Read the actual gates. Both guards are required, in either order.
variables, = [v for v in read('quest-vars.json')['quests'] if v['questId']==65950]
row, = [s for s in variables['seqs'] if s['seq']==1]
assert row['kind']=='per-target' and row['status']=='ok'
assert [(x['id'],x['var'],x['threshold']) for x in row['targets']] == [
    (1002229,'UI8AL',1),(1002240,'UI8BH',1)]
assert [i['actorId'] for i in guards['interactions']] == [1002229,1002240]
assert [a['id'] for a in listeners[1]] == [1002229,1002240]
guards['todos'][0]['qty'] = 2
npc, = [n for n in read('../npcs/135.json')['npcs'] if n['enpcBaseId']==1002651 and n['instanceId']==3961746]
assert npc['levelRow']['territory']==135 and npc['levelRow']['row']==3961746 and 65950 in npc['spawn']['questIds']
pirate['type'] = 'talk'
pirate['targetEnpc'][0].update(territoryId=135,levelRow=3961746,position=npc['position'],evidence='client-sheet')

# Only the captain is a selectable report target. The prompt is inferred from the
# journal transition and sole battle handler, not from a captured server opcode.
rows = {i['headScene']:i for i in doc['interactions']}
first, prompt = rows[3]['scenes']
assert first['scene']==3 and prompt['scene']==4 and prompt['startsQuestBattle']['questBattleId']==24
assert report['targetEnpc'][0]['enpcBaseId']==1002237 and report['targetEnpc'][0]['levelRow']==3766655
captain, = [i for i in report['interactions'] if i['actorId']==1002237]
captain.pop('e27',None)
report['interactions'] = [captain]
report['targetEobj'] = []
rows[4] = deepcopy(rows[3])
rows[4].update(sequence=3,actor=dict(id=1002237,name=captain['actorName'],define='ACTOR0',
                                    listenerKind='npc',listenerRow=3,condition=[0,0]))
for step, scene, next_seq in [(pirate,first,3),(report,prompt,254)]:
    head = scene['scene']
    row = rows[head]
    for key in ('e25cPrevious','e25cCompletesBy','alignCost'):
        row.pop(key,None)
    row.update(stepType='talk',scenes=[scene],nextSequenceOnComplete=next_seq,
               basis=['TC objective listener, journal, targetability and sole battle prompt'],
               label='INFERRED trial alignment; no live scene measurement')
    for obj in (row,step['interactions'][0]):
        obj.update(headScene=head,confidence='order-exact',completesStep=True,
                   startsQuestBattle=scene['startsQuestBattle'],playPlan=[dict(scene=head,playAfter=None,when=None)])
for step in q['steps']:
    step['scenes'] = []
    for act in step['interactions']:
        row = rows[act['headScene']]
        assert row['actor']['id']==act['actorId'] and row['sequence']==step['seq']
        step['scenes'].extend({k:s[k] for k in ('scene','offer','accepted','reward','completed')} for s in row['scenes'])
# Sequence 254 is host-only and must not be treated as a client journal stage.
battle = dict(seq=254,type='quest-battle',questBattleId=24,targetEnpc=[],targetEobj=[],todos=[],kills=[],
              scenes=[],interactions=[],areaRows=[],journalText=report['journalText'])
q['steps'].insert(4,battle)
q.pop('e27')
q.pop('gates')
q.update(questBattles=[],capabilities=['quest-battle'],sceneMapFile='trial/scenes/65950.json',
         trial=dict(order='INFERRED',source='SubSea117 objective listeners, journal and decoded event handlers',
                    unverified=['prompt timing at the captain','battle result transition','enemy names and staging']))
doc['interactions'] = [rows[n] for n in (0,1,2,3,4,7,8)]
doc['noScene'] = []
doc['unusedScenes'] = [dict(scene=n,role='empty-handler') for n in (5,6)]
doc['readiness'] = dict(stepsWithoutMapping=[],stepsWithOrderDpOnly=[],mappedForPlay=False,mappedButUnconfirmed=True)
doc.pop('e25cStaticRefinement',None)
doc['override'] = dict(trial=True,source='INFERRED scene 4 at ACTOR0, not on pirate departure',internalBattleSequence=254)
for path,obj in [('trial/65950.json',q),('trial/scenes/65950.json',doc)]:
    (root/path).write_bytes((json.dumps(obj,ensure_ascii=False,indent=1)+'\n').encode())
