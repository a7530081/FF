import json,sys,glob
sys.stdout.reconfigure(encoding='utf-8')
D='work/world-evidence-pack/v2/research_completion/rewards_scripts/sources/Sapphire/data/encounterTimelines/dungeons/sastasha/'
def summarize(path):
    j=json.load(open(path,encoding='utf-8'))
    out=[]
    for a in j['actors']:
        ph={p['id']:p['name'] for p in a['phases']}
        for p in a['phases']:
            for t in p.get('triggers',[]):
                out.append(dict(actor=a['name'],layoutId=a.get('layoutId'),phase=p['name'],kind='trigger',cond=t['condition'],param=t['paramData'],to=ph.get(t['action'].get('phaseId'))))
            for ev in ('onEnter','onExit'):
                for t in p.get(ev,[]):
                    out.append(dict(actor=a['name'],layoutId=a.get('layoutId'),phase=p['name'],kind=ev,type=t['type'],data=t['data'],desc=t.get('description'),start=t.get('startTime')))
            for s in p.get('schedules',[]):
                for t in s['timepoints']:
                    out.append(dict(actor=a['name'],layoutId=a.get('layoutId'),phase=p['name'],kind='schedule',loop=(s['loopType'],s['loopCount']),type=t['type'],data=t['data'],desc=t.get('description'),start=t['startTime']))
    return out
if __name__=='__main__':
    for f in sorted(glob.glob(D+'*.json')):
        print('==',f.split('/')[-1])
        for o in summarize(f): print(json.dumps(o,ensure_ascii=False)[:420])
