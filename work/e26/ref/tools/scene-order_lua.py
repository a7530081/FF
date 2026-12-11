"""compact per-scene summary of the project's own static decode (data/story/scenes/<q>.json). usage: lua.py <q> [...]"""
import json,sys,collections
for q in sys.argv[1:]:
    d=json.load(open('D:/Download/remake/data/story/scenes/%s.json'%q,encoding='utf-8'))
    print('==',q,d.get('nativeId'),d.get('name'))
    dv={k:v.get('value') for k,v in d['defines'].items()}
    print('  defines',{k:v for k,v in dv.items() if not k.startswith('TEXT')})
    for sc in d['scenes']:
        st=sc.get('steps',[])
        meth=collections.Counter(s.get('method') for s in st)
        keys=[s.get('textKey') for s in st if s.get('textKey')]
        acts=sorted({str(s.get('actor')) for s in st if s.get('actor')})
        args=[]
        for s in st:
            if s.get('method') in ('PlayCutScene','YesNo','Menu','QuestOffer','QuestReward','NpcTrade','YesNoQuestBattle','EventAction','PlayEventAction','LogMessage','Inventory'):
                args.append((s['method'],json.dumps(s.get('args'),ensure_ascii=False)[:90],s.get('condition')))
        print('  sc',sc['scene'],'n',len(st),dict(meth.most_common(6)),'keys',[k.split('_',3)[-1] for k in keys[:4]],'actors',acts[:5],args[:3])
    for h in d.get('hooks',[]):
        if isinstance(h,dict): print('  hook',h.get('name'),len(h.get('steps',[])))
