import json,sys
for f in sys.argv[1:]:
    d=json.load(open(f,encoding='utf-8'))
    print('==',f, type(d).__name__, list(d)[:8] if isinstance(d,dict) else '')
    def walk(o,path=''):
        if isinstance(o,dict):
            if 'CharacterId' in o or 'characterId' in o:
                cid=o.get('CharacterId') or o.get('characterId')
                if str(cid).startswith('companion-6aad') or str(cid).startswith('companion-1f2b') or str(cid).startswith('companion-6b45'):
                    keys={k:(v if not isinstance(v,(dict,list)) else type(v).__name__+str(len(v))) for k,v in o.items()}
                    print(path,keys)
            for k,v in o.items(): walk(v,path+'/'+k)
        elif isinstance(o,list):
            for i,v in enumerate(o): walk(v,path+'[%d]'%i)
    walk(d)
