"""Match a visible original-client instance to the quest listener's unique native Level."""
def evaluate(rule, event):
    if not rule['enabled'] or event.get('quest') != rule['quest'] or event.get('seq') != rule['seq']:
        return None
    if event.get('territory') != rule['territory'] or not event.get('targetInstance'):
        return None
    matches = [e for e in event['visibleInstances'] if e['kind'] == 'ENpc' and
               e['territory'] == rule['territory'] and e['base'] == rule['actor'] and e['level'] == rule['level']]
    if len(matches) != 1 or matches[0]['instance'] != event['targetInstance']:
        return None
    return rule['actor']
