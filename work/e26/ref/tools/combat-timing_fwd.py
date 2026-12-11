import gzip,json,sys
p=sys.argv[1]; want=set(int(x) for x in sys.argv[2].split(','))
n=0
for l in gzip.open(p,'rt',encoding='utf-8'):
    r=json.loads(l); n+=1
    if n==1: print('KEYS',list(r.keys()))
    op=r.get('opcode',r.get('s2c_opcode',r.get('case_opcode')))
    if op in want:
        s=dict(r); 
        for k in list(s):
            if isinstance(s[k],(list,dict)) and len(json.dumps(s[k]))>700: s[k]='<%d chars>'%len(json.dumps(s[k]))
        print(json.dumps(s,ensure_ascii=False)[:1500])
print('rows',n)
