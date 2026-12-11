import sys,io,json,re
out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
R='D:/Download/remake/'
rec=json.load(open(R+'work/quest-data/cache/records.json',encoding='utf-8'))
cnt={}
rows=[]
for line in open(R+'work/e26/ref/tools/quest-battle-enemies_entrycmp.out.txt',encoding='utf-8'):
    mm=re.match(r"QB(\d+) q(\d+) (.*?) inst=\S+ \| proj seq=(\S+) actor=(\S+) scene=(\S+) conf=(\S+) \| ref \[\((\d+), (\S+), 'idx(\d)', 'T(\S+)', 'L(\d+)'\)\] .* \| (\S+)",line)
    if not mm: continue
    qb,q,name,ps,pa,psc,pc,rs,ra,ri,rt,rl,v=mm.groups()
    lis=[(l['listener'],l['actorSpawnSeq'],l['actorDespawnSeq']) for l in rec[q]['listenerParamsRaw']]
    rs=int(rs)
    if ra=='None': cls='ref-no-DataId'
    else:
        ra=int(ra)
        refIs=[(a,b) for (x,a,b) in lis if x==ra]
        refAt=any(a==rs for a,b in refIs)
        cls='ref-listener-at-seq' if refAt else ('ref-listener-other-seq%s'%refIs if refIs else 'ref-not-listener')
    pAt=None
    if pa!='None':
        pAt=[(a,b) for (x,a,b) in lis if x==int(pa)]
    duty=[(x,a,b) for (x,a,b) in lis if x>=5000000]
    cnt[(v,cls.split('[')[0])]=cnt.get((v,cls.split('[')[0]),0)+1
    rows.append('QB%s q%s %s: proj(seq %s, %s, scene %s, %s; listenerSeqs %s) ref(seq %s, %s, T%s, L%s) -> %s %s duty=%s'%(qb,q,v,ps,pa,psc,pc,pAt,rs,ra,rt,rl,cls,'',duty))
for r in rows:
    if 'AGREE' not in r: out.write(r+'\n')
out.write(str(cnt)+'\n'); out.flush()
