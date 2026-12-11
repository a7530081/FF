import json,sys,collections
d=json.load(open(sys.argv[1],encoding='utf-8'))['browse']
def mx(l):
    try: return max(int(x) for x in l.split(' - '))
    except: return None
sel=[m for m in d if mx(m['l']) is not None and mx(m['l'])<=50]
print(len(d),len(sel))
print(collections.Counter(m['z'] for m in sel).most_common(12))
print(collections.Counter((m['i']//10**10)>0 for m in d))
print(sum(1 for m in d if m['i']<10**10))
