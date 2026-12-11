import gzip,json,collections
REF='D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/'
c=collections.Counter(); n=0
with gzip.open(REF+'modules/quest_dispatch/data/quest_event_graph.jsonl.gz','rt',encoding='utf8') as f:
    for l in f:
        d=json.loads(l); n+=1
        for cb in d.get('callbacks') or []:
            if cb.get('scene_id') is None: c[cb['member']]+=1
        if n==1: print(sorted(d.keys()))
print(n, c.most_common(60))
