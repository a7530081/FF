"""Validate a recorded observation against one HW native row. Never writes quest or character state."""
def observe(rule, event):
    if rule.get('enabled') is not True or rule['quest'] != event.get('quest') or not event.get('session'):
        return None
    layer=rule['ability']
    records=rule['records']
    if layer=='data':
        records=[r for r in records if r['join'] in ('all','any') and
                 ((not r['previous']) or (all if r['join']=='all' else any)(p in event.get('completed',[]) for p in r['previous']))]
    elif layer=='scene-order':
        records=[r for r in records if event.get('natural') is True and event.get('role')==r['role'] and event.get('scene') in r['candidates']]
    elif layer in ('quest-battle','instance-duty'):
        records=[r for r in records if event.get('outcome')=='victory' and event.get('content')==r['content'] and event.get('territory') in r['territories'] and (layer=='quest-battle' or event.get('seq') in r['sequences'])]
    elif layer=='kill-k2':
        records=[r for r in records if r['seq']==event.get('seq') and event.get('actor') in r['talk'] and event.get('base') in r['enemy']
                 and event.get('deathTrace') and event.get('talkTrace') and event['deathTrace']!=event['talkTrace']]
    elif layer=='emote':
        records=[r for r in records if r.get('playerAction') is not None and r['playerAction']==event.get('emote')]
    elif layer in ('kill-binding','event-enemy'):
        records=[r for r in records if r['seq']==event.get('seq') and event.get('base') in r['bases'] and event.get('deathTrace')
                 and event.get('territory') in r['territories'] and event.get('placement') in r['enemyPlacements']]
    elif layer in ('eobj','event-npc'):
        records=[r for r in records if r['seq']==event.get('seq') and any(p['base']==event.get('base') and p['level']==event.get('placement')
                 and p['territory']==event.get('territory') for p in r['placements'])]
    else:
        return None
    return 'consistent-observation' if records else None
