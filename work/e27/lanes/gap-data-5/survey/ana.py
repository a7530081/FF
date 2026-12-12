import json,sys,re
q=sys.argv[1]; lo,hi=int(sys.argv[2]),int(sys.argv[3])
d=json.load(open(f'D:/Download/remake/data/story/scenes/{q}.json',encoding='utf-8'))
df={k:v.get('value') for k,v in d['defines'].items() if re.match(r'(ACTOR|EOBJECT|ENEMY|EVENTRANGE|QUESTBATTLE|ITEM)\d+$',k)}
print(df)
h=d['hooks'].get('IsAcceptEvent')
if h:
  cur=None;row=[]
  for st in h['steps']:
    c=st.get('condition') or ''
    pos=[p for p in c.split(' and ') if not p.startswith('not ')]
    seq=[re.search(r'== (SEQ_\w+)',p).group(1) for p in pos if 'GetQuestSequence' in p]
    act=[re.search(r'== (\w+)',p).group(1) for p in pos if p.startswith('p3 ==') or p.startswith('p4 ==')]
    extra=[p for p in pos if 'GetQuestSequence' not in p and not p.startswith('p3 ==') and not p.startswith('p4 ==')]
    print(' ',seq,act,st['args'],extra[:2])
for s in d['scenes']:
    if not lo<=s['scene']<=hi: continue
    sp=[];yn=[];txt=''
    for st in s['steps']:
        if st.get('speakerKey'): 
            if st['speakerKey'] not in sp: sp.append(st['speakerKey'])
            if not txt: txt=(st.get('text') or '')[:40].replace('\n',' ')
        if st['kind'] not in ('talk','system_talk','animation','turn','return','wait','position','bind','visibility'): yn.append(st.get('method'))
    print(s['scene'],s['lines'][1]-s['lines'][0],sp,txt,'|',' '.join(x for x in yn if x)[:200])
