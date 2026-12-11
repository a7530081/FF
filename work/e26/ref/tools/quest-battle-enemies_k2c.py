import sys,io,json
sys.path.insert(0,'D:/Download/remake/work/e26/ref/tools')
import importlib
m=importlib.import_module('quest-battle-enemies_ref')
out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
S={66154,66157,66335,66422,66311,66314,66446}
R='D:/Download/remake/'
for i,o in m.rows('modules/quest_dispatch/data/community_event_graph.jsonl.gz'):
    if o['quest_id'] in S:
        en=[(c['community_symbol'],c['community_value'],c['tw_symbol'],c['tw_value']) for c in o['constant_matches'] if 'nemy' in c['community_symbol'] or 'ange' in c['community_symbol']]
        out.write('%d L%d %s ctor=%s mism=%s enemy/range=%s\n'%(o['quest_id'],i,o['source_path'].split('/')[-1],o['constructor_matches_tw_row'],json.dumps(o['constant_mismatches'])[:300],en))
want={66335:[2,3,4],66422:[2,3,4],66157:[7,8,9,10],66154:[2,3,4,10],66311:[3,4],66314:[2,3],66446:[2,12]}
for q,scs in want.items():
    d=json.load(open(R+'data/story/scenes/%d.json'%q,encoding='utf-8'))
    for s in d['scenes']:
        if s['scene'] in scs:
            out.write('  local %d scene %d: %s\n'%(q,s['scene'],[ (st.get('kind'),st.get('method')) for st in s.get('steps',[])][:8]))
    sm=json.load(open(R+'data/original-client/quests/scenes/%d.json'%q,encoding='utf-8'))
    for it in sm['interactions']:
        if any(x['scene'] in scs for x in it['scenes']):
            out.write('  map %d seq=%s actor=%s(%s) scenes=%s conf=%s completes=%s\n'%(q,it['sequence'],(it.get('actor') or {}).get('id'),(it.get('actor') or {}).get('listenerKind'),[x['scene'] for x in it['scenes']],it.get('confidence'),it.get('completesStep')))
    out.write('  unused %s\n'%[x['scene'] for x in sm.get('unusedScenes',[])])
out.flush()
