"""Independently verify the job unlocks and new systems of one expansion; proposals do not grant permissions."""
from pathlib import Path
import sys
import json
from expansion_abilities import CODEX,ROOT,HW,read,write,load,check_patches
add=load('diff_tools',HW/'03-abilities/build.py').add
VERSIONS={'sb':2,'shb':3,'ew':4,'dt':5}
def rules_job(rule,completed,held):
    return (rule['job'],rule['crystal']) if (rule['enabled'] and rule['job'] not in held and rule['unlock'] in completed
           and (not rule['previous'] or (any if rule['join']=='any' else all)(q in completed for q in rule['previous']))) else None
def system_observation(rule,ev):
    if not rule['enabled'] or not ev.get('session'):return False
    if rule['kind']=='dive':
        return ev.get('quest')==68020 and ev.get('howTo')==238 and ev.get('waterVolumeConfirmed') is True and ev.get('underwater') is True
    return any(all(ev.get(key)==v for key,v in row.items()) for row in rule['keys'])
def main(tag,base):
    exp=CODEX/(tag+'-base');out=exp/'jobs-systems';out.mkdir(exist_ok=True)
    jobs=[]
    for data in read(exp/'routes/new-jobs.json'):
        d=read(ROOT/f"data/story/jobquests/{data['abbr']}.json")['classJob'];u=data['unlock']['id']
        n=read(ROOT/f'data/story/quests/quests/{u}.json');req=n['requirements']
        assert d['id']==data['classJob'] and d['unlockQuestId']==u
        rewards=[i['itemId'] for i in n['rewards']['items']]
        crystal=d['soulCrystalItemId']
        jobs.append(dict(enabled=False,abbr=data['abbr'],job=d['id'],name=d['name'],startingLevel=data['jobStartingLevel'],
                         unlock=u,previous=[p['id'] for p in req['previousQuests']],join=req['previousQuestJoinMeaning'],
                         entryLevel=req['classJobLevel'],crystal=crystal if crystal in rewards else None,observedRewardItems=rewards,
                         chain=[dict(id=r['id'],name=r['name'],level=r['level'],previous=r['previous'],kind=r['kind']) for r in data['chain']]))
    systems=[]
    for label,records in read(exp/'routes/systems.json').items():
        keys=[]
        for r in records:
            if r.get('cfc') and r.get('territory'): keys.append(dict(cfc=r['cfc'],territory=r['territory']))
            elif r.get('gatheringPointBase') and r.get('territory'):keys.append(dict(base=r['gatheringPointBase'],territory=r['territory'],level=r['level']))
            elif r.get('quest'):keys.append(dict(quest=r['quest']))
        systems.append(dict(enabled=False,name=label,kind='native-keys',keys=keys,sourceRows=len(records)))
    if tag=='sb':
        dive=read(ROOT/'data/story/quests/quests/68020.json')
        how,=[p['value'] for p in dive['questParams'] if p['instruction']=='HOWTO_SWIM_UNLOCK']
        assert how==238 and '可以在水中潛水' in next(r['text'] for r in dive['text']['system'] if r['key']=='SYSTEM_000_040')
        systems.append(dict(enabled=False,name='潛水',kind='dive',quest=68020,howTo=238,rows=[r['row'] for r in dive['text']['system'] if '潛水' in r['text']],missing='水域體積與技能旗標寫入時機待實機；HowTo 不單獨開放移動。'))
    from inspect import getsource
    code=getsource(rules_job)+'\n'+getsource(system_observation)
    target=f'tools/{tag}-jobs-systems/'
    p=out/'jobs-systems.patch';p.write_text(add(target+'rules.py',code)+add(target+'jobs.json',json.dumps(jobs,ensure_ascii=False,indent=1))+add(target+'systems.json',json.dumps(systems,ensure_ascii=False,indent=1)),encoding='utf8',newline='\n')
    head=check_patches(base,[p],out)
    for j in jobs:
        done={j['unlock'],*j['previous']}; assert rules_job(j,done,set()) is None
        j=dict(j,enabled=True); assert rules_job(j,done,set())==(j['job'],j['crystal']) and rules_job(j,done,{j['job']}) is None and rules_job(j,done-{j['unlock']},set()) is None
    for r in systems:
        if r['kind']=='dive':events=[dict(quest=68020,howTo=238,waterVolumeConfirmed=True,underwater=True)]
        else:events=r['keys']
        for e in events:
            e=dict(e,session='synthetic')
            assert not system_observation(r,e) and system_observation(dict(r,enabled=True),e)
            assert not system_observation(dict(r,enabled=True),dict(e,session=None))
    report=dict(base=head,jobs=[dict(abbr=j['abbr'],unlock=j['unlock'],chain=len(j['chain']),crystal=j['crystal']) for j in jobs],
                systems=[dict(name=s['name'],observations=len(s.get('keys',[])),kind=s['kind']) for s in systems])
    write(out/'verification.json',report)
    (out/'README.md').write_text('# 新職與版本系統提案\n\n新職逐一以本機 ClassJob 及任務發放獎勵核對，保留實際前置、初始職等、完整職業鏈；只對已完成解鎖且角色未持有的職業產生一次建議。其餘規則以原生場次／區域、採集點或系統任務核對記錄。編號為零筆者維持 OPEN，候選列表不能證明實體可遊玩。原版 UI、戰鬥機制與功能安裝均未驗。結果及系統清單見 verification.json、../routes/systems.json。\n',encoding='utf8')
    print(tag,report)
if __name__=='__main__':main(*sys.argv[1:])
