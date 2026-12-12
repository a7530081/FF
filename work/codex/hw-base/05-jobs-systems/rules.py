"""HW first-unlock checks; caller provides authoritative quest completion or same-zone object interaction."""
def grant_job(rule, quest, completed, existing):
    if not rule['enabled'] or rule['job'] in existing or quest!=rule['unlockQuest'] or quest not in completed:
        return None
    if not set(rule['previous']).issubset(completed):return None
    return rule['job'], rule['crystal']

def ground_current(rule,territory,base,placement,attuned):
    if not rule['enabled'] or rule['territory']!=territory:return None
    rows=[s for s in rule['slots'] if s['kind']=='ground' and s['eObjId']==base and s['levelId']==placement]
    if len(rows)!=1 or rows[0]['id'] in attuned:return None
    return rows[0]['id']

def may_fly(rule,territory,completed,attuned):
    if not rule['enabled'] or territory!=rule['territory']:return False
    used=[s for s in rule['slots'] if s['kind'] in ('ground','quest')]
    return bool(used) and all(s['questId'] in completed if s['kind']=='quest' else s['id'] in attuned for s in used)
