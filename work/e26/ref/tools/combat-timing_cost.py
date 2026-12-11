import json,sys,gzip
d=json.load(open(sys.argv[1],encoding='utf-8'))
print(list(d.keys()))
for k,v in d.items():
    s=json.dumps(v,ensure_ascii=False)
    print('##',k,len(s)); print(s[:1800])
