import sys,pickle,json
sys.stdout.reconfigure(encoding="utf-8")
W="D:/Download/remake/work/lane-store/"
ss=pickle.load(open(W+"ss.pkl","rb"))
it,_=pickle.load(open(W+"item.pkl","rb"))
crates=[36635,36636,41667]
for sid,v in ss.items():
    for k in range(60):
        r=v.get(1+k)
        if r in crates:
            print("SpecialShop",sid,"slot",k,"receive",r,it.get(r,{}).get(9),"qty",v.get(61+k),"cost item",v.get(481+k),it.get(v.get(481+k),{}).get(9),"x",v.get(541+k))
sh=json.load(open("D:/Download/remake/data/original-client/items/shops.json",encoding="utf-8"))
s=json.dumps(sh)
for c in crates: print(c, it.get(c,{}).get(9), "in gilshops:", ('"item": %d'%c) in s or ('"item":%d'%c) in s, "desc:", (it.get(c,{}).get(8) or "")[:80])
