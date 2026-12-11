import sys,pickle
sys.stdout.reconfigure(encoding="utf-8")
W="D:/Download/remake/work/lane-store/"
ss=pickle.load(open(W+"ss.pkl","rb")); it,_=pickle.load(open(W+"item.pkl","rb"))
ids={14272,15839,23337}
for i in ids: print(i, {k:v for k,v in it[i].items() if v not in (0,False,'')})
for sid,v in ss.items():
    for k in range(60):
        for col in (481+k,):
            if v.get(col) in ids: print("SpecialShop",sid,"cost",v.get(col),"-> receive",v.get(1+k),it.get(v.get(1+k),{}).get(9))
        if v.get(1+k) in ids: print("SpecialShop",sid,"RECEIVE",v.get(1+k))
