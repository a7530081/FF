import json,sys,re
q=sys.argv[1]
d=json.load(open(f'D:/Download/remake/data/story/scenes/{q}.json',encoding='utf-8'))
for hk in ('IsAcceptEvent','IsEventVisible','GetBalloonTalkArgs'):
    h=d['hooks'].get(hk)
    if not h: continue
    print('==',hk)
    for st in h['steps']:
        c=st.get('condition') or ''
        pos=[p for p in re.split(r' and ',c) if not p.startswith('not ')]
        print(st['args'],' & '.join(pos)[:200])
