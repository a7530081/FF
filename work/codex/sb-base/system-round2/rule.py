"""Receive one already-confirmed spearfishing catch and record its native notebook entry once."""
def record_catch(catalog, caught, *, enabled=False, territory, point_base, fish_row, confirmed, shadow_visible):
    if not enabled or not confirmed:
        return None
    matches=[p for p in catalog['points'] if p['zone']==territory and p['pointBase']==point_base]
    if len(matches)!=1:
        return None
    point=matches[0]
    if point['shadow'] and not shadow_visible:
        return None
    species=[f for f in point['fish'] if f['fishRow']==fish_row]
    if len(species)!=1:
        return None
    entry=(point['notebook'],fish_row)
    if entry in caught:
        return None
    return caught|{entry},species[0]['item']
