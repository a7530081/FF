"""Evaluate one native IsAcceptEvent predicate using the observed variables of this quest."""
def evaluate(rule, event):
    if not rule['enabled'] or event.get('quest') != rule['quest'] or event.get('seq') != rule['seq']:
        return None
    for target in rule['targets']:
        if target['actor'] != event.get('actor'):
            continue
        value = event.get('variables', {}).get(target['counter'])
        if type(value) is not int or not 0 <= value <= 255:
            return None
        if value >= target['minimum']:
            return target['atOrAboveReturns']
        flag = event.get('bits', {}).get(str(target['belowRequiresBitFalse']))
        if type(flag) is not bool:
            return None
        return target['belowBitTrueReturns'] if flag else target['belowBitFalseReturns']
    return None
