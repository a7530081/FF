"""Cross-check QB11 / QB35 using the checked-in TC exports only.

This is a consistency check of the exported rows, not a fresh scan of EXD pages.
No import of external readers, instance output, or host code is needed.
"""
from pathlib import Path
import ast
import json

ROOT=Path(__file__).resolve().parents[4]
MSQ=ROOT/'data/story/msq'
if not __debug__: raise RuntimeError('Assertions required')

def read(name):
    return json.loads((ROOT/'data/original-client'/name).read_bytes())

def check_entry(i, qid, t, cfc, host, raw, survey, prev, plan, q):
    """Check independent MSQ survey, MSQ quest and E27 exports against the trial."""
    assert raw['id']==survey['questId']==qid==plan['quest']['id']
    assert raw['requirements']['classJobLevel']==survey['questLevel']==plan['quest']['level']==q['level']==5
    assert raw['requirements']['classJobCategory']['id']==130
    link,=raw['content']['questBattles']
    assert link['instruction']=='QUESTBATTLE0' and link['linkedQuest']==qid
    assert link['questBattleId']==survey['territoryQuestBattleColumn']==prev['questBattleId']==plan['questBattleId']==i
    assert link['territoryIds']==plan['territory']['territoryTypeIds']==[t]
    tr=prev['territory']
    assert survey['territoryTypeId']==tr['territoryTypeId']==t and survey['intendedUse']==9
    assert survey['servedTerritoryId']==plan['territory']['survey']['servedTerritoryId']==host
    zone={p['territoryId']:p['bg'] for p in raw['content']['territoryParams']}
    assert zone[t]==zone[host]==tr['bg']==survey['bg']==plan['territory']['survey']['bg']
    assert survey['sheetRow'] and survey['header']==[qid,1,30,9]
    sheet=prev['sheet']
    assert sheet['questLink' if i==11 else 'quest']==qid
    for k,value in [('questBattleScene',1),('timeLimit',30),('levelSync',9)]:
        assert sheet[k]==plan['sheet'][k]==value
    # E27 measured these fields under two different export schemas.
    if i==11:
        cr=prev['contentFinderCondition']
        identity=(cr['row'],cr['territoryType'],cr['content'],cr['contentLinkType'],
                  cr['contentMemberType'],cr['classJobLevelSync'],cr['shortCode'])
        starts=prev['start']['popRange']
        expected=[3802252,3854496,3986523]
        code='e0001'
    else:
        identity=(tr['cfc'],tr['cfcTerritoryType'],tr['cfcContent'],tr['cfcContentLinkType'],
                  tr['cfcContentMemberType'],tr['cfcClassJobLevelSync'],tr['cfcShortCode'])
        starts=prev['enterInstance']['popRangeAll']
        expected=[4083620]
        code='e0038'
    assert identity==(cfc,t,i,5,1,9,code)
    assert tr['name']==survey['territoryName']==plan['territory']['sheetName']==code
    assert [p['levelRow'] for p in starts]==expected
    assert all(set(p)=={'levelRow','position','yaw'} and len(p['position'])==3 for p in starts)
    print('QB',i,t,cfc,code,starts)
    return starts


def check_placement(i, t, plan, prev, survey, match):
    bound={(r['levelRow'],r['param']):r for r in match}
    assert len(bound)==len(match) and not survey['unresolvedPlacements']
    for group,role in [('enemies','enemy'),('allies','ally')]:
        placements=survey['placements']['enemy' if role=='enemy' else 'party']
        actors=prev['scriptedAllies' if role=='ally' and i==35 else group]
        observed={(r['levelId'],r['param']):r for r in placements}
        measured={(r['levelRow'],r['param']):r for r in actors}
        assert len(observed)==len(placements) and len(measured)==len(actors)
        for e in plan[group]['layout']:
            key=(e['levelRow'],e['param'])
            row,lv,actor=bound.pop(key),observed.pop(key),measured.pop(key)
            placement=actor['placement']
            assert lv['resolved'] and lv['type']==placement['levelType']==9
            assert lv['territory']==placement['territoryTypeId' if i==11 else 'levelTerritory']==t
            assert lv['object']==lv['bNpcBaseId']==placement['levelObject']==actor['bnpcBaseId']==e['bnpcBaseId']==row['bnpcBaseId']
            assert row['role']==role and row['status']=='bound' and row['nameplateCheck']=='OPEN'
            assert lv['position']==placement['position']==row['position']==e['position']
            # Name text is exported candidate evidence, never proof of a live nameplate.
            candidate=actor['nameCandidate'] if i==11 else actor
            assert candidate['bnpcNameId']==row['bnpcNameId']==e['nameCandidate']['bnpcNameId']
            assert candidate['nameTC' if i==11 else 'displayNameTC']==e['nameCandidate']['displayNameTC']==row['name'] and row['name']
        assert not observed and not measured
    assert not bound


