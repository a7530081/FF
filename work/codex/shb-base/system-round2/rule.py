"""Validate a duty-support lineup using native candidate NPCs and host-confirmed role eligibility."""
from collections import Counter
def party(catalog, *, enabled=False, cfc, zone, level, player_role, allies, eligible_roles, unlocked):
    if not enabled or not unlocked:
        return None
    duty=next((d for d in catalog['duties'] if d['cfc']==cfc and d['zone']==zone),None)
    if not duty or level<duty['minLevel'] or len(allies)!=duty['size']-1:
        return None
    ids={npc for npc,_ in allies}
    if len(ids)!=len(allies) or not ids<=set(duty['npcs']):
        return None
    if any(role not in eligible_roles.get(npc,()) for npc,role in allies):
        return None
    actual=Counter([player_role]+[r for _,r in allies])
    return tuple(allies) if dict(actual)==duty['roles'] else None
