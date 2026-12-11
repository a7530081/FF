import sys,json,pickle,collections
sys.stdout.reconfigure(encoding="utf-8")
W="D:/Download/remake/work/lane-store/"
fsci=pickle.load(open(W+"fsci.pkl","rb"))
print(type(fsci), len(fsci)); k=next(iter(fsci)); print(k, str(fsci[k])[:400])
