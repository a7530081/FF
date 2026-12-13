"""Reconcile repeated ARR kill placements against explicit listeners and installed Level rows."""
import collections
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'work/quest-data'))
import build_quest_steps as steps


def read(p):
    return json.loads(p.read_bytes())


def main():
    data = ROOT / 'data'
    msq = data / 'original-client/quests/msq-arr.json'
    kills = data / 'original-client/quest-kills.json'
    docs = {p: read(p) for p in (msq, kills)}
    ctx = steps.load_ctx()
    changed = collections.Counter()
    projected = {}
    for q in docs[msq]['quests']:
        qid = q['questId']
        targets = [s for s in q['steps'] if any(len({x['conditionValue'] for x in k['rawListenerRows'] if x['conditionType']==3})>1 for k in s.get('kill',[]))]
        if not targets:
            continue
        source = ctx.quests[qid]
        scene = steps.load_scene(qid)
        fresh,_ = steps.build_steps(ctx,source,scene,steps.H.parse_hooks(scene),ctx.sceneMap.get(str(qid)),
            steps.raw_listeners(ctx,qid),dict(hasQuestBattle=bool(source['content']['questBattles']),hasInstance=bool(source['content']['instanceContent'])))
        for s in targets:
            new, = [r['kill'] for r in fresh if r['seq']==s['seq']]
            for before,after in zip(s['kill'],new,strict=True):
                assert before['bnpcBaseId']==after['bnpcBaseId'] and before['rawListenerRows']==after['rawListenerRows']
                if qid in (65843,66002):
                    projected[qid,after['layoutLevelRow']]=after
                if before==after:
                    continue
                if not after.get('layoutLevelRow') or before.get('bnpcNameId')!=after.get('bnpcNameId'):
                    print('OPEN',qid,before.get('layoutLevelRow'),after.get('layoutLevelRow'),before.get('bnpcNameId'),after.get('bnpcNameId'))
                    continue
                assert {k for k in set(before)|set(after) if before.get(k)!=after.get(k)} <= {'layoutLevelRow','layoutLevelRowDetail','bindingReference'}
                d=after['layoutLevelRowDetail']
                assert d['levelType']==9 and d['object']==after['bnpcBaseId']
                changed[qid]+=1
                before.update(after)
    print('reconciled',sum(changed.values()),sorted(changed.items()))
    for qid,ids in [(65843,[3785130,3785131,3785134]),(66002,[3931777,3931779])]:
        group=[k for k in docs[kills]['kills'] if k['questId']==qid]
        for i,(item,lr) in enumerate(zip(group,ids,strict=True)):
            record=projected[qid,lr]
            instruction=f'ENEMY{i}'
            ref,=[e for e in ctx.enemyBind[qid] if e['layoutInstanceId']==lr]
            assert ctx.quests[qid]['enemies'][i]['instruction']==instruction and ctx.quests[qid]['enemies'][i]['layoutInstanceId']==lr
            assert ref['bNpcNameId']==record['bnpcNameId']==item['bnpcNameId'] and ref['tcName']==item['name']
            lv=ctx.level[lr]
            assert lv['Object']==ref['bNpcBaseId']==item['bnpcBaseId'] and lv['Territory']==item['territory'] and lv['Type']==9
            point,=item['spawn']['points']
            assert point['levelRow'] in (ids[0],lr) and item['enemyInstruction'] in ('ENEMY0',instruction)
            item.update(enemyInstruction=instruction,level=ref['level'])
            point.update(levelRow=lr,position=[round(lv[k],4) for k in ('X','Y','Z')],yaw=round(lv['Yaw'],4),radius=round(lv['Radius'],4))
    for p,doc in docs.items():
        original = p.read_bytes()
        output = (json.dumps(doc,ensure_ascii=False,indent=1)+'\n').encode()
        if b'\r\n' in original:
            output=output.replace(b'\n',b'\r\n')
        if original!=output:
            assert abs(len(original)-len(output))<5000
            if '--write' not in sys.argv:
                raise SystemExit(f'{p.name} needs reconciliation')
            p.write_bytes(output)


if __name__ == '__main__':
    main()
