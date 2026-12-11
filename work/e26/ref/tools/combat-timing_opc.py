import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
def walk(o,path=''):
    if isinstance(o,dict):
        s=json.dumps(o,ensure_ascii=False)
        if ('name' in o or 'family' in o) and any(k in s for k in ('EffectResult','UpdateHp','ActorGauge','"Effect"','StatusEffectList','ActorCast','ActorControl"','Effect-family')) and len(s)<1500:
            print(path, s[:1200]); return
        for k,v in o.items(): walk(v,path+'/'+str(k))
    elif isinstance(o,list):
        for i,v in enumerate(o): walk(v,path+'/'+str(i))
walk(d)
print(list(d.keys()))
