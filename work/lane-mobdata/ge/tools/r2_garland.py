import json,sys,collections
sys.stdout.reconfigure(encoding='utf-8')
d=json.load(open(sys.argv[1],encoding='utf8'))
print(d.keys())
b=d['browse'];print(len(b),max(x['i'] for x in b))
print(collections.Counter(x.get('j') for x in b).most_common(8))
print(collections.Counter(x.get('t') for x in b).most_common(15))
for n in ['Cursed Gaze','Dread Gaze','Eyes on Me','Level 5 Petrify','Fire','Bomb Toss','Self-destruct','Whisper','1000 Needles','Allagan Rot','Magitek Cannon','Vacuum Wave']:
    print(n,[ (x['i'],x['c'],x['j'],x['t'],x['l']) for x in b if x['n']==n][:8])
print([k for k in d if k!='browse'], {k:(str(v)[:200]) for k,v in d.items() if k!='browse'})
