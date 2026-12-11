"""BLU teaching-monster candidates. args: spells.json action-name-matches.json browse.json core.json tables_dir tcdir toolsdir outdir"""
import sys,json,gzip,collections
from pathlib import Path
sp,anm,browse,core,tables,tc,tools,out=[Path(a) for a in sys.argv[1:9]]
sys.path.insert(0,str(tools)); import local_excel as L
spells=json.load(open(sp,encoding='utf-8'))['spells']
anm=json.load(open(anm,encoding='utf-8'))
B=json.load(open(browse,encoding='utf-8'))['browse']
loc=json.load(open(core,encoding='utf-8'))['locationIndex']
bn=L.read_sheet(tc,'BNpcName',source_columns={0}).rows
pn=L.read_sheet(tc,'PlaceName',source_columns={0}).rows
byname=collections.defaultdict(list);bybase=collections.defaultdict(list)
for m in B:
    b,n=divmod(m['i'],10**10)
    rec={'garlandId':m['i'],'bnpcBaseId':b,'bnpcNameId':n,'tcName':(bn.get(n) or {}).get('Column0'),'bnpcNameInTc73':n in bn,'enName':m['n'],'level':m['l'],'garlandZoneId':m['z'],'garlandZoneEn':(loc.get(str(m['z'])) or {}).get('name'),'tcPlaceName':(pn.get(m['z']) or {}).get('Column0')}
    byname[m['n'].lower()].append(rec);bybase[b].append(rec)
# candidate action ids per unresolved spell
need={}
for s in spells:
    t=(s['learn'] or {}).get('teaching') or {}
    if not t.get('applicable'): continue
    if t.get('confidence') in ('unresolved','low',None) or not t.get('teachingActionIds'):
        cands=[a for a in anm.get(s['tcName'],[]) if a!=s['actionId']]
        need[s['number']]=cands
allids=set(a for v in need.values() for a in v)
hits=collections.defaultdict(list)
def scan(fn,idf,fields):
    with gzip.open(tables/fn,'rt',encoding='utf-8') as fh:
        for l in fh:
            r=json.loads(l);a=r.get(idf)
            if a in allids:
                hits[a].append({'table':fn.split('.')[0],**{k:r.get(k) for k in fields}})
scan('bossmod_all_actor_action_links.jsonl.gz','action_id',['namespace','caster_symbol','caster_oid_candidate','caster_resolution_kind','caster_bnpc_base_identity_verified'])
scan('cactbot_action_candidates.jsonl.gz','action_id',['territory_type_ids','source_regex_constraint','actor_bnpc_base_id','actor_bnpc_name_id'])
scan('aho_action_candidates.jsonl.gz','action_id',['territory_type_ids','actor_identity'])
res=[];resolved_prior=0;newcand=0
for s in spells:
    t=(s['learn'] or {}).get('teaching') or {}
    ent={'number':s['number'],'tcName':s['tcName'],'enName':s['enName'],'priorConfidence':t.get('confidence'),'priorActionIds':t.get('teachingActionIds'),'priorTcMonsters':t.get('tcMonsters'),'sourceEN_T3':(s['learn'] or {}).get('sourceEN_T3')}
    if not t.get('applicable'): ent['status']='n/a (starter/totem)'; res.append(ent); continue
    if t.get('confidence') in ('medium','high'): resolved_prior+=1
    gc=[]
    for mo in (s['learn'].get('monsters') or []):
        c=byname.get(mo['en'].lower(),[])
        gc.append({'en':mo['en'],'garlandCandidates':c})
    ent['garlandNameCandidates']=gc
    if s['number'] in need:
        ent['sameNameActionIdsInSheet']=need[s['number']]
        ah=[]
        for a in need[s['number']]:
            for h in hits.get(a,[]):
                h=dict(h,actionId=a)
                b=h.get('caster_oid_candidate') or h.get('actor_bnpc_base_id')
                if b: h['garlandMonstersForBase']=bybase.get(int(b),[])
                ah.append(h)
        ent['localPackActionHits']=ah
    ent['status']='resolved-by-action(prior lane)' if t.get('confidence') in ('medium','high') else ('candidates-only' if any(g['garlandCandidates'] for g in gc) or ent.get('localPackActionHits') else 'unresolved')
    res.append(ent)
cnt=collections.Counter(e['status'] for e in res)
json.dump({'schema':'lane-mobdata/blu-teachers/1','note':'Garland has no monster action lists; "candidates" are name/ID joins, not proof of teaching','counts':cnt,'spells':res},open(out/'blu-teachers.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(cnt,len(need),len(allids),len(hits))
