import sys,json,gzip,glob,collections,re
sys.path.insert(0,'tools/job_audit'); sys.path.insert(0,'work/lane-blu')
from pathlib import Path
import local_excel as L
from sources_data import S
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
T='work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/'
def jl(n): return (json.loads(l) for l in gzip.open(T+n+'.jsonl.gz','rt',encoding='utf-8'))
act=L.read_sheet(R,'Action',Path('tools/job_audit/schemas')).rows
spells=json.load(open('work/lane-blu/spells.json',encoding='utf-8'))['spells']
bn=L.read_sheet(R,'BNpcName',None,source_columns={0}).rows
names={s['tcName'] for s in spells}
byname=collections.defaultdict(list)
for i,r in act.items():
    if r['Name'] in names: byname[r['Name']].append(i)
# evidence index: action id -> list of dict(territory, enSource, bnpcNameId, dataset)
ev=collections.defaultdict(list)
allids={i for v in byname.values() for i in v}
for r in jl('cactbot_timeline_entries'):
    for a in r.get('action_ids_literal') or []:
        if a in allids:
            for t in r['territory_type_ids'] or [None]:
                ev[a].append({'ds':'cactbot_timeline','territory':t,'enSource':(lambda s: s[0] if isinstance(s,list) and s else (s if isinstance(s,str) else None))((r.get('sync_match_fields_static') or {}).get('source')),'label':r.get('label')})
for r in jl('cactbot_tw_zone_action_join'):
    if r['action_id'] in allids: ev[r['action_id']].append({'ds':'cactbot_zone_join','territory':r['territory_type_id']})
for r in jl('aho_action_candidates'):
    if r['action_id'] in allids:
        for t in r['territory_type_ids'] or [None]: ev[r['action_id']].append({'ds':'aho','territory':t})
for r in jl('prior_bossmod_explicit_caster_actions'):
    if r['action_id'] in allids: ev[r['action_id']].append({'ds':'bossmod_explicit_caster','territory':r.get('territory_type_id'),'bnpcNameId':r.get('bnpc_name_id'),'module':r.get('source_module_class'),'comment':r.get('observed_shape_from_comment')})
for r in jl('splatoon_positive_action_refs'):
    if r['action_id'] in allids: ev[r['action_id']].append({'ds':'splatoon','territory':(r.get('territory_type_ids') or [None])[0] if isinstance(r.get('territory_type_ids'),list) else r.get('territory_type_id')})
duty={r['duty_id']:r['territory_type_id'] for r in jl('tw_duty_catalog')}
terr_place={}
for r in jl('tw_territories'): terr_place[r['territory_id']]=r['place_name_id']
place2terr=collections.defaultdict(set)
for t,p in terr_place.items(): place2terr[p].add(t)
# server data: action ids within duty files (bosses)
def collect(o,acc):
    if isinstance(o,dict):
        for k,v in o.items():
            if k=='actionId' and isinstance(v,int): acc.add(v)
            else: collect(v,acc)
    elif isinstance(o,list):
        for v in o: collect(v,acc)
srv_actions=collections.defaultdict(set)
for f in glob.glob('data/original-client/duties/cfc-*.json')+glob.glob('work/lane-duty-data*/duties/cfc-*.json'):
    d=json.load(open(f,encoding='utf-8')); cfc=int(Path(f).stem.split('-')[1])
    collect(d.get('bosses',[]),srv_actions[cfc])
PI=json.load(open('work/lane-blu/placement-index.json',encoding='utf-8'))
out={}
for s in spells:
    n=s['number']; l=s['learn']; me=s['actionId']; sh=act[me]
    exp=set()
    if l['typeCodeC7']==4 and duty.get(l['cfcId']): exp.add(duty[l['cfcId']])
    if l['typeCodeC7']==1 and l.get('placeNameId'): exp|=place2terr.get(l['placeNameId'],set())
    if l['typeCodeC7']==1:
        for m in l['monsters']:
            for x in m['bnpcNameIds']:
                for p in PI['place'].get(str(x['id']),[]):
                    if p['territoryType']: exp.add(p['territoryType'])
    ens={m.lower() for m in S[n][2]}
    cands=[]
    for i in byname[s['tcName']]:
        if i==me: continue
        r=act[i]
        eff=sum(r[k]==sh[k] for k in ('CastType','EffectRange','Aspect','AttackType','XAxisModifier'))
        e=ev.get(i,[])
        zone=[x for x in e if x['territory'] in exp]
        srcmatch=[x for x in e if x.get('enSource') and x['enSource'].lower() in ens]
        cands.append({'actionId':i,'isPlayerAction':r['IsPlayerAction'],'effectMatch5':eff,'cast100ms':r['Cast100ms'],'castType':r['CastType'],'effectRange':r['EffectRange'],'aspect':r['Aspect'],'attackType':r['AttackType'],
          'zoneEvidence':zone[:4],'nameMatchEvidence':srcmatch[:3],'anyEvidenceTerritories':sorted({x['territory'] for x in e if x['territory']})[:8],
          'serverHasInDutyFile':[c for c,a in srv_actions.items() if i in a]})
    out[n]={'expectedTerritories':sorted(exp),'candidates':cands}
json.dump(out,open('work/lane-blu/t1-candidates.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
tot=collections.Counter()
for n,v in out.items():
    c=v['candidates']
    z=[x for x in c if x['zoneEvidence']]
    tot['zone' if z else ('cands' if c else 'nocand')]+=1
print(tot)
