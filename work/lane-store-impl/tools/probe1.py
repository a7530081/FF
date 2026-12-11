import sys,json,pickle,collections
sys.stdout.reconfigure(encoding="utf-8")
W="D:/Download/remake/work/lane-store/"
it,_=pickle.load(open(W+"item.pkl","rb"))
ia=pickle.load(open(W+"ia.pkl","rb"))
print(type(ia), len(ia)); k=next(iter(ia)); print(k, ia[k])
print(it[4551])
d=json.load(open("D:/Download/remake/work/lane-store-verify/store-catalogue-verified.json",encoding="utf-8"))
c=collections.Counter()
ex={}
for r in d["items"]:
    if r["verdict"]=="keep-original-source" and r["kind"]!="other": continue
    v=it.get(r["item"],{}); a=v.get(30); t=ia.get(a,{}).get(4) if a else None
    c[(r["verdict"],r["kind"],t)]+=1; ex.setdefault((r["kind"],t),(r["item"],v.get(9),a,ia.get(a)))
for k,n in sorted(c.items(),key=str): print(k,n)
for k,v in ex.items(): print(k,v)
print(json.dumps(d["items"][0],ensure_ascii=False)[:600])
r=[x for x in d["items"] if x["kind"]=="mount"][0]; print(json.dumps(r,ensure_ascii=False)[:1500])
