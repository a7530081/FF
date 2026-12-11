# Appendix builder: per (quest, QB) entry comparison. project = where the installed scene map puts the prompt scene of THIS QB
# (prompt scene from local Lua static define), route = reference Questionable SinglePlayerDuty step. Prints markdown to stdout only.
import sys,io,json,os,gzip
sys.path.insert(0,'D:/Download/remake/work/e26/ref/tools'); sys.path.insert(0,'D:/Download/remake/work/quest-data')
import importlib
m=importlib.import_module('quest-battle-enemies_ref')
out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
R='D:/Download/remake/'
idx=json.load(open(R+'data/original-client/quest-battles/index.json',encoding='utf-8'))
rec=json.load(open(R+'work/quest-data/cache/records.json',encoding='utf-8'))
qids={b['questId'] for b in idx['battles']}
spd={}
for i,o in m.rows('modules/quest_execution/data/quest_progress_execution.jsonl.gz'):
    if o['quest_id'] in qids:
        l=[]
        for s in o['steps']:
            if s['interaction']=='SinglePlayerDuty':
                k={}
                for c in s.get('remaining_consumers') or []:
                    if c.get('known_step_fields'): k=c['known_step_fields']
                l.append((s['sequence'],k.get('DataId'),(k.get('SinglePlayerDutyOptions') or {}).get('Index',0),k.get('TerritoryId')))
        spd[o['quest_id']]=(i,l)
cnt={}; rule={'5020':[0,0],'5000':[0,0]}
rows=[]
for b in idx['battles']:
    q=b['questId']; qb=b['questBattleId']; r=rec[str(q)]
    inst=next((x.get('instruction') for x in r['questBattles'] if x['questBattleId']==qb),None) or 'QUESTBATTLE0'
    n=int(inst.replace('QUESTBATTLE','') or 0)
    lis=[(l['listener'],l['actorSpawnSeq']) for l in r['listenerParamsRaw']]
    sd=json.load(open(R+'data/story/scenes/%d.json'%q,encoding='utf-8'))
    allp=[(s['scene'],(st.get('args') or [{}])[0].get('define')) for s in sd['scenes'] for st in s.get('steps',[]) if st.get('kind')=='yes_no_battle']
    prompt=[sc for sc,df in allp if df==inst]
    note=''
    if not prompt and n>0 and len(allp)>n: prompt=[allp[n][0]]; note='（Lua 傳 %s）'%allp[n][1]
    sm=json.load(open(R+'data/original-client/quests/scenes/%d.json'%q,encoding='utf-8'))
    pb=[(it['sequence'],(it.get('actor') or {}).get('id'),it.get('confidence')) for it in sm['interactions'] if any(x['scene'] in prompt for x in it['scenes'])]
    unused=any(u['scene'] in prompt for u in sm.get('unusedScenes',[]))
    li,rl=spd.get(q,(None,[]))
    rm=[x for x in rl if x[2]==n]
    if not rm: v='路線無此步驟'
    else:
        rs,ra=rm[0][0],rm[0][1]
        if ra is None: v='路線無 DataId'
        elif not pb: v='專案未配置'
        elif any((p[0],p[1])==(rs,ra) for p in pb): v='一致'
        else: v='不同'
        if ra is not None:
            ok=(ra,rs) in lis
            v+='' if ok else '（路線物件非本機該序列 listener）'
        for key,base in (('5020',5020000),('5000',5000000)):
            ds=[s for (x,s) in lis if x==base]
            if ds:
                rule[key][1]+=1
                if (key=='5020' and rs in [d-1 for d in ds]) or (key=='5000' and rs in ds): rule[key][0]+=1
    cnt[v]=cnt.get(v,0)+1
    rows.append((v,'| %d | %d %s | %s | %s%s | %s | %s | %s |'%(qb,q,b['quest'],inst[-1],prompt,note,('；'.join('seq %s／%s／%s'%p for p in pb) if pb else ('未使用場景' if unused else '—')),('seq %s／%s／T%s（L%s）'%(rm[0][0],rm[0][1],rm[0][3],li) if rm else '—'),v)))
mode=sys.argv[1] if len(sys.argv)>1 else 'diff'
out.write('| QB | 任務 | n | 提示場景（本機 Lua） | 專案 scene map 把該場景配給 | 路線入口（R10 列） | 結果 |\n|---|---|---|---|---|---|---|\n')
for v,l in rows:
    if mode=='all' or not v.startswith('一致'): out.write(l+'\n')
out.write('\n統計 %s\n規則檢查：5020000 列在序列 D → 入口 D-1：%d／%d；5000000 列在序列 S → 入口 S：%d／%d\n'%(json.dumps(cnt,ensure_ascii=False),rule['5020'][0],rule['5020'][1],rule['5000'][0],rule['5000'][1]))
# QB53 ids in the local pack
want={4256368,4256369,4256381,4256382,4256383,4256387,4256530,4256531,4256540,4256706,4256707,4256708,4256711,4256712,4256716,4256717,4256718,4256719}
got={}
with gzip.open(R+'work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/sapphire_legacy_layouts.jsonl.gz','rt',encoding='utf8') as f:
    for line in f:
        d=json.loads(line)
        if d.get('layout_instance_id') in want: got[d['layout_instance_id']]=(d['bnpc_base_id'],d['bnpc_name_id'],d.get('territory_id'))
out.write('QB53 ids in local pack: %d/18 %s\n'%(len(got),sorted(got.items())))
import common as C
qbs=C.rd('QuestBattle'); import collections
c=collections.Counter(r.get('QuestBattleScene') for i,r in qbs.items() if r.get('Quest'))
out.write('QuestBattleScene distribution over rows with a Quest: %s (rows %d, ids max %d)\n'%(dict(c),sum(c.values()),max(qbs)))
out.flush()
