"""Static evidence only. Read bounded TC rows, reference route and callback bytes. No script execution."""
from pathlib import Path
import json
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
HAND = HERE.parents[1] / 'expansion-handoff'
sys.path.insert(0, str(HAND / 'duty-batch'))
import verify as batch


def collect():
    if not __debug__:
        raise RuntimeError('assertions required')
    origin = batch.module(HAND / 'short-main')
    native = origin.u.native
    n, t, q, line, ref, ops, tab, seqs, digest = next(origin.sources([67137]))
    assert n == 67137 and t['Name'] == q['name'] == ref['name_tc'] == '永恆的光輝'
    assert line == 1602 and digest == '204c0c370eb8628a678a0b325db0fb631c7cb3d6eb41695c76635fc91681b5a9'
    assert not q['enabled'] and [r['seq'] for r in q['steps']] == [0,1,2,3,4,5,255]
    prior = [v for key,v in t.items() if key.startswith('PreviousQuest[') and v]
    assert prior == q['requirements']['previous'] == [67136] and t['PreviousQuestJoin'] == 1
    assert q['requirements']['previousJoin'] == 'all' and q['level'] == t['ClassJobLevel[0]'] == 51
    assert t['ClassJobCategory0'] == q['requirements']['categoryId'] == 142
    assert (t['GilReward'],t['ExpFactor']) == (1753,400) == (q['rewards']['gil'],q['rewards']['expFactor'])
    assert not q['rewards']['items'] and not q['rewards']['systemRewards']
    options = q['rewards']['optionalItems']
    assert [v for key,v in t.items() if key.startswith('OptionalItemReward[') and v] == [
        x['itemId'] for x in options] == [10982,11006,11030,11054,11078]
    for i, item in enumerate(options):
        assert item['count'] == t[f'OptionalItemCountReward[{i}]'] == 1
        assert item['hq'] is t[f'OptionalItemIsHQReward[{i}]'] is True
    base = native('EventSystemDefine',{428})[428]
    assert base['Column0'] == 'BASE_ID_TERRITORY_TYPE' and base['Column1'] == 5020000
    assert [tab[f'TERRITORYTYPE{i}'] for i in range(3)] == [460,145,212]
    locations = [5852835,5852835,8278995,5855012,5855113,5961678,5853022]
    assert [t['IssuerLocation']] + [t[f'TodoParams[{i}].ToDoLocation[0]'] for i in range(6)] == locations
    assert t['IssuerStart'] == 1013028 and t['TargetEnd'] == 1013038
    lv = native('Level',set(locations)|{5856212,5855011,5852818,5889540})
    listeners = {x['slot']:x for x in ref['raw_listeners']}
    def listener(index,stage,actor):
        key = f'QuestListenerParams[{index}].'
        assert (t[key+'ActorSpawnSeq'],t[key+'Listener']) == (stage,actor)
        assert (listeners[index]['actor_spawn_seq'],listeners[index]['listener_raw']) == (stage,actor)
    ev = ops['IsAcceptEvent']
    route = []
    pcs = [8,68,122,131,167,227,278]
    slots = [None,6,12,13,16,23,31]
    for i, step in enumerate(q['steps']):
        stage, pc, slot, row = step['seq'], pcs[i], slots[i], locations[i]
        area = 145 if i < 5 else 212
        assert lv[row]['Territory'] == area
        symbol = 'SEQ_FINISH' if stage == 255 else f'SEQ_{stage}'
        assert ev[pc-3][3] == symbol and ev[pc-2] == ('EQ',0,6,7)
        if stage:
            assert seqs[symbol] == stage
        token = ev[pc][3]
        actor = base['Column1'] if token == base['Column0'] else tab[token]
        if slot is not None:
            listener(slot,stage,actor)
        gate = None
        if stage in (2,5):
            assert token == base['Column0'] and lv[row]['Type'] == 51 and lv[row]['Object'] == 0
            assert step['areaRows'] == [{'todoIndex':stage-1,'rows':[row]}] and step['type'] == 'unresolved'
            assert ev[pc+1:pc+5] == [('EQ',0,3,7),('JMP',0,295 if stage==2 else 233,0),
                                       ('LOADBOOL',7,1,0),('RETURN',7,2,0)]
            gate = 'territory-type event only; current arrival proof OPEN'
        else:
            assert lv[row]['Type'] == 8 and lv[row]['Object'] == actor
            assert any((a['enpcBaseId'],a['levelRow'],a['territoryId'])==(actor,row,area) for a in step['targetEnpc'])
            if stage != 255:
                assert ev[pc+3:pc+20] == [
                    ('LOADK',7,1,0),('SELF',8,1,'GetQuestUI8AL'),('MOVE',10,5,0),('CALL',8,3,2),
                    ('LE',0,7,8),('JMP',0,pc+11,0),('LOADBOOL',9,0,0),('RETURN',9,2,0),
                    ('SELF',9,1,'GetQuestBitFlag8'),('MOVE',11,5,0),('LOADK',12,1,0),('CALL',9,4,2),
                    ('EQ',1,9,False),('JMP',0,pc+18,0),('LOADBOOL',9,0,1),('LOADBOOL',9,1,0),('RETURN',9,2,0)]
                gate = 'AL < 1 and bit 1 false'
            else:
                assert ev[281:283] == [('LOADBOOL',7,1,0),('RETURN',7,2,0)]
        route.append(dict(stage=stage,pc=pc,slot=slot,token=token,listenerOrIssuer=actor,
                          levelRow=row,levelType=lv[row]['Type'],territory=area,gate=gate))
    assert tab['EOBJECT0'] == 2005430 and ev[89][3] == 'EOBJECT0'
    listener(7,1,2005430)
    assert tab['POPRANGE0'] == 5856212 and (lv[5856212]['Type'],lv[5856212]['Territory']) == (40,212)
    assert tab['QUESTBATTLE0'] == 106 and [x['questBattleId'] for x in q['questBattles']] == [106]
    battle = native('QuestBattle',{106})[106]
    assert [battle[k] for k in ('Quest','TimeLimit','LevelSync','QuestBattleScene')] == [67137,30,53,1]
    director = ops['IsAcceptDirectorResult']
    assert director[6:17] == [('GETTABLE',8,0,'SEQ_1'),('EQ',0,6,8),('JMP',0,15,0),('LOADK',8,1,0),
        ('GETTABLE',9,0,'DIRECTOR_RESULT_ID_QUEST_BATTLE_1'),('EQ',0,3,9),('JMP',0,15,0),
        ('LOADBOOL',9,1,0),('RETURN',9,2,0),('LOADBOOL',8,0,0),('RETURN',8,2,0)]
    scenes = {i:ops[f'OnScene{i:05d}'] for i in range(37)}
    assert scenes[8][0:6] == [('SELF',3,0,'YesNoQuestBattle'),('GETTABLE',5,0,'QUESTBATTLE0'),
        ('CALL',3,3,2),('EQ',0,3,False),('JMP',0,7,0),('SELF',4,0,'CancelEventScene')]
    assert scenes[34][25:28] == [('TEST',3,0,0),('JMP',0,29,0),('SELF',5,0,'QuestCompleted')]
    symbols = {'PlayCutScene','BindCharacter','CreateCharacter','YesNoQuestBattle','LoadMovePosition'}
    calls = [(number,i,op[3],tab[body[i+1][3]] if op[3] in symbols else None)
             for number,body in scenes.items() for i,op in enumerate(body)
             if op[0]=='SELF' and op[3] in symbols|{'QuestOffer','QuestAccepted','CancelEventScene','QuestReward','QuestCompleted'}]
    assert calls == [(0,6,'QuestOffer',None),(1,24,'QuestAccepted',None),(8,0,'YesNoQuestBattle',106),
         (8,5,'CancelEventScene',None),(9,4,'PlayCutScene',800),(15,5,'PlayCutScene',801),
         (15,8,'PlayCutScene',802),(16,0,'LoadMovePosition',5889540),(16,4,'BindCharacter',5855011),
         (16,12,'BindCharacter',5852818),(16,45,'CreateCharacter',1011896),(16,73,'CreateCharacter',1008181),
         (16,101,'CreateCharacter',1010832),(16,118,'CreateCharacter',1012450),(26,2,'PlayCutScene',803),
         (34,21,'QuestReward',None),(34,27,'QuestCompleted',None)]
    for key, obj, typ in [(5855011,1013070,8),(5852818,1013024,8),(5889540,0,5)]:
        assert (lv[key]['Object'],lv[key]['Type'],lv[key]['Territory']) == (obj,typ,145)
    aux = [(a['sequence'],a['interaction']) for a in ref['steps']]
    assert aux == [(0,'AcceptQuest'),(1,'SinglePlayerDuty'),(3,'Interact'),(4,'Interact'),(5,'UseItem'),
                   (5,'WalkTo'),(5,'Interact'),(255,'CompleteQuest')]
    return dict(quest=n,name=t['Name'],registered=False,live=False,mode='static-only',
                routeSource=origin.m.c.branch.ROUTES.name,routeLine=line,callbackSha256=digest,
                raw=batch.read(HAND/'objective-args/sources.json')[str(n)]['raw'],
                previous=prior,level=51,category=142,route=route,referenceOnly=aux,
                battle=dict(id=106,levelSync=53,timeLimit=30,scene=1,territoryParameter=460,
                            resultSymbol=director[10][3],resultSequence=1),
                alternate=dict(stage=1,slot=7,object=2005430,pc=89),popRange=5856212,
                sceneCalls=calls,nonEmptyScenes=[i for i,r in scenes.items() if len(r)>1],
                talkPcs={str(i):[j for j,x in enumerate(r) if x[0]=='SELF' and x[3]=='Talk']
                         for i,r in scenes.items() if any(x[0]=='SELF' and x[3]=='Talk' for x in r)},
                gil=1753,expFactor=400,optionalItems=options,
                open=['actual scene dispatch and branch selection','QB106 entry, victory and return ticket',
                      'current territory arrival proof for stages 2 and 5','HQ selection and settlement'])


if __name__ == '__main__':
    output = HERE/'evidence.json'
    result = json.dumps(collect(), ensure_ascii=False, indent=2)+'\n'
    if sys.argv[1:] == ['--write']:
        assert output.resolve()==output and (not output.exists() or output.stat().st_nlink == 1)
        output.write_bytes(result.encode('utf8'))
    elif sys.argv[1:]:
        raise SystemExit('expected --write or no arguments')
    assert output.read_text(encoding='utf8') == result
    print('PASS 67137: 7 stages, 37 scene callbacks, 2 territory events, 5 HQ choices. Static only.')
