import sys; sys.path.insert(0,'D:/Download/remake/work/lane-scenes')
import scene_mapper as M, sapphire_ref as SR, json, collections
recs=M.load_records(); by=SR.load_methods()
tot,pq,pc,pco=M.evaluate(recs,by=by)
bad=[(q,v) for q,v in pq.items() if v[0]<v[1]]
print(len(pq),len(bad))
for q in sys.argv[1:]:
    rec=recs[q]; sc=M.load_scene(q)
    ref,chain,trig=M.ref_sapphire(rec,by)
    res=M.map_quest(rec,sc)
    inv={v:k for k,v in rec['defines'].items() if k.startswith(('ACTOR','EOBJECT'))}
    print(q,rec['name'],'cost',res['alignCost'],'units',[(u['head'],u['scenes'][1:] ,'E' if u['empty'] else '') for u in res['units']])
    print(' REF',sorted([(inv.get(k[0],k[0]),k[1],sorted(v)) for k,v in ref.items()],key=lambda t:(t[1] if t[1] is not None else -1, str(t[0]))))
    print(' CHAIN',chain)
    for m in res['mappings']:
        s=m['slot']; print('  ',s['slot'],inv.get(s['actor'],s['actor']),'seq',s['seq'],s['kind'],s.get('stepType'),'->',m['scenes'],m['confidence'],m['basis'])
    print(' unmatched',res['unmatchedUnits'])
