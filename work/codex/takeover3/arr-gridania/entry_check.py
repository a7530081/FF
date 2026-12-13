"""Read-only QB11 / QB35 data checks, no instance output or host code."""
from pathlib import Path
import ast
import json
import sys

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'work/quest-data'))
import common as C
if not __debug__: raise RuntimeError('Assertions required')

def read(name):
    return json.loads((ROOT/'data/original-client'/name).read_bytes())

def pos(row):
    return [round(row[k],3) for k in 'XYZ']

def run():
    code=ast.parse((ROOT/'work/e26/tools/build_qb_bindings.py').read_text(encoding='utf-8'))
    for a in code.body:
        if isinstance(a,ast.Assign) and getattr(a.targets[0],'id',None) in ('BATTLES','PROMPT_CLUES','PLAN_SECTION'):
            assert not set(ast.literal_eval(a.value)).intersection([11,35]),a.targets[0].id
    instances=read('quest-battles/instance-bindings.json')['battles']
    assert not any(b['questBattleId'] in [11,35] or b['questId'] in [65981,66079] for b in instances)
    tt=C.rd('TerritoryType')
    qbs=C.rd('QuestBattle')
    cfcs=C.rd('ContentFinderCondition')
    names=C.S.read(C.EXD,'BNpcName',None)
    levels=C.rd('Level')
    qs=C.S.read(C.EXD,'Quest',C.SCHEMAS['Quest'],rows={65981,66079})
    assert not C.S.MISSING_PAGES
    print('Missing pages:',C.S.MISSING_PAGES[:5])
    defs={q['questId']:q for q in read('quests/definitions-e25d.json')['quests']}
    ov=read('quest-battles/blk-qb-enemies/enemy-bindings.json')['rows']
    for i,qid,t,cfc,host,lane in [(11,65981,233,296,148,1),(35,66079,252,332,134,2)]:
        plan=read(f'quest-battles/{i}.json')
        prev=read(f'quest-battles/e27-{lane}/qb-{i}.json')
        enc=read(f'encounters/e28-arr-qb/qb-{i}.json')
        q=defs[qid]
        field=read(f'npcs/{host}.json')
        tr,qr,cr=tt[t],qbs[i],cfcs[cfc]
        assert [k for k,v in tt.items() if v.get('QuestBattle')==i]==[t]
        assert tr['ContentFinderCondition']==cfc and cr['TerritoryType']==t==prev['territory']['territoryTypeId']
        assert plan['territory']['survey']['servedTerritoryId']==host
        assert tr['Bg']==tt[host]['Bg']==plan['territory']['survey']['bg']
        assert qr['Quest']==qid==plan['quest']['id'] and q['level']==plan['quest']['level']==5
        assert cr['ClassJobLevelSync']==qr['LevelSync']==prev['sheet']['levelSync']==9
        assert cr['ContentMemberType']==1 and qr['TimeLimit']==prev['sheet']['timeLimit']==30
        assert qr['QuestBattleScene']==prev['sheet']['questBattleScene']==1
        assert cr['Content']==i and cr['ContentLinkType']==5
        starts=[dict(levelRow=k,position=pos(r),yaw=round(r['Yaw'],4)) for k,r in sorted(levels.items())
                if r.get('Territory')==t and r.get('Type')==40]
        assert starts and starts==(prev['start']['popRange'] if i==11 else prev['enterInstance']['popRangeAll'])
        print('QB',i,t,cfc,cr['ShortCode'],starts)
        match=[r for r in ov if r['questBattleId']==i]
        by_key={(r['questBattleId'],r['levelRow'],r['param']):r for r in match}
        assert len(match)==len(by_key)
        for group,role in [('enemies','enemy'),('allies','ally')]:
            for e in plan[group]['layout']:
                row=by_key.pop((i,e['levelRow'],e['param']))
                lv=levels[e['levelRow']]
                assert lv['Object']==e['bnpcBaseId']==row['bnpcBaseId'] and lv['Territory']==t
                assert row['role']==role and row['status']=='bound' and row['nameplateCheck']=='OPEN'
                assert pos(lv)==row['position']==e['position']
                assert names[row['bnpcNameId']]['Column0']==row['name'] and row['name']
                nc=e.get('nameCandidate')
                if nc and nc.get('bnpcNameId'):
                    assert names[nc['bnpcNameId']]['Column0']==nc['displayNameTC']
        assert not by_key
        b,=read(f'quest-battles/instance-qb{i}.json')['battles']
        assert (b['questBattleId'],b['questId'],b['territoryTypeId'],b['cfc'],b['hostTerritoryId'])==(i,qid,t,cfc,host)
        assert (b['promptSeq'],b['battleSeq'])==(1,2)
        assert [(r['kind'],r['id']) for r in b['promptActors']]==[('eobj',2000953 if i==11 else 2001582)]
        assert all(b['start'][key]==value for key,value in starts[0].items())
        assert b['start']['others']==[dict(levelRow=r['levelRow'],position=r['position']) for r in starts[1:]]
        ref={r['levelRow']:r for r in match if r['role']=='enemy'}
        for enemy in b['enemies']:
            src=ref.pop(enemy['levelRow'])
            assert all(enemy[k]==src[k] for k in ('param','bnpcBaseId','bnpcNameId','position','name','matchLevel'))
            assert (enemy['bindingLevel'],enemy['status'],enemy['nameplateCheck'])==('data','bound','OPEN')
        assert not ref
        print('roles',[(r['role'],r['matchLevel']) for r in match if r['matchLevel']!='position'])
        assert q['issuer']==q['receiver']
        for a in [q['issuer']]+[e for s in q['steps'] for e in s['targetEobj']]:
            eid=a.get('enpcBaseId') or a['eobjId']
            lid=a['levelRow']
            lv=levels[lid]
            assert lv['Object']==eid and lv['Territory']==host and pos(lv)==a['position']
            present=any(v['instanceId']==lid and (v.get('enpcBaseId') or v.get('eobjBaseId'))==eid
                        for v in field['eobjs']+field['npcs'])
            print('target',eid,lid,present)
            assert present==(eid not in (2000953,2001194))
        accept,prompt,battle,*tail=q['steps']
        assert prompt['seq']==plan['entry']['questSequence']==1 and prompt['type']=='interact-eobj'
        a=prompt['interactions'][0]
        assert a['actorId']==plan['entry']['actor']['id']==prompt['targetEobj'][0]['eobjId']
        assert a['headScene']==plan['entry']['promptScene']==3 and a['startsQuestBattle']['questBattleId']==i
        assert battle['type']=='quest-battle' and battle['questBattleId']==i and battle['seq']==plan['resultSequence']==2
        assert any(r['listener']==5020000 and r['sequence']==2 for r in plan['dutyListenerRows'])
        assert [s['scene'] for s in battle['scenes']]==([] if i==11 else [4])
        assert [s['seq'] for s in tail]==([3,255] if i==11 else [255])
        report=tail[-1]
        assert report['type']=='report' and report['scenes'][-1]['reward'] and report['scenes'][-1]['completed']
        assert report['interactions'][0]['actorId']==q['receiver']['enpcBaseId']
        f=json.loads((ROOT/f'tests/fixtures/e28-replay/msq-1/{qid}.json').read_bytes())
        assert f['replayStatus']=='OPEN' and f['rewards']==q['rewards']
        if i==35:
            event=f['steps'][2]['actions'][0]
            assert event['sceneLabel']=='INFERRED' and event['scenes']==[4] and event['npcId']==5020000
        else:
            assert tail[0]['interactions'][0]['confidence']=='order-dp'
        assert [s['scene'] for s in report['scenes']]==([9,10] if i==11 else [5,6])
        items=report['interactions'][0]['tradeItems']
        assert items==f['steps'][-1]['actions'][0]['items']
        assert [r['eventItemId'] for r in items]==([2000229] if i==11 else [2000522])
        raw=qs[qid]
        assert raw['IssuerStart']==q['issuer']['enpcBaseId'] and raw['IssuerLocation']==q['issuer']['levelRow']
        assert raw['ClassJobLevel[0]']==5 and raw['ClassJobCategory0']==130
        assert raw['GilReward']==q['rewards']['gil'] and raw['ExpFactor']==q['rewards']['expFactor']==400
        for bucket,item,count in [('items','Reward','ItemCountReward'),('optionalItems','OptionalItemReward','OptionalItemCountReward')]:
            actual=[(v,raw[count+k[len(item):]]) for k,v in raw.items() if k.startswith(item+'[') and v]
            assert actual==[(r['itemId'],r['count']) for r in q['rewards'][bucket]]
        assert len(match)==(15 if i==11 else 8)
        assert [r['levelRow'] for r in match if r['matchLevel']!='position']==([] if i==11 else [4083606])
        print('handover',report['interactions'][0].get('tradeItems'),q['rewards'])
        print('gates',q['gates'],q['capabilities'])
        wc=enc['x_encounter']['winCondition']
        assert wc['original'].startswith('REF') and wc['originalStructured']==dict(kind='allEnemiesDefeated',afterLastScriptedSpawn=True)
        print('defeat',wc['defeat'])
    print('PASS: data only; QB11 and QB35 trial bindings match; both absent from default table')

if __name__=='__main__':
    run()
