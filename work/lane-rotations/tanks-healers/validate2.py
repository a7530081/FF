import json,sys,collections
sys.stdout.reconfigure(encoding='utf-8')
d=json.load(open('rotations.json',encoding='utf-8'))
bad=collections.Counter(); unk=collections.Counter(); synth=collections.Counter()
for k,j in d['jobs'].items():
    T={int(i):a for i,a in j['action_table'].items()}
    for L,p in j['per_level'].items():
        L=int(L); own=set(p['owned_action_ids'])
        for sec in ['st_priority','st_priority_full_INF','aoe_priority','burst','opener']+['res.'+x for x in p['resources']]:
            rules=p['resources'][sec[4:]] if sec.startswith('res.') else p[sec]
            for r in rules:
                i=r['action_id']
                if i not in T: unk[(k,i,r['name'])]+=1
                elif i not in own: bad[(k,sec,i,r['name'],T[i]['level'])]+=1
                if r.get('synthetic_fallback'): synth[(k,L)]+=1
        # ladder
        for cat,lst in p['ladder'].items():
            for e in lst:
                if e['action_id'] not in own: bad[(k,'ladder',e['action_id'],e['name'],e['level'])]+=1
print('NOT OWNED at level (id referenced but not castable):',len(bad))
for x,n in list(bad.items())[:40]: print(x,n)
print('unknown ids:',len(unk)); print(list(unk.items())[:20])
print('synthetic fallbacks:',sum(synth.values()), sorted(synth)[:30])
# print example levels
def show(k,L):
    p=d['jobs'][k]['per_level'][str(L)]
    print(k,L,'ST',[(r['name'],r['condition'][:40]) for r in p['st_priority']],'AOE',[(r['name']) for r in p['aoe_priority']][:3],'thr',p['aoe_min_targets'])
for k,L in [('WHM',58),('WHM',64),('SCH',80),('SCH',82),('GLA',5),('PLD',45),('PLD',60),('WAR',72)]: show(k,L)
