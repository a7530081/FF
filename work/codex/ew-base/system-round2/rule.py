"""Project one island craft into a new inventory snapshot. Callers persist the snapshot atomically."""
def craft(catalog, pouch, key_items, *, enabled=False, recipe_id, unlocked):
    recipe=next((r for r in catalog['recipes'] if r['recipe']==recipe_id),None)
    if not enabled or not unlocked or recipe is None or not recipe['resolved']:
        return None
    if recipe['key'] is not None and recipe['key'] in key_items:
        return None
    costs={}
    for mat in recipe['ingredients']:
        key=mat['pouch']
        costs[key]=costs.get(key,0)+mat['amount']
    if any(pouch.get(key,0)<amount for key,amount in costs.items()):
        return None
    after=dict(pouch)
    for key,amount in costs.items():
        after[key]-=amount
    if recipe['key'] is not None:
        return after,key_items|{recipe['key']}
    result=recipe['output']
    after[result]=after.get(result,0)+recipe['yield']
    return after,set(key_items)
