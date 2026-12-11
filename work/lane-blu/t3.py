import sys,json,gzip,collections
sys.path.insert(0,'tools/job_audit')
import local_excel as L
from pathlib import Path
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
bn=L.read_sheet(R,'BNpcName',None,source_columns={0}).rows
T='work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/'
jl=lambda n:[json.loads(l) for l in gzip.open(T+n+'.jsonl.gz','rt',encoding='utf-8')]
enc=jl('client_carnivale_encounter_refs_tw'); br={r['aoz_briefing_bnpc_id']:r for r in jl('client_carnivale_enemy_briefing_tw')}
c=json.load(open('work/lane-blu/carnivale.json',encoding='utf-8'))
acts=collections.defaultdict(lambda: collections.defaultdict(list))
for r in enc: acts[r['aoz_content_id']][r['act_number']].append(r)
mism=[]
for s in c['stages']:
    st=s['stage']; a=acts.get(st,{})
    out=[]
    for an in sorted(a):
        rows=a[an]; grp=collections.OrderedDict()
        for r in rows:
            k=r['bnpc_name_id']; g=grp.setdefault(k,{'bnpcNameId':k,'tcName':bn.get(k,{}).get('Column0'),'count':0,'briefingId':r['aoz_briefing_bnpc_id'],'source':r['encounter_reference_sheet']+' '+str(r['encounter_reference_key'])})
            g['count']+=1
        for g in grp.values():
            b=br.get(g['briefingId'])
            if b:
                g['vulnerable']=[k[:-4] for k,v in b['vulnerability_flags'].items() if v]
                g['immuneOrNotShown']=[k[:-4] for k,v in b['vulnerability_flags'].items() if not v]
                g['enduranceRaw']=b['endurance_raw']; g['damageResistanceRaw']={k:v for k,v in b['damage_resistance_values_raw'].items() if v}
        out.append({'act':an,'enemies':list(grp.values())})
    old=s.pop('enemiesEN_T3',None)
    s['enemiesT1']=out
    s['enemiesT3EnglishNamesForReference']=[e['en'] for e in old] if old else []
    s['tiers']['enemies']='T1: TW AOZContent/AOZArrangement/AOZBoss via evidence-pack client_carnivale_encounter_refs_tw (BNpcName ids, TC names from local BNpcName sheet). Replaces earlier EN-name join.'
c['briefingFlagsNote']='AOZContentBriefingBNpc (T1): per-enemy flags Slow/Petrification/Paralysis/Interruption/Blind/Stun/Sleep/Bind/Heavy/FlatOrDeath. Reading INF: true = status/instant-death works on that enemy in this stage (briefing icons). All 25 Carnivale boss rows have Sleep/Bind/Heavy/FlatOrDeath true, so Carnivale bosses are NOT immune like regular boss content; Carnivale-only rule, scope per evidence-pack note "not universal monster resistance".'
json.dump(c,open('work/lane-blu/carnivale.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print([ (s['stage'],[e['tcName'] for a in s['enemiesT1'] for e in a['enemies']][:4]) for s in c['stages']][::6])
print(len(c['stages']),sum(1 for s in c['stages'] if not s['enemiesT1']))
