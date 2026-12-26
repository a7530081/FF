"""Replay the supplied patrol probes against current Runs in a disposable tree. No live registration."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import sys
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[4]
WORK = ROOT / 'work/codex'
SOURCE = WORK / 'hw-base/patrol-search'
BOOK = Path('data/original-client/quests')
SDK = ROOT / 'work/engine_route/dotnet/dotnet.exe'


def read(path):
    return json.loads(path.read_bytes())


def require(value, label):
    if not value:
        raise ValueError(label)


def project_after_merge(evidence, q, raw):
    qid = q['questId']
    steps = q['steps']
    reward = q['rewards']
    listeners = [v['id'] for stage in raw['objectives']['sequences'] for v in stage['listeners']]
    require(reward['gil']==[1753,972,610,753,438][qid-67137], (qid,'gil'))
    if qid == 67137:
        proof = read(SOURCE.parent/'67137-return/evidence.json')
        dialogue = read(SOURCE.parent/'67137-dialogue/verified.json')
        payment = read(SOURCE.parent/'67137-payment/verified.json')
        params = {v['instruction']:v.get('value') for v in raw['questParams']}
        require(proof['callbackSha256']==dialogue['callbackSha256']==payment['callbackSha256']
                and [params[k] for k in ('QUESTBATTLE0','TERRITORYTYPE0','TERRITORYTYPE1','TERRITORYTYPE2')]
                == [106,460,145,212], 'QB106')
        require([(s['seq'],s['type']) for s in steps]==[(0,'accept'),(1,'talk'),(2,'quest-battle'),
                (3,'talk'),(4,'talk'),(5,'quest-battle'),(255,'report')], '67137 stages')
        for s,row in zip(steps,proof['route'],strict=True):
            require(s['seq']==row['stage'], '67137 order')
            if s['seq'] in (2,5):
                require(row['listenerOrIssuer']==listeners[row['slot']]==5020000 and
                        row['levelRow']==s['areaRows'][0]['levelRow'], '67137 arrival')
                s['type']='unresolved'
            else:
                npc, = s['targetEnpc']
                require((row['listenerOrIssuer'],row['levelRow'],row['territory'])==
                        (npc['enpcBaseId'],npc['levelRow'],npc['territoryId']), '67137 contacts')
        q['questBattles']=[106]
        require([len(dialogue['talkKeys'][k]) for k in ('16','19')]==[10,2] and
                [(v['itemId'],v['count'],v['hq']) for v in reward['optionalItems']]==
                [(v,1,True) for v in (10982,11006,11030,11054,11078)], '67137 payment')
        evidence['lines']=dialogue['talkKeys']
    if qid in (67138,67140):
        stage,slot = (2,12) if qid==67138 else (1,2)
        s = steps[stage]
        require(s['seq']==stage and s['type']=='unknown' and listeners[slot]==5020000 and
                (s['areaRows'][0]['levelRow'],s['areaRows'][0]['territoryId'])==(5912488,433), (qid,'shared marker'))
        s['type']='unresolved'
    if qid == 67139:
        plan, = [p for p in read(SOURCE.parent/'command-room/verified.json')['plans'] if p['Id']==qid]
        require([(s['Stage'],s['Actor']['Npc'],s['Actor']['Level'],s['Actor']['Area']) for s in plan['Steps']] ==
                [(s['seq'],v['enpcBaseId'],v['levelRow'],v['territoryId']) for s in steps for v in s['targetEnpc']]
                and steps[2]['type']=='talk' and listeners[5]==1011223 and plan['Steps'][2]['Movies']==[805], 'room')
        steps[2]['type']='unresolved'
        evidence['room']=plan
    if qid == 67140:
        require(steps[4]['type']=='investigate' and steps[4]['targetEnpc'][0]['enpcBaseId']==1012592 and
                steps[5]['type']=='kill' and listeners[10:13]==[5000000,4383,4384] and
                read(ROOT/'data/story/scenes/67140.json')['defines']['EVENTRANGE0']['value']==5853266 and
                [(k['bnpcBaseId'],r['levelRow']) for k in steps[5]['kills'] for r in k['placement']['levelRows']]
                == [(4383,5887477),(4384,5887478)], '67140 event')
        # The old patrol-events test uses talk here. Actual investigation is still open.
        steps[4]['type']='talk'
        steps[5].update(type='unresolved',kills=[])
    if qid == 67141:
        source = read(SOURCE.parent/'object-routes/verified.json')
        plan, = [p for p in source['plans'] if p['Id']==qid]
        require(steps[1]['type']=='interact-eobj' and listeners[3:6]==[2005432,2005433,2005434] and
                [(v['itemId'],v['count'],v['hq']) for v in reward['optionalItems']]==
                [(v,1,False) for v in (5677,5672,5667)], '67141 objects')
        for obj,step,site in zip(steps[1]['targetEobj'],plan['Steps'][1:4],source['placements']['67141']['placements'],strict=True):
            a = step['Actor']
            require(obj['eobjId']==site['id']==a['Npc'] and site['status']=='candidate' and
                    site['matches']==[[a['Level'],397,45]], '67141 placement')
            obj['levelRow']=a['Level']
        evidence['collection']=plan


def project_ridge(evidence,q,raw):
    qid = q['questId']
    steps = q['steps']
    proof, = [p for p in evidence['ridge'] if p['Id']==qid]
    reward = q['rewards']
    listeners = [v for stage in raw['objectives']['sequences'] for v in stage['listeners']]
    require((q['issuer']['enpcBaseId'],q['receiver']['enpcBaseId'],reward['gil']) ==
            (proof['Issuer'],proof['Npc'],proof['Gil']) and
            [(x['itemId'],x['count'],x['hq']) for x in reward['optionalItems']] ==
            [(x['Id'],x['Count'],x['Hq']) for x in proof['Items']], (qid,'ridge handoff'))
    if qid==67145:
        require(steps[1]['type']=='unknown' and steps[1]['areaRows'][0]['levelRow']==5856636 and
                listeners[2]['id']==5020000 and listeners[3]['id']==proof['Talk']==1012612 and
                steps[2]['targetEnpc'][0]['levelRow']==5856209, 'ridge marker')
        steps[1]['type']='unresolved'
        return
    defines = read(ROOT/f'data/story/scenes/{qid}.json')['defines']
    require(steps[1]['targetEnpc'][0]['enpcBaseId']==proof['Talk'] and
            [w['Stage'] for w in proof['Waves']]==[2,3], (qid,'ridge waves'))
    for index,w in enumerate(proof['Waves']):
        step = steps[w['Stage']]
        slot = w['Slot']
        expected = w['Targets']
        require(step['seq']==w['Stage'] and step['type']=='kill' and listeners[slot]['id']==5000000 and
                defines[f'EVENTRANGE{index}']['value']==w['Range'] and
                [[r['id'],r['layoutInstanceId']] for r in listeners[slot+1:slot+1+len(expected)]]==expected and
                [[k['bnpcBaseId'],lv['levelRow']] for k in step['kills'] for lv in k['placement']['levelRows']]==expected,
                (qid,'ridge placements',index))
        step.update(type='unresolved',kills=[])
    if qid==67146:
        require(steps[-1]['targetEobj'][0]['eobjId']==2005489 and steps[-1]['areaRows'][0]['levelRow']==5856591
                and proof['Level']==5856306 and listeners[17]['id']==2005489, 'ridge candidate')
        steps[-1]['targetEobj'][0]['levelRow']=proof['Level']


def project_foothill(evidence,q,raw):
    qid = q['questId']
    steps = q['steps']
    listeners = [v for stage in raw['objectives']['sequences'] for v in stage['listeners']]
    if qid == 67149:
        plan, = [p for p in read(SOURCE.parent/'eleven-talks/verified.json')['plans'] if p['Id']==qid]
        require([(s['Stage'],s['Actor']['Npc'],s['Actor']['Level'],s['Actor']['Area']) for s in plan['Steps']] ==
                [(s['seq'],v['enpcBaseId'],v['levelRow'],v['territoryId']) for s in steps for v in s['targetEnpc']]
                and [(r['Id'],r['Count'],r['Hq']) for r in plan['Options']] ==
                [(v['itemId'],v['count'],v['hq']) for v in q['rewards']['optionalItems']], '67149 plan')
        evidence['hermit']=plan
    elif qid == 67151:
        layout=read(SOURCE.parent/'67151-layout/verified.json')
        rows=layout['proof']
        require([(s['seq'],s['type']) for s in steps]==[(0,'accept'),(1,'kill'),(2,'talk'),(3,'kill'),(255,'interact-eobj')]
                and [listeners[i]['id'] for i in (2,11,12,27)]==[1012639,1013192,5000000,2006423], '67151 listeners')
        require([[e['bnpcBaseId'],e['levelRow']] for i in (1,3) for e in steps[i]['kills']]==rows==
                [[listeners[i]['id'],listeners[i]['layoutInstanceId']] for i in (*range(3,7),*range(13,19))], 'trail waves')
        obj,=steps[-1]['targetEobj']
        require(obj['eobjId']==q['receiver']['enpcBaseId']==2006423 and
                [(r['territoryId'],r['layer'],r['instanceId']) for r in obj['rows']]==[(398,'QST_HeaVna314',5941705)]
                and [r['instanceId'] for r in obj['sceneInstances']]==[5941705] and
                [r[:6] for r in layout['layouts'] if r[5]==2006423]==[[398,'QST_HeaVna314',33500,5941705,45,2006423]],
                'trail placement')
        for i in (1,3):
            steps[i].update(type='unresolved',kills=[])
        steps[-1]['type']='report'
        obj['levelRow']=5941705
        evidence['rows']=rows
    else:
        proof, = [p for p in read(SOURCE.parent/'foothill-trades/verified.json')['proof'] if p['id']==qid]
        stage,slot,item,qty,trade = (2,3,2001580,3,6) if qid==67148 else (3,15,2001579,1,27)
        step=steps[stage]
        kill,=step['kills']
        require(step['type']=='kill' and step['areaRows'][0]['levelRow']==5856638 and
                (kill['bnpcBaseId'],kill['qty'],kill['listenerRows'],listeners[slot]['id'])==(4467,qty,[slot],4467)
                and (proof['stage'],proof['item'],proof['need'],proof['trade'])==(stage,item,qty,trade)
                and q['items']['tradeScenes']==[trade] and
                [(v['sequence'],t['eventItemId'],t['var']) for v in q['items']['eventItemVars'] for t in v['items']]==
                [(i,item,'UI8BH') for i in (stage,255 if qid==67148 else 4)], (qid,'foothill items'))
        step.update(type='unresolved',kills=[])
        if qid==67150:
            require(steps[4]['type']=='deliver-item' and steps[4]['targetEnpc'][0]['enpcBaseId']==1011931,'trade target')
            steps[4]['type']='unresolved'


def project_duty(evidence,q,raw):
    qid = q['questId']
    steps = q['steps']
    trial = qid==67152
    inst, = q['instances']
    require((inst['cfcId'],inst['instanceContentId'],inst['territoryId'])==
            ((86,20031,432) if trial else (37,37,1064)) and q['rewards']['gil']==5000, (qid,'instance'))
    require([s['type'] for s in steps]==(['accept','enter-area','kill','instance-entry','content-result','talk','report']
            if trial else ['accept','talk','interact-eobj','instance-entry','content-result','report']), (qid,'duty order'))
    for stage in ([1,2,3,4] if trial else [3,4]):
        s = steps[stage]
        require(s['seq']==stage and not s.get('counters') and not s.get('kills'), (qid,'gate',stage))
        expected_counter='UI8AH' if trial and stage==3 else 'UI8AL'
        if stage>=3:
            require([(t['qty'],t['counter'],t['counterMax']) for t in s['todos']]==[(1,expected_counter,0)],(qid,'display',stage))
            # The duty service consumes the ticket/arrival instead of a generic progress counter.
            s['todos']=[]
        s['type']='unresolved'
    if not trial:
        walk = read(SOURCE.parent/'67153-service/verified.json')['itinerary']
        require((walk['quest'],walk['prior'],walk['following'],walk['area'],walk['wind'],walk['required'])==
                (67153,67152,67154,400,398,9) and (walk['door']['eobj'],walk['door']['level'])==(2005449,5857900),
                'peak route')
        obj, = steps[2]['targetEobj']
        require(obj['eobjId']==2005448 and [v['instanceId'] for v in obj['rows']]==[5857899], 'peak action')
        obj['levelRow']=5857899
        evidence['walk']=walk
        return

    def rows(folder,key='rows'):
        return read(WORK/'expansion-handoff'/folder/'verified.json')[key]
    def one(folder,key='rows'):
        result, = [r for r in rows(folder,key) if r['quest']==qid]
        return result
    intro = one('contact-duty-intro','quests')
    report = one('contact-receivers')
    talk = one('duty-post-talk')
    binding = one('duty-return','bindings')
    opened = one('duty-open-messages')
    require(len({v['sha256'] for v in (intro,report,talk,binding,opened)})==1, 'trial evidence versions')
    doors = [d for d in rows('duty-dawn-bindings','chains') if d['quest']==qid and d['located']]
    require(sorted(d['zone'] for d in doors)==[398,462], 'trial entrances')
    door, = [d for d in doors if d['zone']==intro['steps']['3']['territory']]
    message = opened['message']
    area = binding['area']
    objective, = [r for r in rows('duty-objective-roles') if r['cfc']==86]
    require(objective['binding']==[qid,3,20031,432] and not objective['objectives'] and
            objective['candidate'] is None and opened['status']=='sameContent' and
            (message['args'][0]['value'],message['earlierScreen']['args'][0]['value'])==(20031,312),
            'trial objective')
    require((binding['sequence'],binding['listener']['slot'],door['stage'],door['slot'])==(3,10,3,10)
            and (talk['stage'],talk['npc'],talk['zone'],talk['level'])==
            (5,steps[5]['targetEnpc'][0]['enpcBaseId'],398,5857267) and not talk['extra'].get('bindings')
            and report['npc']==q['receiver']['enpcBaseId'] and not report['optional'], 'trial contacts')
    leg=dict(stage=door['stage'],cfc=door['cfc'],content=door['content'],zone=door['instanceZone'],slot=door['slot'],
             area=area['territory'],areaSlot=area['listener']['slot'],zero=area['needsSeqZero'],
             obj={k:door[k] for k in ('zone','level','eobj','handler','arraySlot','guide')},
             expected=dict(scene=message['scene'],method=message['method'],content=door['content'],image=312),
             candidate=None,todo=objective['todo'] or 0,texts=[])
    nxt=report['next']
    evidence['contacts']=[dict(quest=qid,prior=intro['previous'],levelRequired=intro['minimumLevel'],start=intro['actor'],
        startLevel=intro['issuerLevel'],startZone=intro['territory'],legs=[leg],after=talk['stage'],npc=talk['npc'],
        level=talk['level'],place=talk['zone'],contact=talk['listener']['slot'],scene=talk['scene']['number'],
        needsZero=talk['needsSeqZero'],speaker=talk['extra'].get('sceneActor'),guests=[],receiver=report['npc'],
        receiverArea=report['area'],marker=report['level'],endSlot=report['slot'],endScene=report['scene'],
        endZero=report['needsZero'],gil=report['gil'],options=[],next=nxt['quest'],issuer=nxt['npc'],
        issuerLevel=nxt['level'],issuerArea=nxt['area'])]


def project_fork(evidence,q,raw):
    qid=q['questId']
    steps=q['steps']
    listeners=[v for stage in raw['objectives']['sequences'] for v in stage['listeners']]
    ids=[v['id'] for v in listeners]
    targets=[(v['enpcBaseId'],v['levelRow']) for s in steps for v in s['targetEnpc']]
    reward=q['rewards']
    if qid==67154:
        proof=read(SOURCE.parent/'three-returns/verified.json')
        require(targets==[(1012661,5857905),(1013195,5864414),(1012664,5858217)] and
                [ids[i] for i in (2,11)]==[1013195,1012664] and reward['gil']==449 and
                [a['levelId'] for a in steps[2]['areaRows']]==[5858220]*3 and
                [(v['qty'],v['counter']) for v in steps[2]['todos']]==[(3,'UI8AH')], 'lookout route')
        for i,(obj,site) in enumerate(zip(steps[2]['targetEobj'],proof['objects'],strict=True)):
            require(obj['eobjId']==ids[i+5]==site['base']==2005450+i and site['slot']==i+5
                    and site['layer']==114615 and site['level']==5858214+i and
                    [r['instanceId'] for r in obj['rows']]==[site['level']], 'lookout position')
            obj['levelRow']=site['level']
        return
    if qid==67159:
        proof=read(SOURCE.parent/'mog-dialogues/verified.json')['evidence']
        require(q['issuer']['enpcBaseId']==1012077 and steps[1]['seq']==1 and
                proof['previous']==q['requirements']['previous'] and proof['bindings']==[5888314,5888313] and
                (proof['cutscene'],proof['report'],reward['gil'])==(823,11,485) and
                targets[0]==targets[-2]==(1012077,5814707) and targets[-1]==(1012078,5814708),'fork merge')
        for i,(a,t,c) in enumerate(zip(steps[1]['targetEnpc'],steps[1]['todos'],proof['contacts'],strict=True)):
            require((a['enpcBaseId'],a['levelRow'],a['territoryId'],t['counter'],t['qty'],i+2)==
                    (c['npc'],c['level'],400,c['counter'],1,c['scene']) and ids[i]==c['npc'], 'individual counter')
        evidence['mog']=proof
        return
    if qid in (67156,67158):
        delivery=steps[-1]
        require(delivery['type']=='deliver-item' and delivery['seq']==255 and
                [item['eventItemId'] for v in delivery['interactions'] for item in v['tradeItems']]==
                [2001581 if qid==67156 else 2001583], (qid,'trade'))
        # Dedicated handlers demand a transfer receipt before the report can settle.
        delivery['type']='report'
    options=[(x['itemId'],x['count'],x['hq']) for x in reward['optionalItems']]
    if qid==67156:
        source=read(SOURCE.parent/'object-routes/verified.json')
        plan,=[p for p in source['plans'] if p['Id']==qid]
        require(options==[(x['Id'],x['Count'],x['Hq']) for x in plan['Options']] and
                reward['gil']==plan['Gil']==485 and ids[:3]==[2005455,2005454,2005453], 'flower rewards')
        for i,(obj,site) in enumerate(zip(steps[1]['targetEobj'],source['placements']['67156']['placements'],strict=True)):
            require(obj['eobjId']==site['id']==ids[i] and site['matches']==[[5858370+i,400,45]] and
                    [r['instanceId'] for r in obj['rows']]==[5858370+i], 'flower site')
            obj['levelRow']=5858370+i
        evidence['flowers']=plan
        return
    p,=[v for v in evidence['branch'] if v['Id']==qid]
    require(options==[(x['Id'],x['Count'],x['Hq']) for x in p['Items']] and
            (p['Issuer'],p['Npc'],p['Level'],p['Gil'])==(targets[0][0],*targets[-1],reward['gil'])
            and ids[p['Slot']]==p['Npc'], (qid,'contacts'))
    if qid==67155:
        require(targets[1:-1]==[(1012846,5858242),(1000460,3854439),(1012846,5858242),(1012667,5858228)]
                and [ids[i] for i in (0,2,5,8)]==[a for a,b in targets[1:-1]],'movie contacts')
    elif qid==67157:
        require(ids[0]==5000000 and [(v['id'],v['layoutInstanceId']) for v in listeners[1:4]]==
                [(4483,5864425),(4483,5864426),(5053,5937954)] and
                [(k['bnpcBaseId'],k['levelRow']) for k in steps[1]['kills']]==
                [(v['id'],v['layoutInstanceId']) for v in listeners[1:4]] and
                steps[1]['eventRanges'][0]['levelId']==5864420, 'fork enemies')
        # No BNpcName binding. Only the branch handler consumes the three placement receipts.
        steps[1].update(type='unresolved',kills=[])
    else:
        require(ids[1:4]==[1015174,1012079,1012081] and ids[5]==1012083 and ids[8]==2005456
                and steps[3]['targetEobj'][0]['rows'][0]['instanceId']==5858373, 'fork search')


def project_forest(evidence,q,raw):
    qid=q['questId']
    steps=q['steps']
    listeners=[v for stage in raw['objectives']['sequences'] for v in stage['listeners']]
    ids=[v['id'] for v in listeners]
    if qid in (67160,67163):
        folder,key=('multi-talk','north60') if qid==67160 else ('object-routes','object63')
        plan,=[p for p in read(SOURCE.parent/folder/'verified.json')['plans'] if p['Id']==qid]
        require(plan['Prior']==[qid-1] and plan['Gil']==q['rewards']['gil'] and
                [(x['Id'],x['Count'],x['Hq']) for x in plan['Options']]==
                [(x['itemId'],x['count'],x['hq']) for x in q['rewards']['optionalItems']],(qid,'reward'))
        for s,expected in zip(steps,plan['Steps'],strict=True):
            a=expected['Actor']
            require(s['seq']==expected['Stage'] and s['type']==expected['Kind'],(qid,'sequence'))
            for actor in [a,*expected['Bound']]:
                if actor['Slot'] is not None:
                    require(ids[actor['Slot']]==actor['Npc'],(qid,'slot'))
            if s['type']=='interact-eobj':
                obj,=s['targetEobj']
                require(obj['eobjId']==a['Npc']==2005459 and
                        [r['instanceId'] for r in obj['rows']]==[a['Level']]==[5858852] and
                        expected['Movies']==[825,826,827],'object63')
                obj['levelRow']=a['Level']
            else:
                npc,=s['targetEnpc']
                require((npc['enpcBaseId'],npc['levelRow'],npc['territoryId'])==
                        (a['Npc'],a['Level'],a['Area']),(qid,'actor'))
        evidence[key]=plan
        return
    p,=[x for x in evidence['forest'] if x['Id']==qid]
    require((p['Issuer'],p['Npc'],p['Level'],p['Gil'])==(q['issuer']['enpcBaseId'],q['receiver']['enpcBaseId'],
            steps[-1]['targetEnpc'][0]['levelRow'],q['rewards']['gil']) and ids[p['Slot']]==p['Npc'] and
            [(v['Id'],v['Count'],v['Hq']) for v in p['Items']]==
            [(v['itemId'],v['count'],v['hq']) for v in q['rewards']['optionalItems']],(qid,'forest'))
    if qid==67162:
        require(steps[1]['targetEnpc'][0]['levelRow']==5862292 and ids[3]==1012759,'forest talk')
    require({g['Stage'] for g in p['Groups']}=={s['seq'] for s in steps if s['type']=='kill'},(qid,'groups'))
    for s in steps:
        if s['type']!='kill':
            continue
        groups=[g for g in p['Groups'] if g['Stage']==s['seq']]
        require([r['levelId'] for r in s['eventRanges']]==[g['Range'] for g in groups] and
                [[k['bnpcBaseId'],k['levelRow']] for k in s['kills']]==[x for g in groups for x in g['Points']],
                (qid,'forest points'))
        for g in groups:
            slot=g['Slot']
            require(ids[slot]==5000000 and [[x['id'],x['layoutInstanceId']]
                    for x in listeners[slot+1:slot+1+len(g['Points'])]]==g['Points'],(qid,'forest slots'))
        # The forest handler owns these event receipts. No generic kill or inferred name.
        s.update(type='unresolved',kills=[])


def project_travel(evidence,q,raw):
    qid=q['questId']
    steps=q['steps']
    ids=[v['id'] for stage in raw['objectives']['sequences'] for v in stage['listeners']]
    reward=q['rewards']
    options=[(x['itemId'],x['count'],x['hq']) for x in reward['optionalItems']]
    actors=[(a['enpcBaseId'],a['levelRow'],a['territoryId']) for s in steps for a in s['targetEnpc']]
    if qid in (67165,67166,67168,67173):
        plan,=[p for p in evidence['travel'] if p['Id']==qid]
        rows=plan['Rows']
        require(plan['Issuer']==actors[0][0] and reward['gil']==plan['Gil'] and
                options==[(x['Id'],x['Count'],x['Hq']) for x in plan['Items']] and
                {s['seq'] for s in steps[1:]}=={r['Stage'] for r in rows},(qid,'travel plan'))
        for step in steps[1:]:
            contacts=[r for r in rows if r['Stage']==step['seq']]
            require(all(ids[r['Slot']]==r['Npc'] for r in contacts) and
                    [(a['enpcBaseId'],a['levelRow'],a['territoryId']) for a in step['targetEnpc']]==
                    [(r['Npc'],r['Level'],r['Area']) for r in contacts if r['Npc']!=5020000],(qid,'contacts'))
            if contacts[0]['Marker']:
                r,=contacts
                require(step['type']==('content-result' if r['Npc']==5020000 else 'enter-area') and
                        [(a['levelId'],a['territoryId']) for a in step['areaRows']]==[(r['Marker'],r['Origin'])]
                        and r['Level']!=r['Marker'],(qid,'arrival'))
                step['type']='unresolved'
        return
    if qid in (67167,67169):
        folder,key=('eleven-talks','talk67') if qid==67167 else ('command-room','talk69')
        plan,=[p for p in read(SOURCE.parent/folder/'verified.json')['plans'] if p['Id']==qid]
        require(not options and reward['gil']==plan['Gil'] and
                actors==[(a['Npc'],a['Level'],a['Area']) for a in (v['Actor'] for v in plan['Steps'])],(qid,'talk'))
        for s,p in zip(steps,plan['Steps'],strict=True):
            if qid==67169 and s['seq']==3:
                require(s['type']=='talk' and p['Scenes']==[12,13] and p['Movies']==[836],'room')
                s['type']='unresolved'
            require((s['type'],s['seq'])==(p['Kind'],p['Stage']) and
                    all(a['Slot'] is None or ids[a['Slot']]==a['Npc'] for a in [p['Actor'],*p['Bound']]),(qid,'scene'))
        evidence[key]=plan
        return
    if qid==67170:
        door,=[d for d in read(WORK/'expansion-handoff/duty-dawn-bindings/verified.json')['chains']
               if d['quest']==qid and d['located']]
        inst,=q['instances']
        params={x['instruction']:x['value'] for x in raw['questParams']}
        require(actors==[(1012589,5852736,418),(1013168,5860757,418),(1012746,5860776,400)] and
                [ids[i] for i in (0,5,11,12)]==[1013168,5010000,5020000,1012746] and
                [door[k] for k in ('zone','level','eobj','slot','cfc','content','instanceZone')]==
                [418,5860760,2005463,5,39,39,1065] and
                (inst['cfcId'],inst['instanceContentId'],inst['territoryId'])==(39,39,1065) and
                (params['POPRANGE0'],params['TERRITORYTYPE0'])==(5860775,400) and reward['gil']==5000,'wyrm')
        for stage,kind,marker in [(2,'instance-entry',5883641),(3,'content-result',10189408)]:
            s=steps[stage]
            require((s['seq'],s['type'],s['areaRows'][0]['levelId'])==(stage,kind,marker) and
                    [(t['qty'],t['counter']) for t in s['todos']]==[(1,'UI8AL')], 'duty gate')
            s.update(type='unresolved',todos=[])
        return
    first=qid==67171
    require(qid in (67171,67172) and [s['seq'] for s in steps]==[0,255] and
            actors==([(1012746,5860776,400),(1013172,5860836,400)] if first else
                     [(1014110,5899672,400),(1012750,5861457,418)]) and ids[0 if first else 1]==actors[-1][0]
            and reward['gil']==(761 if first else 681) and
            options==([] if first else [(10806,1,True),(10890,1,True),(10932,1,True),(5825,5,False)]),'song')


def project_inn(evidence,q,raw):
    qid=q['questId']
    steps=q['steps']
    ids=[v['id'] for stage in raw['objectives']['sequences'] for v in stage['listeners']]
    reward=q['rewards']
    if qid==67176:
        source=read(SOURCE.parent/'67176-service/verified.json')
        casts=source['casts']
        require(source['dispatch']=='OPEN' and [len(c) for c in casts]==[6,6] and
                all(ids[slot]==npc and area==418 for cast in casts for npc,level,area,slot in cast),'ally cast')
        evidence['casts']=casts
        door,=[d for d in read(WORK/'expansion-handoff/duty-dawn-bindings/verified.json')['chains']
               if d['quest']==qid and d['located']]
        inst,=q['instances']
        require([door[k] for k in ('zone','level','eobj','slot','cfc','content','instanceZone')]==
                [419,5864780,2005548,15,34,34,1066] and
                (inst['cfcId'],inst['instanceContentId'],inst['territoryId'])==(34,34,1066) and
                [ids[i] for i in (6,13,15,18,20,21,23)]==[1012778,1012212,5010000,5020000,1012212,1013101,1013227] and
                [(s['seq'],a['levelRow'],a['territoryId']) for s in steps for a in s['targetEnpc']]==
                [(0,5864734,418),(1,5864731,418),(2,5841298,419),(5,5841298,419),(6,5858369,419),(255,5865011,419)]
                and reward['gil']==5000,'ally duty')
        for stage,kind,marker,zone in [(3,'instance-entry',5886118,1066),(4,'content-result',10181226,419)]:
            s=steps[stage]
            require((s['seq'],s['type'])==(stage,kind) and
                    [(v['levelId'],v['territoryId']) for v in s['areaRows']]==[(marker,zone)] and
                    [(t['qty'],t['counter']) for t in s['todos']]==[(1,'UI8AL')],'ally gate')
            s.update(type='unresolved',todos=[])
        require(steps[6]['type']=='talk','guard scene')
        steps[6]['type']='unresolved'
        return
    if qid in (67530,67531):
        p,=[x for x in evidence['inn'] if x['Id']==qid]
    else:
        folder,key={67174:('expansion-handoff/three-inquiries','north74'),
                    67529:('hw-base/multi-talk','herb'),67532:('hw-base/67532-inquiry','inquiry32'),
                    67175:('hw-base/67175-receipt','pass75')}[qid]
        p,=[x for x in read(WORK/folder/'verified.json')['plans'] if x['Id']==qid]
        evidence[key]=p
    if qid!=67532:
        require((q['level'],reward['gil'],reward['expFactor'],q['requirements']['previous'])==
                (p['Level'],p['Gil'],p['Factor'],p['Prior']) and
                [(x['itemId'],x['count'],x['hq']) for x in reward['optionalItems']]==
                [(x['Id'],x['Count'],x['Hq']) for x in p['Options']],(qid,'payout'))
    if qid==67174:
        require(steps[2]['type']=='talk' and [(t['qty'],t['counter']) for t in steps[2]['todos']]==
                [(3,'UI8AL')] and [s['Bit'] for s in p['Steps'] if s['Stage']==2]==[1,2,3],'three contacts')
        steps[2]['type']='unresolved'
    elif qid in (67529,67530,67531):
        trade=steps[-1] if qid==67529 else steps[1]
        require(trade['type']=='deliver-item' and
                [t['eventItemId'] for v in trade['interactions'] for t in v['tradeItems']]==[2001591+qid-67529],
                (qid,'trade'))
        trade['type']='report' if qid==67529 else 'unresolved'
    elif qid==67532:
        require(reward['gil']==496 and steps[1]['type']=='enter-area' and
                steps[1]['areaRows'][0]['levelId']==5935449 and steps[1]['targetEnpc'][0]['levelRow']==5871986,
                'inquiry')
        steps[1]['type']='unresolved'
    else:
        battle,=q['questBattles']
        require((battle['questBattleId'],battle['territoryIds'])==(109,[458]) and
                p['Steps'][4]['Scenes']==[14], 'pass battle')
        for i in (1,2):
            obj,=steps[i]['targetEobj']
            require(obj['eobjId']==2005552-i and [x['instanceId'] for x in obj['rows']]==[5865261-i] and
                    steps[i]['areaRows'][0]['levelId']==5886104, 'pass objects')
            obj['levelRow']=5865261-i
    require({s['seq'] for s in steps}=={v['Stage'] for v in p['Steps']},(qid,'stages'))
    for s in steps:
        rows=[v for v in p['Steps'] if v['Stage']==s['seq']]
        for row in rows:
            require(row.get('Kind',s['type'])==s['type'] and all(a['Slot'] is None or ids[a['Slot']]==a['Npc']
                    for a in [row['Actor'],*row.get('Bound',[])]),(qid,'slots',s['seq']))
        actors=[(a['enpcBaseId'],a['levelRow'],a['territoryId']) for a in s['targetEnpc']]
        actors.extend((a['eobjId'],a['levelRow'],a['rows'][0]['territoryId']) for a in s['targetEobj'])
        require(actors==[(a['Npc'],a['Level'],a['Area']) for a in (r['Actor'] for r in rows)],(qid,'position',s['seq']))


def project_cloud(evidence,q,raw):
    qid=q['questId']
    steps=q['steps']
    ids=[v['id'] for stage in raw['objectives']['sequences'] for v in stage['listeners']]
    actors=[(a['enpcBaseId'],a['levelRow'],a['territoryId']) for s in steps for a in s['targetEnpc']]
    if qid in (67177,67178):
        first=qid==67177
        require([s['seq'] for s in steps]==[0,255] and
                actors==([(1013227,5865011,419),(1013183,5861241,428)] if first else
                        [(1013384,5877112,418),(1013261,5895763,418)]) and
                ids[1 if first else 2]==actors[-1][0] and q['rewards']['gil']==(752 if first else 470),
                (qid,'short report'))
    elif qid in (67179,67181):
        arrival=qid==67179
        folder,key=('arrival-late','arrival79') if arrival else ('meetings','meeting81')
        plan,=[p for p in read(SOURCE.parent/folder/'verified.json')['plans'] if p['Id']==qid]
        stage=3 if arrival else 1
        require(steps[stage]['type']==('enter-area' if arrival else 'talk') and
                plan['Gil']==q['rewards']['gil'] and plan['Prior']==[qid-1] and
                actors==[(a['Npc'],a['Level'],a['Area']) for a in (p['Actor'] for p in plan['Steps'])],(qid,'contacts'))
        if arrival:
            require(steps[3]['areaRows'][0]['levelId']==10196390 and ids[10]==5020000 and
                    ids[4]==ids[11]==1013125 and plan['Steps'][3]['Movies']==[864],'arrival')
        steps[stage]['type']='unresolved'
        for s,p in zip(steps,plan['Steps'],strict=True):
            require((s['seq'],s['type'])==(p['Stage'],p['Kind']) and
                    all(a['Slot'] is None or ids[a['Slot']]==a['Npc'] for a in [p['Actor'],*p['Bound']]),(qid,'slots'))
        evidence[key]=plan
    elif qid==67180:
        params={p['instruction']:p['value'] for p in raw['questParams']}
        battle,=q['questBattles']
        require((battle['questBattleId'],battle['territoryIds'])==(107,[461]) and
                (params['EVENTRANGE0'],params['EVENTRANGE1'])==(5859631,5859634) and
                ids[2]==ids[7]==5010000 and ids[12]==1013089,'watch events')
        for i in (1,2):
            s=steps[i]
            require(s['type']=='quest-battle' and s['areaRows'][0]['levelId']==5859632+3*i and
                    [(t['qty'],t['counter']) for t in s['todos']]==[(1,'UI8AL')],('watch marker',i))
            s['type']='unresolved'
    elif qid==67182:
        plan,=[p for p in evidence['travel'] if p['Id']==qid]
        s=steps[2]
        npc,=s['targetEnpc']
        row=plan['Rows'][1]
        require(s['type']=='use-emote' and npc['levelRowKind']=='area' and npc['levelRow']==row['Marker']==5859659 and
                [v['instanceId'] for v in npc['tableRows']]==[row['Level']]==[5814536] and
                ids[row['Slot']]==npc['enpcBaseId']==1012070 and row['Action']==5 and
                [(a['levelRow'],a['territoryId']) for a in s['areaRows']]==[(5859659,401)],'bow position')
        s['type']='unresolved'
    elif qid==67183:
        walk=read(SOURCE.parent/'67183-service/verified.json')['itinerary']
        inst,=q['instanceContent']
        require((inst['cfcId'],inst['instanceContentId'],inst['territoryId'],inst['entrySeq'])==(88,20033,436,4) and
                (walk['area'],walk['wind'],walk['required'],walk['following'])==(401,401,9,67184) and
                [walk['door'][k] for k in ('zone','level','eobj')]==[401,5861483,2005517] and
                (ids[14],ids[20],ids[26])==(5010000,5020000,1014575) and
                actors==[(a['npc'],a['level'],a['area']) for a in
                         (v['target'] for v in [walk['start'],*walk['steps'],walk['end']])] and
                q['rewards']['otherReward']['id']==2 and walk['movies']==[867,868,869,870],'trial route')
        q['instances']=q['instanceContent']
        for i,kind,marker,zone in [(4,'instance-entry',5861849,436),(5,'instance-result',10187158,401)]:
            s=steps[i]
            require((s['seq'],s['type'])==(i,kind) and
                    [(a['levelRow'],a['territoryId']) for a in s['areaRows']]==[(marker,zone)],'trial gate')
            s.update(type='unresolved',todos=[])
        evidence['walk83']=walk
    else:
        require(qid==67184 and actors[0]==(1014575,5932917,401) and steps[1]['seq']==1,'trial follow')


def project_sky(evidence,q,raw):
    qid=q['questId']
    steps=q['steps']
    listeners=[v for s in raw['objectives']['sequences'] for v in s['listeners']]
    ids=[v['id'] for v in listeners]
    reward=q['rewards']
    actors=[(a['enpcBaseId'],a['levelRow'],a['territoryId']) for s in steps for a in s['targetEnpc']]
    if qid==67194:
        require(actors[0]==(1012097,5864082,478) and steps[1]['seq']==1,'next offer')
        return
    if qid==67193:
        battle,=q['questBattles']
        field=read(SOURCE.parent/'67193-field/evidence.json')['levels']
        payment=read(SOURCE.parent/'67193-payment/verified.json')
        require([(s['seq'],s['type']) for s in steps]==[(0,'accept'),(1,'talk'),(2,'talk'),(255,'report')] and
                actors==[(1012097,5864082,478),(1012416,5864081,399),(1012418,5860088,399),(1012097,5864082,478)] and
                (ids[2],ids[3],ids[5],ids[7])==(1012416,2005422,1012418,1012097) and
                (battle['questBattleId'],battle['territoryIds'],battle['linkedQuest'])==(112,[485],67193),'upland route')
        require(steps[1]['targetEnpc'][0]['tableRows'][0]['instanceId']==5860084 and
                steps[1]['areaRows'][0]['levelRow']==5864081 and
                [(field[k]['actor'],field[k]['territory']) for k in ('5860084','5860158')]==[(1012416,399),(2005422,399)],
                'upland placement')
        require(reward['gil']==760 and reward['expFactor']==400 and not reward['items'] and
                payment['options']==reward['optionalItems'],'upland reward')
        # The raw talk cannot grant credit in this fixture without a synthetic battle receipt.
        steps[1]['type']='unresolved'
        return
    require(not reward['items'] or qid==67184,(qid,'items'))
    require(not reward['optionalItems'] or qid>=67191,(qid,'options'))
    if qid==67184:
        project_cloud(evidence,q,raw)
        item,=reward['items']
        require(actors==[(1014575,5932917,401),(1013100,5859449,401),(1012195,5938118,401)] and
                (ids[3],ids[10])==(1013100,1012195) and reward['gil']==658 and
                (item['itemId'],item['count'],item['stain'])==(12048,1,0),'sky return')
    elif qid==67185:
        require(actors==[(1013386,5883615,401),(1013111,5862283,419)] and ids[5]==1013111 and
                reward['gil']==564,'sky transfer')
    elif qid<=67190:
        key='north87' if qid in (67187,67188) else 'visits86'
        plan,=[p for p in evidence[key] if p['Id']==qid]
        rows=plan['Steps']
        if qid==67189:
            require([v['eventItemId'] for v in q['items']['eventItemsUsed']]==[2001798,2001799] and
                    steps[-1]['type']=='deliver-item','bag pair')
            steps[-1]['type']='report'
        require(reward['gil']==plan['Gil'] and
                [(s['seq'],s['type']) for s in steps for a in s['targetEnpc']]==[(r['Stage'],r['Kind']) for r in rows] and
                actors==[(a['Npc'],a['Level'],a['Area']) for a in (r['Actor'] for r in rows)] and
                all(ids[a['Slot']]==a['Npc'] for r in rows for a in [r['Actor'],*r['Bound']] if a['Slot'] is not None),
                (qid,'contacts'))
    else:
        plan,=[p for p in evidence['travel'] if p['Id']==qid]
        require(plan['Issuer']==actors[0][0] and reward['gil']==plan['Gil'] and
                [(x['itemId'],x['count'],x['hq']) for x in reward['optionalItems']]==
                [(x['Id'],x['Count'],x['Hq']) for x in plan['Items']],(qid,'travel'))
        if qid==67191:
            require([v['value'] for v in raw['questParams'] if v['instruction'].startswith('TERRITORYTYPE')]==
                    [r['Area'] for r in plan['Rows'] if r['Marker']]==[399,478],'travel areas')
        for s in steps[1:]:
            rows=[r for r in plan['Rows'] if r['Stage']==s['seq']]
            require(rows and all(ids[r['Slot']]==r['Npc'] for r in rows),(qid,'slot'))
            chat=qid==67192 and s['seq']==2
            require([(a['enpcBaseId'],a['tableRows'][0]['instanceId'] if chat else a['levelRow'],a['territoryId'])
                     for a in s['targetEnpc']]==[(r['Npc'],r['Level'],r['Area']) for r in rows if r['Npc']!=5020000],
                    (qid,'placement'))
            if rows[0]['Marker']:
                require(s['type']==('talk' if chat else 'enter-area') and
                        [(a['levelRow'],a['territoryId']) for a in s['areaRows']]==[(r['Marker'],r['Origin']) for r in rows] and
                        all(listeners[r['Slot']]['uint8A']==(23 if chat else 15) and r['Action']==(23 if chat else 0)
                            for r in rows),(qid,'marker'))
                s['type']='unresolved'


def project():
    evidence = read(SOURCE / 'verified.json')
    plans = {p['Id']: p for p in evidence['plans']}
    encounters = read(SOURCE.parent/'encounter-routes/verified.json')
    plans[67128], = [p for p in encounters['plans'] if p['Id']==67128]
    evidence['encounter'] = plans[67128]
    evidence['placements']['67128'] = encounters['placements']['67128']
    require([(g['Field'],g['Limit'],len(g['Enemies'])) for s in plans[67128]['Steps'] if (g:=s.get('Group'))] ==
            [('BL',2,2),('BH',2,2),('AL',1,0)], '67128 counters')
    evidence['ridge'] = read(SOURCE.parent/'ridge-events/verified.json')['proof']
    evidence['branch']=read(SOURCE.parent/'branch-contacts/verified.json')['proof']
    evidence['forest']=read(SOURCE.parent/'forest-ranges/verified.json')['proof']
    evidence['travel']=read(SOURCE.parent/'travel-contacts/verified.json')['proof']
    evidence['inn']=[p for p in read(SOURCE.parent/'trade-routes/verified.json')['plans'] if p['Id'] in (67530,67531)]
    evidence['visits86']=[p for p in read(SOURCE.parent/'eleven-talks/verified.json')['plans'] if p['Id'] in (67186,67189,67190)]
    evidence['north87']=[p for p in read(SOURCE.parent/'multi-talk/verified.json')['plans'] if p['Id'] in (67187,67188)]
    rows = {}
    for qid in [*range(67118,67175),*range(67529,67533),*range(67175,67195),67770,67771]:
        part = 1 if qid <= 67150 else 3 if 67182<=qid<=67194 else 2 if qid<67770 else 4
        q = read(ROOT / BOOK / f'e28-xdef-hw-{part}/{qid}.json')
        raw = read(ROOT / f'data/story/msq/quests/{qid}.json')
        req = q['requirements']
        if part==3:
            category=req['classJobCategory']
            require(category==raw['requirements']['classJobCategory'] and category['id']==142 and
                    req['startClassVariant'] is None and 'categoryName' not in req,(qid,'job category'))
            req['categoryName']=category['name']
        previous = [v['id'] for v in raw['requirements']['previousQuests']]
        require(qid == q['questId'] == raw['id'] and req['previous'] == previous and
                req['previousJoin'] == 'all' and raw['requirements']['previousQuestJoin'] == 1, qid)
        if qid < 67770:
            expected = {67126: [67118], 67133: [67125, 67132], 67157:[67155], 67158:[67155], 67159:[67156,67157,67158],
                        67529:[67174], 67175:[67532]}.get(qid, [qid - 1])
            require(previous == expected and q['level'] == (58 if 67191<=qid<=67194 else 57 if 67175<=qid<=67190 else 56 if qid>=67172 else 55 if qid>=67169 else 54 if qid>=67155 else 53 if qid>=67150 else 52 if qid>=67145 else 51 if qid>=67135 else 50), ('fork', qid))
        reward = q['items']['reward'] if part==3 else q['rewards'] if 67151 <= qid < 67770 else q['items']['rewards']
        if qid==67170:
            item,=reward['items']
            require(item['itemId']==12073 and item['count']==1 and 'stain' not in item,'key reward')
            item['stain']=0
        if 67155<=qid<=67158 or 67161<=qid<=67164 or 67172<=qid<=67174 or qid==67529:
            for item,original in zip(reward['optionalItems'],raw['rewards']['optionalItems'],strict=True):
                require(item=={k:v for k,v in original.items() if k!='hq'} and type(original['hq']) is bool,(qid,'quality'))
                item['hq']=original['hq']
        for key in ('gil', 'expFactor', 'items', 'optionalItems'):
            require(reward[key] == raw['rewards'][key], ('reward', qid, key))
        q['rewards'] = reward
        # Other rows are prerequisite fixtures only. Never dispatch their intermediate stages.
        if 67184 <= qid <= 67194:
            project_sky(evidence,q,raw)
        elif 67177 <= qid <= 67183:
            project_cloud(evidence,q,raw)
        elif 67174 <= qid < 67770:
            project_inn(evidence,q,raw)
        elif 67165 <= qid <= 67173:
            project_travel(evidence,q,raw)
        elif 67160 <= qid <= 67164:
            project_forest(evidence,q,raw)
        elif 67154 <= qid <= 67159:
            project_fork(evidence,q,raw)
        elif 67152 <= qid <= 67153:
            project_duty(evidence,q,raw)
        elif 67148 <= qid <= 67151:
            project_foothill(evidence,q,raw)
        elif 67145 <= qid <= 67147:
            project_ridge(evidence,q,raw)
        elif 67137 <= qid <= 67141:
            project_after_merge(evidence,q,raw)
        elif qid == 67143:
            plan, = [p for p in read(WORK/'expansion-handoff/three-inquiries/verified.json')['plans'] if p['Id']==qid]
            evidence['inquiries'] = plan
            step = q['steps'][1]
            listeners = [v['id'] for stage in raw['objectives']['sequences'] for v in stage['listeners']]
            require(step['type']=='talk' and [(c['var'],c['max']) for c in step['counters']]==[('UI8AL',3)]
                    and plan['Field']=='UI8AL' and listeners[3:6]==[1011910,1013435,1013436], 'inquiries')
            require([(s['Stage'],s['Actor']['Npc'],s['Actor']['Level'],s['Actor']['Area']) for s in plan['Steps']] ==
                    [(s['seq'],v['enpcBaseId'],v['levelRow'],v['territoryId']) for s in q['steps'] for v in s['targetEnpc']],
                    'inquiry actors')
            step['type']='unresolved'
        elif qid == 67144:
            proof, = [p for p in read(SOURCE.parent/'early-trades/verified.json')['proof'] if p['id']==qid]
            step = q['steps'][1]
            kill, = step['kills']
            require(step['type']=='kill' and (kill['bnpcBaseId'],kill['qty'],kill['listenerConditionValues'],
                    kill['listenerRows'],kill['placement']['levelRows'])==(3988,2,[3479],[3],[]), 'parcel source')
            require((proof['base'],proof['condition'],proof['item'],proof['need'],proof['npc'],proof['level'],proof['scene'])==
                    (3988,3479,2001584,2,1012670,5856207,7) and q['items']['tradeScenes']==[7] and
                    [(v['sequence'], t['eventItemId'], t['var']) for v in q['items']['eventItemVars']
                     for t in v['items']]==[(1,2001584,'UI8BH'),(255,2001584,'UI8BH')], 'parcel report')
            step.update(type='unresolved',kills=[])
        elif 67133 <= qid <= 67136 or qid==67142:
            folder,name = {67133:('northern-receipts','boreal'),67134:('multi-talk','audience'),
                           67135:('arrival-routes','gate-67135'),67136:('eleven-talks','search'),
                           67142:('northern-receipts','theatre')}[qid]
            plan, = [p for p in read(SOURCE.parent/folder/'verified.json')['plans'] if p['Id']==qid]
            evidence[name] = plan
            prior = [plan['Prior']] if qid==67136 else plan['Prior']
            require((prior,plan['Level'],plan['Gil'],plan['Factor']) ==
                    (previous,q['level'],reward['gil'],reward['expFactor']) and
                    [(r['itemId'],r['count']) for r in reward['items']] == [(i,1) for i in plan['Fixed']]
                    and not plan['Options'] and not reward['optionalItems'], (qid,'settlement'))
            require([(s['Stage'],s['Actor']['Npc'],s['Actor']['Level'],s['Actor']['Area']) for s in plan['Steps']] ==
                    [(s['seq'],v['enpcBaseId'],v['levelRow'],v['territoryId']) for s in q['steps'] for v in s['targetEnpc']],
                    (qid,'contacts'))
            params = {v['instruction']:v.get('value') for v in raw['questParams']}
            if qid==67133:
                require((params['QUESTBATTLE0'],params['TERRITORYTYPE0'])==(105,456) and
                        [s['Scenes'] for s in plan['Steps']]==[[0,1,2],[3],[5],[10,11],[16]], 'QB105')
                q['questBattles'] = [105]
            if qid==67142:
                require((params['QUESTBATTLE0'],params['TERRITORYTYPE0'])==(108,457) and
                        [s['Scenes'] for s in plan['Steps']]==[[0,1],[5],[12],[16]], 'QB108')
                q['questBattles'] = [108]
            if qid==67135:
                listeners = [v['id'] for stage in raw['objectives']['sequences'] for v in stage['listeners']]
                require(params['TERRITORYTYPE0']==198 and listeners[1:3]==[5020000,1001029] and
                        q['steps'][1]['type']=='unknown' and plan['Steps'][1]['Movies']==[799], '67135 transit')
                q['steps'][1]['type']='unresolved'
            require([s['type'] for s in q['steps']]==['accept']+(['unresolved'] if qid==67135 else
                    ['talk']*(len(plan['Steps'])-2))+['report'], (qid,'steps'))
        elif qid in (67130,67132):
            directory, name = ('object-routes','spring') if qid==67130 else ('multi-talk','return')
            source = read(SOURCE.parent/directory/'verified.json')
            plan, = [p for p in source['plans'] if p['Id']==qid]
            evidence[name] = plan
            require((plan['Prior'],plan['Gil'],plan['Factor']) == (previous,reward['gil'],reward['expFactor'])
                    and [(s['seq'],s['type']) for s in q['steps']] ==
                        [(s['Stage'],s['Kind']) for s in plan['Steps']], (qid,'path'))
            require([(v['itemId'],v['count'],v['hq']) for v in reward['optionalItems']] ==
                    [(v['Id'],v['Count'],v['Hq']) for v in plan['Options']], (qid,'choices'))
            for s, expected in zip(q['steps'],plan['Steps'],strict=True):
                a = expected['Actor']
                if s['targetEobj']:
                    site, = source['placements']['67130']['placements']
                    obj, = s['targetEobj']
                    require(qid==67130 and site['status']=='candidate' and site['matches']==[[5857545,401,45]]
                            and (a['Npc'],a['Level'],a['Area'])==(obj['eobjId'],5857545,401)
                            and obj['levelRows'][0]['levelRow']==5857726, 'spring candidate')
                    obj['levelRow'] = a['Level']
                else:
                    npc, = s['targetEnpc']
                    require((a['Npc'],a['Level'],a['Area']) ==
                            (npc['enpcBaseId'],npc['levelRow'],npc['territoryId']), (qid,'actor'))
        elif qid == 67131:
            params = {v['instruction']:v.get('value') for v in raw['questParams']}
            require([params[k] for k in ('QUESTBATTLE0','TERRITORYTYPE0','TERRITORYTYPE1')] == [104,455,401]
                    and (req['categoryId'],reward['gil'],reward['expFactor'])==(142,1220,400), '67131 battle')
            require([(s['seq'],s['type']) for s in q['steps']] ==
                    [(0,'accept'),(1,'interact-eobj'),(2,'interact-eobj'),(3,'talk'),(4,'quest-battle'),(255,'report')]
                    and [(s['targetEobj'][0]['eobjId'],s['areaRows'][0]['levelRow']) for s in q['steps'][1:3]] ==
                    [(2005418,5936139),(2005419,5936140)]
                    and q['steps'][4]['areaRows'][0]['levelRow']==10189383, '67131 points')
            q['questBattles'] = [104]
            q['steps'][4]['type'] = 'unresolved'
        elif qid == 67125:
            plan, = [p for p in read(SOURCE.parent/'eleven-talks/verified.json')['plans'] if p['Id']==qid]
            evidence['visits'] = plan
            require((plan['Prior'],plan['Gil'],plan['Factor']) == (previous[0],reward['gil'],reward['expFactor'])
                    and [(s['seq'],s['type']) for s in q['steps']] == [(0,'accept'),(1,'talk'),(255,'report')]
                    and [s['targetEnpc'][0]['enpcBaseId'] for s in q['steps']] ==
                        [s['Actor']['Npc'] for s in plan['Steps']], '67125 actors')
            require([(v['itemId'],v['count'],v['hq']) for v in reward['optionalItems']] ==
                    [(v['Id'],v['Count'],v['Hq']) for v in plan['Options']], '67125 choices')
        elif qid == 67129:
            require([(s['seq'],s['type']) for s in q['steps']] == [(0,'accept'),(1,'use-emote'),(255,'report')]
                    and [(v['enpcBaseId'],v['levelRow']) for v in q['steps'][1]['targetEnpc']] ==
                    [(1013498,5885258),(1012359,5857497),(1012360,5857501)], '67129 targets')
            require(reward['gil']==545 and [(v['itemId'],v['count'],v['hq']) for v in reward['optionalItems']] ==
                    [(10705,1,True),(10747,1,True),(10789,1,True),(10873,1,True),(5825,5,False)], '67129 choices')
            q['steps'][1]['type'] = 'unresolved'
        elif qid == 67124:
            params = {v['instruction']:v.get('value') for v in raw['questParams']}
            listeners = [v['id'] for stage in raw['objectives']['sequences'] for v in stage['listeners']]
            require([params[k] for k in ('QUESTBATTLE0','TERRITORYTYPE0','TERRITORYTYPE1')] == [111,479,397]
                    and [listeners[i] for i in (1,6,7)] == [2005408,5020000,1012348], '67124 battle')
            require((req['categoryId'],q['issuer']['levelRow'],q['receiver']['levelRow'],reward['gil']) ==
                    (142,5856592,5856624,1399), '67124 handoff')
            require([(s['seq'],s['type']) for s in q['steps']] ==
                    [(0,'accept'),(1,'interact-eobj'),(2,'quest-battle'),(255,'report')]
                    and q['steps'][1]['targetEobj'][0]['eobjId']==2005408
                    and q['steps'][2]['areaRows'][0]['levelRow']==5856598, '67124 return')
            q['questBattles'] = [111]
            q['steps'][2]['type'] = 'unresolved'
        elif qid == 67123:
            listeners = [v for stage in raw['objectives']['sequences'] for v in stage['listeners']]
            require(listeners[4]['id']==5000000 and [(v['id'],v['layoutInstanceId']) for v in listeners[5:8]] ==
                    [(4377,5856587),(4378,5856588),(4379,5856589)], 'patrol positions')
            defines = read(ROOT / 'data/story/scenes/67123.json')['defines']
            require([defines[k]['value'] for k in ('EVENTRANGE0','EVENT_ACTION_RESCURE','ACTOR5')] ==
                    [5856600,26,1012340], 'rescue evidence')
            step = q['steps'][4]
            require((step['seq'],step['type'],[r['levelRow'] for r in step['areaRows']]) ==
                    (4,'kill',[5856623]), 'patrol display area')
            step.update(type='unresolved', kills=[])
        elif qid == 67127:
            plan, = [p for p in read(SOURCE.parent/'multi-talk/verified.json')['plans'] if p['Id']==qid]
            require([(s['Stage'],s['Actor']['Npc'],s['Actor']['Level'],s['Actor']['Area']) for s in plan['Steps']] ==
                    [(s['seq'],v['enpcBaseId'],v['levelRow'],v['territoryId']) for s in q['steps'] for v in s['targetEnpc']],
                    'northern contacts')
            require([s['Scenes'] for s in plan['Steps']]==[[0,1],[4],[7],[9]] and
                    plan['Steps'][1]['Menu']==3, 'northern choices')
            evidence['northern'] = plan
        elif qid == 67126:
            require([(s['seq'],s['type']) for s in q['steps']] ==
                    [(0,'accept'),(1,'talk'),(2,'unknown'),(3,'talk'),(255,'report')], 'route stages')
            listeners = [v['id'] for stage in raw['objectives']['sequences'] for v in stage['listeners']]
            require(listeners[4:6]==[5020000,1012353] and
                    [v['value'] for v in raw['questParams'] if v['instruction']=='TERRITORYTYPE0']==[401] and
                    [v['territoryId'] for s in q['steps'] for v in s['targetEnpc']]==[433,419,419,401,401],
                    'branch transfer')
            q['steps'][2]['type']='unresolved'
        elif qid in (67121,67122):
            first = qid == 67121
            trade, = q['items']['trade']
            item = 2001572 if first else 2001573
            require((trade['sequence'],trade['scenes'],trade['actorDefine']) ==
                    ((255,[5],'ACTOR1') if first else (1,[2],'ACTOR1')), (qid,'trade'))
            require([r['eventItemId'] for r in trade['items']] == [item] and
                    [(v['sequence'], t['eventItemId'], t['var']) for v in q['items']['eventItemVars']
                     for t in v['items']] == [(i,item,'UI8BH') for i in ([2,255] if first else [0,1])], 'event counter')
            require([(v['enpcBaseId'], v['levelRow'], v['territoryId']) for s in q['steps']
                     for v in s['targetEnpc']] == ([(1011236,5787491,397),(1011241,5787644,397),(1011241,5787644,397)]
                     if first else [(1011241,5787644,397),(1011903,5789834,397),(1011231,5787359,397)]),'contacts')
            step = q['steps'][2 if first else 1]
            if first:
                kill, = step['kills']
                require((kill['bnpcBaseId'],kill['qty'],kill['listenerConditionValues']) == (4803,3,[3471]),'parcel')
                step['kills'] = []
            require(step['type']==('kill' if first else 'deliver-item'), 'trade step')
            step['type'] = 'unresolved'
        elif qid not in plans:
            q['steps'] = [s for s in q['steps'] if s['seq'] in (0, 255)]
        else:
            plan = plans[qid]
            require((plan['Level'], plan['Prior'], plan['Gil'], plan['Factor']) ==
                    (q['level'], previous, reward['gil'], reward['expFactor']), qid)
            require([(r['itemId'], r['count'], r['hq']) for r in reward['optionalItems']] ==
                    [(r['Id'], r['Count'], r['Hq']) for r in plan['Options']], 'choices')
            require([s['seq'] for s in q['steps']] == sorted({s['Stage'] for s in plan['Steps']}), 'stages')
            for s in q['steps']:
                steps = [v for v in plan['Steps'] if v['Stage'] == s['seq']]
                actors = [v['Actor']['Npc'] for v in steps]
                require(actors == [v['enpcBaseId'] for v in s['targetEnpc']] +
                        [v['eobjId'] for v in s['targetEobj']], (qid, 'actors'))
                if s['targetEobj']:
                    listeners = [v for stage in raw['objectives']['sequences'] for v in stage['listeners']]
                    found = sorted((v['layoutInstanceId'], v['id'], slot)
                                   for slot,v in enumerate(listeners) if v['kind']=='BNpcBase')
                    projected = {(e['levelRow'], k['bnpcBaseId']) for k in s['kills']
                                 for e in k['placement']['levelRows']}
                    missing = {(level, base) for level,base,slot in found} - projected
                    require(missing == ({(6185519,5538),(6200475,5539)} if qid == 67771 else set())
                            and projected | missing == {(a,b) for a,b,_ in found}, ('placements',qid))
                    expected = sorted((e['Level'], e['Base'], e['Slot'])
                                      for v in steps for e in v['Group']['Enemies'])
                    require(found == expected and len(set(found)) == len(found), (qid, 'groups', found, expected))
                    groups = evidence['placements'][str(qid)]['groups']
                    for obj, v, site in zip(s['targetEobj'], steps, groups, strict=True):
                        actor, group = v['Actor'], v['Group']
                        require((site['actor'], site['slot'], site['instance'], site['area'], site['flag']) ==
                                (actor['Npc'], actor['Slot'], actor['Level'], actor['Area'], group['Bit']) and
                                listeners[actor['Slot']]['id'] == obj['eobjId'], (qid, 'site'))
                        require(group['Limit'] == (1 if qid==67128 and actor['Npc']==2005411 else len(group['Enemies'])) and
                                [r[:5] for r in site['enemies']] ==
                                [[r['Level'], r['Base'], r['Slot'], 'GetQuestUI8'+group['Field'], group['Limit']]
                                 for r in group['Enemies']], (qid, 'counter'))
                        obj['levelRow'] = actor['Level']
                    # The old probe checks complete groups via host receipts, never ordinary kill credit.
                    s['kills'] = []
                s['type'] = steps[0]['Kind']
        rows[qid] = q
    return evidence, list(rows.values())


def run():
    evidence, rows = project()
    with tempfile.TemporaryDirectory(prefix='patrol-') as tmp:
        tree = Path(tmp)
        env = {k:v for k,v in os.environ.items() if not k.startswith('OF_')}
        env.update(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=tmp, DOTNET_NOLOGO='1', DOTNET_CLI_TELEMETRY_OPTOUT='1',
                   DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='1', MSBuildEnableWorkloadResolver='false',
                   NuGetAudit='false', GIT_CEILING_DIRECTORIES=tmp)
        def invoke(*args):
            result = subprocess.run(args, cwd=tree, env=env, capture_output=True, timeout=300)
            if result.returncode:
                raise RuntimeError((result.stdout + result.stderr).decode('utf8', 'replace')[-2400:])
            return result.stdout
        runs = tree / 'src/Reimagined.Runs'
        for d in ['src/Reimagined.Runs', 'data/jobs', 'data/original-client/items']:
            shutil.copytree(ROOT / d, tree / d, ignore=shutil.ignore_patterns('obj','bin','.git','__pycache__'))
        shutil.copytree(ROOT/'data/original-client/travel',tree/'data/original-client/travel')
        (tree/'config/travel').mkdir(parents=True)
        shutil.copyfile(ROOT/'config/travel/flight.json',tree/'config/travel/flight.json')
        # The earlier patch predates CityFlights. Keep the current declaration body and desk data.
        travel = runs/'ClientTravel.cs'
        code = travel.read_text(encoding='utf8')
        marker = 'public sealed class TravelCatalog'
        require(code.count(marker)==1 and 'CityFlights' in code, 'travel drift')
        travel.write_text(code.replace(marker,'public sealed partial class TravelCatalog'),encoding='utf8')
        patch = (WORK/'expansion-handoff/flight-currents/flight-currents.patch').read_text(encoding='utf8')
        offset = patch.index('diff --git a/src/Reimagined.Runs/CurrentFlight.cs')
        require(patch.count('Telepo=Telepo,Flight=Flight')==1, 'travel projection')
        flight = tree/'flight.patch'
        flight.write_text(patch[offset:].replace('Telepo=Telepo,Flight=Flight','Telepo=Telepo,Flight=Flight,CityFlights=CityFlights'),encoding='utf8',newline='\n')
        invoke('git','apply','--no-index','--check',flight)
        invoke('git','apply','--no-index',flight)
        (tree / BOOK).mkdir(exist_ok=True)
        for p in [BOOK / 'quest-exp.json', Path('data/original-client/charamake-tc.json')]:
            shutil.copyfile(ROOT / p, tree / p)
        (tree / BOOK / 'complete.json').write_text(json.dumps(dict(quests=rows)), encoding='utf8')
        (tree / 'scoutroute.json').write_text(json.dumps(evidence['plans']), encoding='utf8')
        for name in ('spring','return','boreal','audience','gate-67135','search','lines','room','collection','theatre','inquiries','ridge','hermit','rows','contacts','walk','branch','flowers','mog','north60','forest','object63','travel','talk67','talk69',
                     'north74','inn','herb','inquiry32','pass75','casts','arrival79','meeting81','walk83','visits86','north87'):
            (tree / f'{name}.json').write_text(json.dumps(evidence[name]), encoding='utf8')
        (tree / 'visits.json').write_text(json.dumps(evidence['visits']), encoding='utf8')
        (tree / 'encounter.json').write_text(json.dumps(evidence['encounter']), encoding='utf8')
        (tree / 'northern.json').write_text(json.dumps(evidence['northern']), encoding='utf8')
        gates = read(SOURCE.parent/'arrival-routes/verified.json')['plans']
        for qid in (67122,67126):
            plan, = [p for p in gates if p['Id']==qid]
            q, = [r for r in rows if r['questId']==qid]
            require([(s['Stage'],s['Actor']['Npc'],s['Actor']['Level'],s['Actor']['Area']) for s in plan['Steps']] ==
                    [(s['seq'],v['enpcBaseId'],v['levelRow'],v['territoryId']) for s in q['steps'] for v in s['targetEnpc']], 'gate position')
            (tree / f'gate-{qid}.json').write_text(json.dumps(plan), encoding='utf8')
        for ref in evidence['patches'] + ['hw-base/early-trades/pay.patch','hw-base/early-trades/parcel.patch',
                                          'hw-base/arrival-routes/gatearrival.patch',
                                          'hw-base/patrol-events/pay.patch','hw-base/patrol-events/patrol.patch',
                                          'hw-base/multi-talk/northerntalk.patch',
                                          'expansion-handoff/battle-transitions/battle-transition.patch',
                                          'hw-base/battle-returns/returns.patch','hw-base/67124-receipts/trail.patch',
                                          'hw-base/encounter-routes/patrolroute.patch',
                                          'hw-base/eleven-talks/ishgardvisits.patch',
                                          'hw-base/cheer-67129/pay.patch','hw-base/cheer-67129/cheer.patch',
                                          'hw-base/object-routes/highlandobject.patch','hw-base/67131-look/look.patch',
                                          'hw-base/67131-bridge/bridge.patch','hw-base/67131-payment/payment.patch',
                                          'hw-base/northern-receipts/borealtalk.patch',
                                          'hw-base/67137-dialogue/dialogue.patch','hw-base/67137-payment/payment.patch',
                                          'hw-base/shared-marker/marker.patch','hw-base/command-room/commandroom.patch',
                                          'expansion-handoff/three-inquiries/threeinquiries.patch',
                                          'hw-base/ridge-events/pay.patch','hw-base/ridge-events/ridge.patch',
                                          'takeover3/arr-crystal/ridge-report.patch',
                                          'hw-base/foothill-trades/pay.patch','hw-base/foothill-trades/foothill.patch',
                                          'hw-base/67151-layout/pay.patch','hw-base/67151-layout/trailreport.patch',
                                          'takeover3/arr-crystal/trail-report.patch',
                                          'expansion-handoff/contact-settlement/settle.patch',
                                          'expansion-handoff/duty-admission/admission.patch',
                                          'expansion-handoff/duty-paired-evidence/paired-objective.patch',
                                          'expansion-handoff/contact-complete/prologue.patch',
                                          'hw-base/67153-service/walk.patch','hw-base/67153-service/plan.patch',
                                          'hw-base/three-returns/ridge.patch','hw-base/branch-contacts/branch.patch',
                                          'hw-base/branch-contacts/pay.patch',
                                          'hw-base/mog-dialogues/independent.patch','hw-base/mog-dialogues/mog.patch',
                                          'takeover3/arr-crystal/mog-guard.patch',
                                          'hw-base/forest-ranges/forest.patch','hw-base/forest-ranges/pay.patch',
                                          'hw-base/travel-contacts/pay.patch','hw-base/travel-contacts/travel.patch',
                                          'expansion-handoff/seven-reports/payout.patch','expansion-handoff/seven-reports/reports.patch',
                                          'hw-base/67171-service/song.patch','hw-base/67170-service/wyrm.patch',
                                          'hw-base/trade-routes/inndelivery.patch','hw-base/67532-inquiry/inquiry67532.patch',
                                          'hw-base/67175-receipt/passproofroute.patch','hw-base/67176-service/ally.patch',
                                          'hw-base/67177-service/change.patch','hw-base/arrival-late/aetherarrival.patch',
                                          'hw-base/67180-watch/watch.patch','hw-base/meetings/meeting-hw.patch',
                                          'hw-base/67183-service/plan.patch','hw-base/67185-service/sky.patch',
                                          'hw-base/67193-payment/upland.patch']:
            patch = (WORK / ref).resolve()
            require(patch.is_relative_to(WORK) and patch.suffix == '.patch', ref)
            invoke('git','apply','--no-index','--check',patch)
            invoke('git','apply','--no-index',patch)
        # Old guard context predates two live report gates. Use its exact added lines in the copy only.
        guard = (SOURCE.parent/'early-trades/guard.patch').read_text(encoding='utf8')
        lines = [line[1:] for line in guard.splitlines() if line.startswith('+ ')]
        host = runs / 'RunService.Quests.cs'
        body = host.read_text(encoding='utf8')
        marker = '        if (rules.CompleteBlock(log, q, npc) is { } why) return Refuse("complete", questId, why);'
        require(len(lines)==3 and body.count(marker)==1 and 'pending-event-item-transfer' not in body, 'guard drift')
        body = body.replace(marker,'\n'.join(lines)+'\n'+marker)
        guard = (SOURCE.parent/'ridge-events/guard.patch').read_text(encoding='utf8')
        lines = [line[1:] for line in guard.splitlines() if line.startswith('+ ')]
        marker = '        var (ok, reason, entry) = rules.Talk(LogOf(career), q, npc);'
        require(len(lines)==3 and body.count(marker)==1 and 'pending-ridge-contact' not in body, 'ridge guard drift')
        body=body.replace(marker,'\n'.join(lines)+'\n'+marker)
        guard=(SOURCE.parent/'foothill-trades/guard.patch').read_text(encoding='utf8')
        lines=[line[1:] for line in guard.splitlines() if line.startswith('+ ')]
        marker='        if (rules.CompleteBlock(log, q, npc) is { } why) return Refuse("complete", questId, why);'
        require(len(lines)==3 and body.count(marker)==1 and 'out var foothill' not in body, 'foothill guard')
        body=body.replace(marker,marker+'\n'+'\n'.join(lines))
        for folder,method in (('67151-layout','TrailReportManaged'),('branch-contacts','BranchManaged'),
                              ('forest-ranges','ForestManaged'),('travel-contacts','TravelManaged')):
            guard=(SOURCE.parent/folder/'guard.patch').read_text(encoding='utf8')
            lines=[line[1:] for line in guard.splitlines() if line.startswith('+ ')]
            for op,line in zip(('talk','interact','event-enemy-kill','complete'),lines,strict=True):
                marker='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+op+'", questId, "unknown-quest");'
                require(body.count(marker)==1 and method+'(questId)' in line and
                        'Refuse("'+op+'"' in line and line not in body, folder+' guard '+op)
                body=body.replace(marker,line+'\n'+marker)
        host.write_text(body,encoding='utf8')
        patrol = runs / 'ScoutRouteJourney.cs'
        text = patrol.read_text(encoding='utf8')
        require(text.count(' ScoutRoute(') == 2, 'lookup drift')
        patrol.write_text(text.replace(' ScoutRoute(', ' LookupPatrolRoute('), encoding='utf8')
        fixture = (WORK / 'ew-base/70284-service/BeforeChain.cs.in').read_text(encoding='utf8')
        fixture = fixture.replace('int prior,int level','int[] prior,int level').replace(
            'QRules().Catalog.Find(prior)==null','prior.Any(x=>QRules().Catalog.Find(x)==null)').replace(
            'log.Completed.Add(prior);','foreach(var id in prior)log.Completed.Add(id);')
        (runs / 'BeforeChain.cs').write_text(fixture, encoding='utf8')
        shutil.copyfile(Path(__file__).with_name('PatrolTraining.cs.inc'),runs/'PatrolTraining.cs')
        probe = tree / 'probe'
        probe.mkdir()
        text = (SOURCE / 'Probe.cs').read_text(encoding='utf8')
        require(text.count('var book=QuestCatalog.Load') == 1, 'missing error boundary')
        text = text.replace('var book=QuestCatalog.Load', 'try {\nvar book=QuestCatalog.Load', 1)
        branch = Path(__file__).with_name('PatrolBranches.cs.inc').read_text(encoding='utf8')
        branch += Path(__file__).with_name('PatrolFollowups.cs.inc').read_text(encoding='utf8')
        for part in ('PatrolObjects.cs.inc', 'PatrolBattle.cs.inc', 'PatrolVisits.cs.inc', 'PatrolCheer.cs.inc',
                     'PatrolSpring.cs.inc', 'PatrolBridge.cs.inc', 'PatrolReturn.cs.inc',
                     'PatrolBoreal.cs.inc', 'PatrolAudience.cs.inc', 'PatrolSearch.cs.inc',
                     'PatrolRescuePayment.cs.inc', 'PatrolMarker.cs.inc', 'PatrolRoom.cs.inc',
                     'PatrolPass.cs.inc', 'PatrolCollection.cs.inc', 'PatrolInquiries.cs.inc', 'PatrolParcel.cs.inc',
                     'PatrolRidge.cs.inc', 'PatrolFoothill.cs.inc', 'PatrolHermit.cs.inc', 'PatrolLayout.cs.inc','PatrolLookout.cs.inc',
                     'PatrolMog.cs.inc','PatrolNorth60.cs.inc','PatrolObject63.cs.inc',
                     'PatrolTalk67.cs.inc','PatrolWyrm.cs.inc','PatrolSongs.cs.inc',
                     'PatrolNorth74.cs.inc','PatrolInn.cs.inc','PatrolInquiry32.cs.inc','PatrolPass75.cs.inc','PatrolAlly.cs.inc',
                     'PatrolChange.cs.inc','PatrolArrival79.cs.inc','PatrolWatch.cs.inc','PatrolMeeting.cs.inc','PatrolTrial83.cs.inc',
                     'PatrolSky.cs.inc','PatrolVisit86.cs.inc','PatrolNorth87.cs.inc','PatrolUpland.cs.inc'):
            branch += '\n' + Path(__file__).with_name(part).read_text(encoding='utf8') + '\n'
        anchor = 'foreach(var p in paths){'
        require(text.count(anchor) == 1, 'probe loop')
        text = text.replace('int n=0,checks=0,denied=0,paid=0;', 'int handoffs=0,n=0,checks=0,denied=0,paid=0;')
        text = text.replace('var before=(checks,denied,paid);','var before=(checks,denied,paid,handoffs);')
        text = text.replace('(checks,denied,paid)=before;', '(checks,denied,paid,handoffs)=before;')
        text = text.replace('new{checks,denied,paid,retries,routes=', 'new{checks,denied,paid,retries,handoffs,routes=')
        branch += Path(__file__).with_name('PatrolTrades.cs.inc').read_text(encoding='utf8')
        records = []
        for part in ('PatrolTrial.cs.inc','PatrolPeak.cs.inc','PatrolBranches55.cs.inc','PatrolForest.cs.inc','PatrolTravel.cs.inc'):
            code,definitions = Path(__file__).with_name(part).read_text(encoding='utf8').split('// RECORDS')
            branch += '\n'+code+'\n'
            records.append(definitions)
        text = text.replace('using Reimagined.Runs;', 'using Reimagined.Runs;\nusing M=Reimagined.Runs.ContactPrologue;\nusing D=Reimagined.Runs.DutyContact;\nusing B=Reimagined.Runs.PairedAdmission;')
        text = text.replace(anchor, branch + '\n' + anchor)
        anchor = '            Check(inv.Gil==balance+(end?path.Gil:0),"gil");'
        require(text.count(anchor) == 1, 'settlement')
        text = text.replace(anchor, anchor + """
            if(path.Id==67120){
                var next=svc.QuestAccept(Op(),67121,book.Find(67121)!.IssuerNpc);
                if(next.Accepted!=end || (!end && next.Reason!="prerequisite"))
                    throw new InvalidDataException($"67121 after {stage}: {next.Reason}");
            }""")
        seed = 'path.Prior.Where(x=>x!=missing).ToArray()'
        require(text.count(seed)==1, 'initial prerequisites')
        text = text.replace(seed, 'path.Id==67120 && missing==0 ? new[]{67118,67119} : '+seed)
        # Insert after the last reopened service is disposed, inside the patrol's step loop.
        boundary = '        }\n    }\n}\n// Test-only prerequisite snapshots.'
        require(text.count(boundary)==1, 'patrol end')
        text = text.replace(boundary,'        }\n        if(end && path.Id==67120){VerifyTrades(Open,serial,order,pick);VerifyRescue(Open,serial,order,pick%4);FinishNorthern(Open,order,pick,true);handoffs++;}\n    }\n}\n// Test-only prerequisite snapshots.')
        text += '\n} catch(Exception e) { Console.Error.WriteLine(e); Environment.ExitCode=1; }\n'
        # Partition entire characters. Preserve serial-based choices even for skipped permutations.
        shard_anchor = 'int serial=0;'
        require(text.count(shard_anchor)==1 and text.count('scoutroute-{serial}.json')==1, 'character isolation')
        text = text.replace(shard_anchor, shard_anchor + """
