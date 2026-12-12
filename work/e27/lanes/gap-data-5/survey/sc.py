import json,sys
q=sys.argv[1]; lo,hi=int(sys.argv[2]),int(sys.argv[3])
d=json.load(open(f'D:/Download/remake/data/story/scenes/{q}.json',encoding='utf-8'))
for s in d['scenes']:
    if not lo<=s['scene']<=hi: continue
    kinds=[]
    for st in s['steps']:
        k=st['kind']
        if k in ('talk','system_talk','cutscene','balloon','quest_offer','yes_no','npc_trade','quest_reward','quest_complete','scene_end','play_cutscene') or 'cut' in k or 'trade' in k or 'reward' in k:
            kinds.append(f"{k}:{st.get('speakerKey') or ''}:{(st.get('text') or '')[:30]}:{st.get('actor')}")
        elif k not in ('return','turn','wait'):
            kinds.append(f"{k}:{st.get('method')}:{json.dumps(st.get('args'),ensure_ascii=False)[:60]}")
    print(s['scene'],s['handler'],s.get('lines'),'|',' ; '.join(kinds)[:700])
