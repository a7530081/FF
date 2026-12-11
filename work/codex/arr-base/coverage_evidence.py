"""Attach per-quest evidence from the accepted task-23 coverage packages."""
import json
from collections import defaultdict
from pathlib import Path

ARR = Path(__file__).resolve().parent


def evidence():
    by_quest = defaultdict(list)
    for package in json.loads((ARR / 'coverage-links.json').read_bytes()):
        records = json.loads((ARR / package['file']).read_bytes())
        if isinstance(records, dict):
            records = records[package['root']]
        for record in records:
            if package['id'] == 'quests[].id':
                ids = [q['id'] for q in record['quests']]
            else:
                ids = [record[package['id']]]
            for q in ids:
                fields = {k:record[k] for k in package['summary'] if k in record}
                by_quest[q].append(dict(package=package['name'], file=package['file'], fields=fields,
                                        observe=package['observe'], inspect=package['inspect']))
    return by_quest
