import json,sys,random,collections
d=json.load(open(sys.argv[1],encoding='utf-8'));rows=d['rows']
# per-(base,name) unique, prefer zone-equal rows; choose spread over territories
seen=set();pick=[];bad=[]
for r in rows:
    if r['garlandZone']!=r['placeNameId']: bad.append(r)
by=collections.defaultdict(list)
for r in rows: by[r['territory']].append(r)
random.seed(7)
terrs=sorted(by);i=0
while len(pick)<20:
    t=terrs[i%len(terrs)];i+=1
    c=[r for r in by[t] if (r['base'],r['name']) not in seen]
    if not c: continue
    r=random.choice(c);seen.add((r['base'],r['name']));pick.append(r)
L=["| # | Garland id | base | name | TC 顯示名（TC 表） | Garland 英文名 | 專案領地(PlaceName) | Garland 區域 | 專案等級 | Garland 等級 |","|---|---|---|---|---|---|---|---|---|---|"]
for n,r in enumerate(pick,1):
    L.append(f"| {n} | {r['garlandId']} | {r['base']} | {r['name']} | {r['tcName']} | {r['garlandEn']} | {r['territory']}({r['placeNameId']}) | {r['garlandZone']} | {r['projLevel'][0]}–{r['projLevel'][1]} | {r['garlandLevel']} |")
open(sys.argv[2],'w',encoding='utf-8').write("\n".join(L)+"\n")
print(len(rows),len(bad));
c=collections.Counter((r['territory'],r['placeNameId'],r['garlandZone']) for r in bad);print(c.most_common(12))
print(sum(1 for r in rows if r['tcName'] is None))
