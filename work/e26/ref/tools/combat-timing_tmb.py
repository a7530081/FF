# For given action ids: sheet timeline refs and the events (opcode, raw_time) of their cast/end/hit TMBs from the reference (read-only).
import gzip,json,sys
ref=sys.argv[1]; ids=[int(x) for x in sys.argv[2].split(',')]; verbose=len(sys.argv)>3
acts={}
for l in gzip.open(ref+'/data/actions.jsonl.gz','rt',encoding='utf-8'):
    r=json.loads(l)
    if r['action_id'] in ids: acts[r['action_id']]=r
a0=acts[ids[0]]
print('action keys',[k for k in a0 if k!='fields'])
for k in a0:
    if k not in('fields','source'): print('  ',k,json.dumps(a0[k],ensure_ascii=False)[:600])
tl={}
for l in gzip.open(ref+'/data/timelines.jsonl.gz','rt',encoding='utf-8'):
    r=json.loads(l); tl[r['timeline_id']]=r
ct={}
for l in gzip.open(ref+'/data/sheet_ActionCastTimeline.jsonl.gz','rt',encoding='utf-8'):
    r=json.loads(l); ct[r.get('row_id',r.get('id'))]=r
print('casttimeline sample',json.dumps(next(iter(ct.values())),ensure_ascii=False)[:400])
need={}
for i in ids:
    f=acts[i]['fields']
    print('ACTION',i,f['Name'],'Cast100ms',f['Cast100ms'],'AnimationStart',f['AnimationStart'],'AnimationEnd',f['AnimationEnd'],'ActionTimelineHit',f['ActionTimelineHit'],'VFX',f['VFX'])
    for nm in('AnimationEnd','ActionTimelineHit'):
        t=tl.get(f[nm])
        if t: print('    ',nm,f[nm],t['fields']['Key'],t['asset_path']); need[t['asset_path']]=(i,nm)
ev={}
for l in gzip.open(ref+'/data/tmb_events.jsonl.gz','rt',encoding='utf-8'):
    r=json.loads(l)
    if r['asset_path'] in need: ev.setdefault(r['asset_path'],[]).append(r)
for p,(i,nm) in need.items():
    print('TMB',p,'for',i,nm)
    for e in sorted(ev.get(p,[]),key=lambda e:(e['raw_time'],e['chunk_offset'])):
        d=e.get('decoded_fields',{})
        dd={k:v for k,v in d.items() if not isinstance(v,dict)}
        print('    t=%4s %s %-22s actor=%s %s'%(e['raw_time'],e['opcode'],e.get('opcode_display_name'),[c.get('actor') for c in e.get('root_contexts',[])],json.dumps(dd,ensure_ascii=False)[:230]))
