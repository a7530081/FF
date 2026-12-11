import json,gzip,sys,io
out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
R='D:/Download/remake/'
rec=json.load(open(R+'work/quest-data/cache/records.json',encoding='utf-8'))
want={int(x) for x in sys.argv[1].split(',')}
inst={int(x) for x in sys.argv[2].split(',')} if len(sys.argv)>2 else set()
for q,r in rec.items():
    for b in r['questBattles']:
        if b['questBattleId'] in want:
            out.write('QB %s quest %s keys=%s terr=%s\n'%(b['questBattleId'],q,list(b.keys()),b.get('territoryIds')))
            for l in b['layoutRows']:
                out.write('   %s row=%s type=%s obj=%s label=%s\n'%(l['param'],l['levelRowId'],l['levelType'],l.get('bnpcBaseOrObject'),l['label']))
            for k in b:
                if k not in('layoutRows',): out.write('   %s: %s\n'%(k,json.dumps(b[k],ensure_ascii=False)[:500]))
n=0
with gzip.open(R+'work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/sapphire_legacy_layouts.jsonl.gz','rt',encoding='utf8') as f:
    for line in f:
        d=json.loads(line)
        if n==0: out.write('PACKKEYS '+json.dumps(d,ensure_ascii=False)[:600]+'\n')
        n+=1
        if d.get('layout_instance_id') in inst: out.write('PACK '+json.dumps(d,ensure_ascii=False)[:400]+'\n')
out.write('pack rows %d\n'%n)
out.flush()
