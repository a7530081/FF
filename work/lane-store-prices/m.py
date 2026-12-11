import csv,json,sys
c=json.load(open('cat616.json',encoding='utf-8-sig'))
ids={x['item'] for x in c}
out={}
csv.field_size_limit(10**9)
with open('Item_en.csv',encoding='utf8',newline='') as f:
    r=csv.reader(f); h=next(r); next(r); next(r)
    for row in r:
        try:i=int(row[0])
        except: continue
        if i in ids: out[i]={'en':row[1],'desc':row[3]}
json.dump(out,open('names_en.json','w',encoding='utf8'),ensure_ascii=False)
print(len(out))
for x in c:
    print(x['item'],x['category'][:3],x['name'],'|',out.get(x['item'],{}).get('en'))
