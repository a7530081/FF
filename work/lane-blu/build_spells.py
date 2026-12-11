import sys,json,re,collections
sys.path.insert(0,'tools/job_audit'); sys.path.insert(0,'work/lane-blu')
from pathlib import Path
import local_excel as L
from sources_data import S
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
base={b['number']:b for b in json.load(open('work/lane-blu/base.json',encoding='utf-8'))}
gen={a['id']:a for a in json.load(open('data/jobs/generated/blu/actions.json',encoding='utf-8'))['actions']}
en=json.load(open('work/world-evidence-pack/v2/research_missing_rules/drops/FFXIVGachaSpreadsheet/source/website/static/sheets/bNpcNames.json',encoding='utf-8'))
bn=L.read_sheet(R,'BNpcName',None,source_columns={0}).rows
PI=json.load(open('work/lane-blu/placement-index.json',encoding='utf-8')); placed=PI['place']; dutyidx=PI['duties']
cfcrows=L.read_sheet(R,'ContentFinderCondition',None).rows
pnrows=L.read_sheet(R,'PlaceName',None,source_columns={0}).rows
amatch=json.load(open('work/lane-blu/action-name-matches.json',encoding='utf-8'))
quests={68728:'自稱青魔道士的男子',68729:'藍色假面誕生',68730:'青出於藍',68731:'青色吐息',68732:'青雲之志',68733:'晴天霹靂',68734:'第二代藍色假面',69269:'進一步的可能性',69268:'蒼藍的新領域',69270:'挑戰者出現！',69271:'在銅鈴銅山大發雷霆之人',69272:'真正的齊格弗里德',69525:'紅蓮模仿者',69526:'蒙面鬥將大會與青色頭巾',69527:'挑戰者藍色假面',69528:'探親的黃金頭巾',69529:'模仿師格格',70309:'拯救客源',70310:'霧鬚王的左右手',70311:'森林裡的強盜',70312:'鬥技場上的尖銳槍'}
enidx=collections.defaultdict(list)
for k,v in en.items():
    n=(v.get('En') or '').strip().lower()
    if n: enidx[n].append(int(k))
totems={23310:(20,2199,'學習5種青魔法'),23312:(30,2244,'學習10種青魔法'),25012:(13,2244,'學習10種青魔法'),23311:(22,2200,'學習20種青魔法'),23313:(39,2205,'完成10種假面狂歡關卡'),23314:(42,2207,'完成20種假面狂歡關卡'),28643:(71,2447,'學習50種青魔法'),28644:(72,2449,'完成30種假面狂歡關卡'),32867:(88,2725,'青魔道士Lv70(魔書中的領悟7)'),32868:(95,2726,'學習100種青魔法'),32869:(100,2726,'學習100種青魔法'),40477:(109,3316,'青魔道士Lv80(魔書中的領悟8)'),40478:(117,3317,'學習120種青魔法')}
tmap={v[0]:(k,v[1],v[2]) for k,v in totems.items()}

def state(i,b):
    """INF three-state: placed-in-matching-place / placed-elsewhere / absent (name join is INF)"""
    c7=b['col7']; c5=b['col5']
    if c7==4:
        for d in dutyidx.get(str(c5),[]):
            if i in (d['bossBnpcNameIds'] or []): return {'state':'placed-in-matching-duty','file':d['file']}
        if str(c5) in dutyidx: return {'state':'duty-file-exists-boss-not-matched','files':[d['file'] for d in dutyidx[str(c5)]][:2]}
        if any(i in (d['bossBnpcNameIds'] or []) for v in dutyidx.values() for d in v): return {'state':'placed-elsewhere'}
        return {'state':'absent'}
    ps=placed.get(str(i),[])
    if c7==1:
        hit=[p for p in ps if p['placeNameId']==c5]
        if hit: return {'state':'placed-in-matching-place','file':hit[0]['file']}
    if ps: return {'state':'placed-elsewhere','example':ps[0]['file'],'placeNameId':ps[0]['placeNameId']}
    return {'state':'absent'}