def run():
    code=ast.parse((ROOT/'work/e26/tools/build_qb_bindings.py').read_text(encoding='utf-8'))
    required={'BATTLES','PROMPT_CLUES','PLAN_SECTION'}
    found=set()
    for a in code.body:
        if isinstance(a,ast.Assign) and getattr(a.targets[0],'id',None) in required:
            found.add(a.targets[0].id)
            assert not set(ast.literal_eval(a.value)).intersection([11,35]),a.targets[0].id
    assert found==required,required-found
    instances=read('quest-battles/instance-bindings.json')['battles']
    assert not any(b['questBattleId'] in [11,35] or b['questId'] in [65981,66079] for b in instances)
    surveys=json.loads((MSQ/'quest-battle-survey.json').read_bytes())['battles']
    print('Source: MSQ and E27 export cross-check only. Live EXD page coverage not tested.')
    defs={q['questId']:q for q in read('quests/definitions-e25d.json')['quests']}
    ov=read('quest-battles/blk-qb-enemies/enemy-bindings.json')['rows']
    for i,qid,t,cfc,host,lane in [(11,65981,233,296,148,1),(35,66079,252,332,134,2)]:
        plan=read(f'quest-battles/{i}.json')
        prev=read(f'quest-battles/e27-{lane}/qb-{i}.json')
        enc=read(f'encounters/e28-arr-qb/qb-{i}.json')
        q=defs[qid]
        field=read(f'npcs/{host}.json')
        raw=json.loads((MSQ/'quests'/f'{qid}.json').read_bytes())
        survey,=[s for s in surveys if s['questBattleId']==i]
        starts=check_entry(i,qid,t,cfc,host,raw,survey,prev,plan,q)
        match=[r for r in ov if r['questBattleId']==i]
        check_placement(i,t,plan,prev,survey,match)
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
        assert raw['issuer']['id']==q['issuer']['enpcBaseId']
        assert raw['issuer']['placement']['levelId']==q['issuer']['levelRow']
        todos=raw['objectives']['todos']
        assert [v['completesSeq'] for v in todos if any(
            r['role']=='content-result' and r['id']==5020000 for r in v['targets'])]==[2]
        levels=[lv for todo in todos for lv in todo['levelDetails']]
        targets={lv['levelId']:lv for lv in levels}
        assert len(targets)==len(levels) and targets[q['issuer']['levelRow']]==raw['issuer']['placement']
        for a in [q['issuer']]+[e for s in q['steps'] for e in s['targetEobj']]:
            eid=a.get('enpcBaseId') or a['eobjId']
            lid=a['levelRow']
            lv=targets.pop(lid)
            assert lv['object']==eid and lv['territoryId']==host and lv['position']==a['position']
            assert lv['levelType']==(8 if a.get('enpcBaseId') else 45)
            present=any(v['instanceId']==lid and (v.get('enpcBaseId') or v.get('eobjBaseId'))==eid
                        for v in field['eobjs']+field['npcs'])
            print('target',eid,lid,present)
            assert present==(eid not in (2000953,2001194))
        assert not targets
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
        rewards=raw['rewards']
        assert rewards['gil']==q['rewards']['gil']==(132 if i==11 else 128)
        assert rewards['expFactor']==q['rewards']['expFactor']==400
        for bucket,expected in [('items',[(4565,5)]),('optionalItems',[(4551,3),(4555,3)])]:
            actual=[(r['itemId'],r['count']) for r in rewards[bucket]]
            assert actual==[(r['itemId'],r['count']) for r in q['rewards'][bucket]]==([] if i==11 else expected)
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
