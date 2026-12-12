"""Audit objective wording, placed exits and local observation identities for each solo CFC."""
from collections import Counter,defaultdict
from pathlib import Path
import gzip
import hashlib
import json
import re
import sys
import unicodedata

HERE=Path(__file__).resolve().parent
CODEX=HERE.parents[1]
ROOT=CODEX.parents[1]
sys.path.insert(0,str(CODEX/'sb-base/tools'))
from routes import scan
from layouts import audit

# Reviewed row ids, never a runtime sequence or a declaration that the last one wins.
SELECT={
167:[10421,10422,10428],194:[13300,13301,13334,13335],222:[14218,14219,14221],
237:[14800,14801,14802,14803],246:[15200,15205,15250,15251,15253,15254,15255,15256,15257],
269:[17000,17001,17002],282:[18300,18301],582:[19600,19601,19602,19603],
609:[20300,20301],648:[21200,21201],681:[22600,22673],680:[22700,22701,22702,22703,22704,22707],
702:[23800,23801],724:[24200,24202],743:[25700,25701],764:[26300,26301,26302,26303],
780:[26800,26801,26803,26804,26805],812:[31603,31604,31605,31606,31607,31609,31610],
793:[30406,30431,30434],795:[32400],804:[31500],798:[],865:[33420,33421],867:[33708],
885:[34800,34801,34802,34803,34805],874:[33130,33131],910:[35528,35531],
960:[37734,37735,37740,37742,37744,37746,37750],828:[38500],983:[38900,38901,38902],
982:[39200],998:[39700,39701,39702,39703,39704,39706,39707,39709,39710],1009:[41000,41001,41002,41003]}
def read(p):return json.loads(p.read_bytes())
def normalize(s):return ''.join(c for c in unicodedata.normalize('NFKC',s) if c.isalnum())
def emit(name,obj):(HERE/name).write_text(json.dumps(obj,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
def main():
    links=read(HERE.parent/'director-families/bindings.json')
    assert len(links)==len(SELECT)==33 and set(SELECT)=={r['cfc'] for r in links}
    cf=dict(scan('ContentFinderCondition',[1,2,3,43]))
    ic=dict(scan('InstanceContent',[8,13,14,15,63,64,70]))
    text=dict(scan('InstanceContentTextData',[0]))
    zones=dict(scan('TerritoryType',[0,1,10]))
    bs=dict(scan('BNpcBase',[3,5]));names=dict(scan('BNpcName',[0]))
    en=dict(scan('EObjName',[0]));exitIds={n for n,(name,) in en.items() if name=='退出點'}
    assert 2000139 in exitIds
    level=defaultdict(list)
    tids={cf[r['cfc']][0] for r in links}
    for lid,(z,typ,obj,x,y,zc) in scan('Level',[9,5,6,0,1,2]):
        if z in tids and obj in exitIds:level[z].append(dict(level=lid,type=typ,object=obj,pos=[x,y,zc]))
    source=ROOT/'work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/all_game_object_observations.jsonl.gz'
    test=re.compile(rb'"zone_id"\s*:\s*(\d+)')
    observed=defaultdict(Counter); exits=defaultdict(set)
    with gzip.open(source,'rb') as stream:
        for raw in stream:
            m=test.search(raw)
            if not m or int(m[1]) not in tids:continue
            r=json.loads(raw);zone=int(m[1]);base=int(r.get('base_id') or 0);nid=int(r.get('nid') or 0)
            if r['objecttype']=='BattleNpc' and nid and base:observed[zone][nid,base]+=1
            if r['objecttype']=='EventObj' and base in exitIds:exits[zone].add((base,r['x'],r['y'],r['z']))
    output=[]; report=['# 33 個單人劇情場次的目標與出場核對','','以下是可回到本機列號核對的顯示目標。所有場次的最終勝利事件及返回落點仍 OPEN。原生首領欄、同名候選及退出物件另見 evidence.json。','','|CFC／區域|原生顯示目標節錄（文字列）|原生首領 Base|文字命中的名稱／Base 組數|退出點區域觀測|','|---|---|---:|---:|---:|']
    for binding in links:
        n=binding['cfc'];content=binding['content']
        z,typ,code,name=cf[n];back,boss,lo,hi,sg,todo,talk=ic[content]
        zonename,bg,back2=zones[z]
        assert typ==1 and back==back2==n and code==content and 0<lo<=hi
        corpus=[{'id':i,'text':text[i][0]} for i in range(lo,hi+1) if i in text and text[i][0]]
        objectives=[{'id':i,'text':text[i][0]} for i in SELECT[n]]
        assert all(lo<=r['id']<=hi and r['text'] for r in objectives)
        matches=[]
        for (nid,base),count in sorted(observed[z].items()):
            label=names.get(nid,[''])[0]
            key=normalize(label)
            rows=[r['id'] for r in objectives if len(key)>=2 and key in normalize(r['text'])]
            if not rows and (not boss or base!=boss):continue
            rank,model=bs.get(base,[None,None])
            matches.append(dict(nameId=nid,label=label,base=base,rows=count,rank=rank,model=model,
                                objectiveRows=rows,equalsICBoss=bool(boss and base==boss)))
        marker=ROOT/'state/conversion-cache/territories'/Path(bg).stem/'scene/markers.json'
        markerInfo=None
        if marker.exists():
            data=read(marker);mk=data['markers']
            sceneExits=[dict(instance=x.get('InstanceId'),target=x.get('destination',{}).get('territoryType'),layer=x.get('layer'),pos=x.get('position')) for x in mk.get('exits',[])]
            sceneObjs=[]
            for x in mk.get('eventObjects',[]):
                base=(x.get('native') or x.get('nativeData') or {}).get('BaseId')
                if base in exitIds:sceneObjs.append(dict(instance=x.get('InstanceId'),base=base,pos=x.get('position'),layer=x.get('layer')))
            markerInfo=dict(file=marker.relative_to(ROOT).as_posix(),territoryTypes=data.get('territoryTypes',[]),sharesBgWith=sorted(k for k,v in zones.items() if v[1]==bg and k!=z),exits=sceneExits,exitObjects=sceneObjs)
        bossBase=None if not boss else dict(id=boss,rank=bs[boss][0],model=bs[boss][1])
        overlap=defaultdict(set)
        for a in matches:overlap[a['label']].add(a['base'])
        verdict='explicit-victory-goal-without-event' if n==167 else ('displayed-stage-goal-without-final-event' if objectives else 'dialogue-only-in-reviewed-range')
        observedExit=sorted(exits[z])
        output.append(dict(**binding,zone=z,name=name,bg=bg,objectiveRange=[lo,hi],nativeNonemptyTextRows=len(corpus),textSHA256=hashlib.sha256(json.dumps(corpus,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),objectives=objectives,firstRow=corpus[0],lastRow=corpus[-1],judgment=verdict,contentDirectorManagedSG=sg,contentTodo=todo,contentDirectorBattleTalk=talk,
                           nativeBoss=bossBase,observedBattleNameBasePairs=len(observed[z]),nameAndBaseCandidates=matches,
                           sameLabelMultipleBases={key:sorted(val) for key,val in overlap.items() if len(val)>1},
                           namedExitLevelRows=level[z],namedExitObservations=observedExit,marker=markerInfo,returnAnchor=None,authoritativeWin=None))
        summary='；'.join(f"{r['id']} {r['text']}" for r in objectives[:3]) if objectives else '只有對話，未辨識通關指令'
        report.append(f'|{n}／{z}|{summary}|{boss or "未列"}|{len(matches)}|{len(observedExit)}|')
    assert [r['nativeBoss']['id'] for r in output if r['nativeBoss']]==[4739,3818]
    assert {a['base'] for r in output if r['cfc']==867 for a in r['nameAndBaseCandidates'] if a['nameId']==2143}=={9020,14643}
    toolSHA=audit(ROOT,HERE,output,exitIds)
    emit('evidence.json',dict(sceneBridgeSHA256=toolSHA,sourceBinding='work/codex/expansion-handoff/director-families/bindings.json',observationSource=source.relative_to(ROOT).as_posix(),namedExitObjects=sorted(exitIds),instances=output))
    (HERE/'instances.md').write_text('\n'.join(report)+'\n',encoding='utf8')
    print('objectives',sum(len(r['objectives']) for r in output),'observed zones',sum(bool(r['observedBattleNameBasePairs']) for r in output),'same-name',[(r['cfc'],r['sameLabelMultipleBases']) for r in output if r['sameLabelMultipleBases']],'exitobs',[(r['cfc'],len(r['namedExitObservations'])) for r in output if r['namedExitObservations']],'exitLevels',sum(len(r['namedExitLevelRows']) for r in output))
if __name__=='__main__':
    main()
    from secondary import append
    append(HERE,ROOT,scan)