out=[]
for n in range(1,125):
    b=base[n]; g=gen[b['actionId']]; sh=g['sheet']; pl=g['parsed']['levelBrackets']
    enname,methods,mons,note=S[n]
    resolved=[]
    for m in mons:
        ids=enidx.get(m.lower(),[])
        resolved.append({'en':m,'bnpcNameIds':[{'id':i,'tcName':bn.get(i,{}).get('Column0'),'placement':state(i,b)} for i in ids[:8]],'idCount':len(ids)})
    sts=[x['placement']['state'] for r in resolved for x in r['bnpcNameIds']]
    agg='placed-in-matching' if any(t.startswith('placed-in-matching') for t in sts) else ('duty-file-only' if 'duty-file-exists-boss-not-matched' in sts else ('placed-elsewhere' if 'placed-elsewhere' in sts else 'absent-or-unresolved'))
    spell={'number':n,'actionId':b['actionId'],'aozRow':b['aozRow'],'tcName':b['name'],'enName':enname,'stars':b['stars'],
      'typeAspectRankTC':b['stats'].replace('\n',' / ').strip(' /'),'flavourTC':b['flavour'].replace('\n',' '),
      'tooltipTC':[x['text'] for x in pl],
      'sheet':{'gcd':sh['gcd'],'castSeconds':sh['castSeconds'],'recastSeconds':sh['recastSeconds'],'cooldownGroup':sh['cooldownGroup'],'additionalCooldownGroup':sh['additionalCooldownGroup'],'mpCost':(sh['primaryCost'] or {}).get('interpretation',{}).get('amount'),'rangeMeters':sh['rangeMeters'],'effectRangeMeters':sh['effectRangeMeters'],'castType':sh['castType'],'aspect':sh['aspect'],'attackType':sh['attackType'],'actionCategory':sh['actionCategory'],'targetSelf':sh['targets']['CanTargetSelf'],'targetHostile':sh['targets']['CanTargetHostile'],'targetParty':sh['targets']['CanTargetParty'],'iconId':sh['icon']['id']},
      'potency':[x['values'].get('potency',{}).get('value') for x in pl],
      'sharedRecast':[i for x in pl for i in x['items'] if i['kind']=='sharedRecast'],
      'learn':{'tierNote':'T1 columns: AozActionTransient c3/c4 quests, c5 = ContentFinderCondition id when c7=4 else PlaceName id, c7 learn-type code; T3 text from ConsoleGamesWiki Blue Magic Spellbook',
        'typeCodeC7':b['col7'],'typeCodeMeaningINF':{1:'open-world field monster',2:'no location: totem/other (Whalaqee, carnivale-only)',3:'default (starter)',4:'instanced duty (dungeon/trial/raid) with area PlaceName'}[b['col7']],
        **({'cfcId':b['col5'],'cfcNameTC':cfcrows.get(b['col5'],{}).get('Column0')} if b['col7']==4 else {'placeNameId':b['col5'] or None,'placeNameTC':pnrows.get(b['col5'],{}).get('Column0') if b['col5'] else None}),
        'questSpellRequirementC3_INF':[{'id':b['col3'],'tcName':quests.get(b['col3'])}] if b['col3'] else [],'questPrevC4_INF':[{'id':b['col4'],'tcName':quests.get(b['col4'])}] if b['col4'] else [],
        'methods':methods,'sourceEN_T3':note,'monsters':resolved,'serverPlacementINF':agg,
        'totem':({'itemId':tmap[n][0],'itemNameTC':'天青圖騰・'+b['name'],'unlockAchievementId':tmap[n][1],'requirementTC':tmap[n][2],'shop':'SpecialShop 1769933 (T1)'} if n in tmap else None)},
      'flagsC8toC19':b['flags'],
      'enemyActionCandidatesINF':{'note':'Action rows sharing the same TC name; teaching enemy action not identified','ids':[i for i in amatch.get(b['name'],[]) if i!=b['actionId']][:12],'count':len(amatch.get(b['name'],[]))-1}}
    out.append(spell)
json.dump({'schema':'blu-spells/1','generated':'2026-12-08','client':'TC 7.3','tiers':'T1 local sheet, T3 community, INF inferred','spells':out},open('work/lane-blu/spells.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(len(out), collections.Counter(s['learn']['serverPlacementINF'] for s in out), sum(1 for s in out if s['learn']['monsters'] and any(m['idCount']==0 for m in s['learn']['monsters'])))
miss=[(s['number'],m['en']) for s in out for m in s['learn']['monsters'] if m['idCount']==0]
print(miss)
