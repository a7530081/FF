import sys,json,re,collections
sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel as L
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
bn=L.read_sheet(R,'BNpcName',None,source_columns={0}).rows
doc=json.load(open('work/lane-blu/spells.json',encoding='utf-8'))
cand=json.load(open('work/lane-blu/t1-candidates.json',encoding='utf-8'))
import glob
def collect(o,acc):
    if isinstance(o,dict):
        for k,v in o.items():
            if k=='actionId' and isinstance(v,int): acc.add(v)
            else: collect(v,acc)
    elif isinstance(o,list):
        for v in o: collect(v,acc)
srv=collections.defaultdict(set)
for f in glob.glob('data/original-client/duties/cfc-*.json')+glob.glob('work/lane-duty-data*/duties/cfc-*.json'):
    d=json.load(open(f,encoding='utf-8')); collect(d.get('bosses',[]),srv[int(Path(f).stem.split('-')[1])])
allsrv=set().union(*srv.values())
conf=collections.Counter(); verified=0
for s in doc['spells']:
    n=str(s['number']); l=s['learn']; c7=l['typeCodeC7']
    cs=cand[n]['candidates']; sources=[]
    if c7 in (2,3):
        l['teaching']={'applicable':False,'reason':'starter spell' if c7==3 else 'totem purchase (no teaching monster required)','confidence':'T1','sources':[{'tier':'T1','what':'AozActionTransient c7=%d'%c7}]}
        conf['n/a']+=1; continue
    scored=[]
    for x in cs:
        z=bool(x['zoneEvidence']); nm=bool(x['nameMatchEvidence'])
        sc=(3 if z and nm else 2 if z else 1 if nm else 0)
        scored.append((sc,x['effectMatch5'],x))
    scored.sort(key=lambda t:(-t[0],-t[1]))
    best=[]
    if scored and scored[0][0]>0:
        top=scored[0][0]; best=[t for t in scored if t[0]==top and t[1]>=max(0,scored[0][1]-1)]
    level='unresolved'
    if best:
        sc,eff=best[0][0],best[0][1]
        level='high' if sc==3 and eff>=3 else 'medium' if (sc>=2 and eff>=3) or sc==3 else 'low'
    else:
        npl=[x for x in cs if not x['isPlayerAction']]
        if len(npl)==1 and npl[0]['effectMatch5']>=4: best=[(0,npl[0]['effectMatch5'],npl[0])]; level='low'
        elif len(cs)==1 and cs[0]['effectMatch5']>=4: best=[(0,cs[0]['effectMatch5'],cs[0])]; level='low'
        elif npl:
            top=max(x['effectMatch5'] for x in npl); tt=[x for x in npl if x['effectMatch5']==top]
            if top>=4 and len(tt)<=3: best=[(0,top,x) for x in tt]; level='low'
    ids=[t[2]['actionId'] for t in best]
    for t in best:
        x=t[2]
        for e in x['zoneEvidence']+x['nameMatchEvidence']:
            sources.append({'tier':'T3','dataset':e['ds'],'actionId':x['actionId'],'territory':e['territory'],**({'enSource':e['enSource']} if e.get('enSource') else {}),**({'bnpcNameId':e['bnpcNameId']} if e.get('bnpcNameId') else {})})
    if best: sources.append({'tier':'T1','what':'Action sheet row with same TC name, effect match %d/5 (CastType, EffectRange, Aspect, AttackType, XAxisModifier)'%best[0][1]})
    # monsters (TC verified)
    mons={}
    for e in sources:
        if e.get('bnpcNameId'): mons[e['bnpcNameId']]='T3 bossmod caster + T1 TC name'
    for m in l['monsters']:
        for x in m['bnpcNameIds']:
            st=x['placement']['state']
            if st.startswith('placed-in-matching') or st=='duty-file-exists-boss-not-matched' and False: mons.setdefault(x['id'],'EN name join placed in matching %s (INF)'%('duty' if c7==4 else 'place'))
    tc=[{'bnpcNameId':i,'tcName':bn.get(i,{}).get('Column0'),'basis':b} for i,b in mons.items()]
    unplaced=[{'en':m['en'],'candidateBnpcNameIds':[x['id'] for x in m['bnpcNameIds']][:6]} for m in l['monsters']] if not tc else []
    cfc=l.get('cfcId')
    hasab=[a for a in ids if (a in srv.get(cfc,set()) if cfc else a in allsrv)]
    plc=[x['placement']['state'] for m in l['monsters'] for x in m['bnpcNameIds']]
    hasmon=any(p.startswith('placed-in-matching') for p in plc) or any(i in mons for i in [])
    l['teaching']={'applicable':True,'confidence':level,'teachingActionIds':ids,'candidateCount':len(cs),
      'tcMonsters':tc,'unresolvedMonsterNamesEN':unplaced,'sources':sources[:8],
      'serverHasMonster':bool(hasmon),'serverHasAbilityInDutyData':bool(hasab),'serverAbilityActionIds':hasab,
      'note':'actions chosen by same TC name + zone/boss-name evidence + effect-shape match; same-name rows are not accepted on name alone'}
    conf[level]+=1
    if level in('high','medium') and tc: verified+=1
    if 'enemyActionCandidatesINF' in s: del s['enemyActionCandidatesINF']
doc['teachingSummary']=dict(conf); doc['teachingVerifiedMonsterAndAction']=verified
json.dump(doc,open('work/lane-blu/spells.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(conf,verified)