int shard=int.Parse(args[0]), workers=int.Parse(args[1]), coverage=0;
if(workers<1 || workers>6 || shard<0 || shard>=workers)throw new InvalidDataException("worker");
""").replace('scoutroute-{serial}.json','scoutroute-{shard}-{serial}.json')
        start = '    for(int attempt=0;;attempt++){'
        require(text.count(start)==1 and text.count('VerifyBranches();')==1, 'probe partition')
        text = text.replace(start, """
    if((missing!=0?0:order%workers)!=shard){serial++;return;}
""" + start).replace('VerifyBranches();','if(shard==0) VerifyBranches();')
        text = text.replace('handoffs++;','handoffs++;coverage|=1<<(order*5+pick);')
        text = text.replace('retries,handoffs,routes=', 'retries,handoffs,coverage,shard,routes=')
        text += '\n'.join(records)+'\n'
        (probe / 'Program.cs').write_text(text, encoding='utf8')
        (probe / 'probe.csproj').write_text("""<Project Sdk="Microsoft.NET.Sdk">
          <PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup>
          <ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup>
        </Project>""", encoding='utf8')
        (tree / 'offline.config').write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        invoke(SDK, 'restore','probe','--configfile','offline.config','--disable-build-servers')
        invoke(SDK, 'build','probe','--disable-build-servers','--no-restore','-p:UseSharedCompilation=false')
        workers = min(6,os.cpu_count() or 1)
        def replay(index):
            raw = invoke(SDK,probe/'bin/Debug/net8.0/probe.dll',str(index),str(workers))
            output = raw.splitlines()
            part = json.loads(output[-1])
            for level in (55,56,57,58):
                prefix=f'offline level{level} XP '.encode()
                part[str(level)]=[int(s.split(b'+')[-1]) for s in output if s.startswith(prefix)]
            part['level54'] = [int(s.split(b'+')[-1]) for s in output if s.startswith(b'offline level54 XP ')]
            part['fieldXP'] = [int(s.split(b'+')[-1]) for s in output if s.startswith(b'offline field XP ')]
            expected = sum(31 << (5*i) for i in range(index,6,workers))
            require(part['shard']==index and part['coverage']==expected and
                    part['handoffs']==bin(expected).count('1') and
                    part['routes']==evidence['result']['routes'], ('worker',index,part))
            return part
        with ThreadPoolExecutor(max_workers=workers) as pool:
            parts = list(pool.map(replay,range(workers)))
        result = {key:sum(p[key] for p in parts) for key in ('checks','denied','paid','retries','handoffs')}
        xp = [x for part in parts for x in part['fieldXP']]
        xp54=[x for part in parts for x in part['level54']]
        require(len(xp54)==30 and min(xp54)>=0,'level 54 practice')
        for level in ('55','56','57','58'):
            values=[x for part in parts for x in part[level]]
            require(len(values)==30 and min(values)>=0,'practice '+level)
            result['level'+level]=sorted(set(values))
        result.update(level54=sorted(set(xp54)),routes=parts[0]['routes'],workers=workers,practiceCases=len(xp),fieldXP=sorted(set(xp)))
        for k in ('checks','denied','paid','routes'):
            require(result[k] == evidence['result'][k], result)
        require(result['handoffs'] == 30, result)
        print('PASS 30 continuous synthetic 67120..67193 plus 67529..67532 settlements to 67194 acceptance after seeded 67118/67119')
        print('PASS isolated patrol, synthetic prerequisites and receipts', result)


if __name__ == '__main__':
    if sys.argv[1:] == ['--check']:
        project()
        print('PASS 81 HW prerequisites, patrol placements, 67121/67122 trades, 67123 rescue, 67124 battle, 67125 talks, 67126 transfer, 67127 contacts, 67128 objects, 67129 targets and 67130..67194 and 67529..67532 handoffs')
    elif not sys.argv[1:]:
        run()
    else:
        raise SystemExit('expected --check or no arguments')
