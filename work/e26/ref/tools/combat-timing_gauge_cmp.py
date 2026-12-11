# Compare reference gauge contracts (read-only) with project data/original-client/gauge-wire.json
import gzip,json,sys
ref=sys.argv[1]; proj=json.load(open(sys.argv[2],encoding='utf-8'))
gc=json.load(open(ref+'/modules/combat_native/data/gauge_contracts.json',encoding='utf-8'))
named={}
for l in gzip.open(ref+'/modules/combat_native/data/gauge_named_fields.jsonl.gz','rt',encoding='utf-8'):
    r=json.loads(l); named.setdefault(r['classjob_id'],[]).append(r)
pj={}
for c in proj['classes']:
    for cj in c['classjobs']: pj[cj]=c
print('project keys of class:',list(proj['classes'][0].keys()))
seen=set()
for k in sorted(gc,key=int):
    g=gc[k]; cj=int(k)
    if not g.get('enabled'):
        if cj in pj: print('MISMATCH: ref disabled, project has',cj)
        continue
    vt=g['vtable']
    c=pj.get(cj)
    if c is None: print('MISMATCH: ref enabled, project lacks',cj); continue
    same=sorted(set(g['same_job_copy'].values())); init=sorted(set(g['initial_copy'].values()))
    pc=sorted(c['payload_bytes_copied'])
    flag='OK' if same==pc else 'DIFF'
    ex=''
    if same!=init: ex+=' INIT!=UPDATE init=%s'%init
    # check linear mapping
    nonlin=[(m,p) for m,p in g['same_job_copy'].items() if int(m)-6!=p]
    if nonlin: ex+=' NONLINEAR %s'%nonlin
    if g.get('init_zero_bytes'): ex+=' init_zero=%s'%g['init_zero_bytes']
    if g.get('symbolic_action_pointers'): ex+=' actionptr=%s'%g['symbolic_action_pointers']
    if g.get('squared_range_cache'): ex+=' rangecache=%s'%g['squared_range_cache']
    print(cj,vt,'pvt',c.get('vtable'),flag,'ref_update_payload',same,'proj',pc,'clear',g['clear_range'],ex)
    if vt in seen: continue
    seen.add(vt)
    pf={f['payload_off']:f for f in c['fields']}
    for r in named.get(cj,[]):
        po=r['payload_byte_offsets']; p0=po[0] if po else None
        f=pf.get(p0)
        print('    ref %-28s %-8s mem %2d payload %s full=%s | proj: %s'%(r['field_name_candidate'],r['declared_type'],r['memory_offset'],po,r['fully_updated_by_this_packet'], (f and '%s size%d tag=%s copied=%s tick=%s'%(f['name'],f['size'],f['tag'],f['copied'],f['tick'])) or 'NONE'))
