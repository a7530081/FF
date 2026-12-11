# Per player action: first C011 (Fly Text) raw_time in its AnimationEnd TMB (reference data, read-only); marks whether that TMB's
# sha256 equals a local copy under state/conversion-cache. Prints a table for chosen class jobs and overall stats.
import gzip,json,sys,os,glob,hashlib
ref=sys.argv[1]; loc=sys.argv[2]; jobs=set(int(x) for x in sys.argv[3].split(',')); maxlv=int(sys.argv[4])
localsha={hashlib.sha256(open(p,'rb').read()).hexdigest() for p in glob.glob(os.path.join(loc,'**','*.tmb'),recursive=True)}
tl={}
for l in gzip.open(ref+'/data/timelines.jsonl.gz','rt',encoding='utf-8'):
    r=json.loads(l); tl[r['timeline_id']]=r['asset_path']
sha={}
for l in gzip.open(ref+'/data/tmb_files.jsonl.gz','rt',encoding='utf-8'):
    r=json.loads(l); sha[r['asset_path']]=r['asset_sha256']
c011={}; nested={}
for l in gzip.open(ref+'/data/tmb_events.jsonl.gz','rt',encoding='utf-8'):
    r=json.loads(l)
    if r['opcode']=='C011': c011.setdefault(r['asset_path'],[]).append(r['raw_time'])
rows=[];stat={'player':0,'has':0,'none':0,'noend':0}
for l in gzip.open(ref+'/data/actions.jsonl.gz','rt',encoding='utf-8'):
    r=json.loads(l); f=r['fields']; p=r['progression']
    if not p['is_player_action_flag'] or p['is_pvp']: continue
    stat['player']+=1
    path=tl.get(f['AnimationEnd'])
    if not path: stat['noend']+=1; t=None
    else:
        t=min(c011[path]) if path in c011 else None
        stat['has' if t is not None else 'none']+=1
    if set(r['category_job_ids'])&jobs and 0<p['required_level_raw']<=maxlv and f['CanTargetHostile']:
        rows.append((min(set(r['category_job_ids'])&jobs),p['required_level_raw'],r['action_id'],r['name'],f['Cast100ms']/10,path,t,sha.get(path) in localsha))
print('stats (PvE player actions):',stat)
print('| 職業 | Lv | Action | 名稱 | 詠唱 s | AnimationEnd TMB | C011 幀 | 秒(÷30) | 本機 TMB 同雜湊 |'); print('|---|---|---|---|---|---|---|---|---|')
for j,lv,i,n,c,p,t,loc_ in sorted(rows):
    print('| %d | %d | %d | %s | %.1f | %s | %s | %s | %s |'%(j,lv,i,n,c,(p or '—').replace('chara/action/',''),'—' if t is None else t,'—' if t is None else '%.2f'%(t/30),'是' if loc_ else '否'))
