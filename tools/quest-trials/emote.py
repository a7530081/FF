"""Map the observed emote target to one allowed ENpcBase, counting each base once."""
def evaluate(rule, event, seen):
    if not rule['enabled'] or event.get('quest') != rule['quest'] or event.get('seq') != rule['seq']:
        return None
    if event.get('emote') not in rule['emotes'] or not event.get('targetInstance'):
        return None
    matches = [e for e in event['visibleInstances'] if e['instance'] == event['targetInstance']
               and e['territory'] == event['territory'] and e['kind'] == 'ENpc']
    if len(matches) != 1:
        return None
    actor = matches[0]['base']
    if actor not in rule['targets'] or actor in seen:
        return None
    return actor
