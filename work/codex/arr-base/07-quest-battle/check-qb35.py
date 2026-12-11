"""Recheck the QB35 result binding after a catalog rebuild; --write only inside a Codex layer clone."""
import argparse
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def verify_sources(root):
    quest = read(root / 'data/story/msq/quests/66079.json')
    battle = read(root / 'data/original-client/quest-battles/35.json')
    bindings = [(row['instruction'], row['questBattleId'], row['linkedQuest']) for row in quest['content']['questBattles']]
    if quest['id'] != 66079 or bindings != [('QUESTBATTLE0', 35, 66079)]:
        raise ValueError('source quest battle identity changed')
    results = [todo['completesSeq'] for todo in quest['objectives']['todos']
               if any(t['role'] == 'content-result' and t['id'] == 5020000 for t in todo['targets'])]
    listeners = [(r['listener'], r['sequence']) for r in battle['dutyListenerRows']]
    if results != [2] or listeners != [(5020000, 2)] or battle['resultSequence'] != 2:
        raise ValueError('source result listener changed')
    if battle['questBattleId'] != 35 or battle['quest']['id'] != 66079:
        raise ValueError('source battle identity changed')


def proposed(path):
    original = path.read_bytes()
    doc = json.loads(original)
    quest, = [q for q in doc['quests'] if q['questId'] == 66079]
    step, = [s for s in quest['steps'] if s['type'] == 'quest-battle']
    if step['seq'] != 2 or step.get('questBattleId', 35) != 35:
        raise ValueError('catalog sequence or binding conflict')
    if 'questBattleId' in step:
        return None
    # Edit the single step without reformatting other rows or changing CRLF.
    old = json.dumps(step, ensure_ascii=False, indent=1)
    step['questBattleId'] = 35
    new = json.dumps(step, ensure_ascii=False, indent=1)
    quest_text = json.dumps(quest, ensure_ascii=False, indent=1)
    def indent(text, level):
        return ('\n' + ' ' * level).join(text.split('\n'))
    new_quest = indent(quest_text, 2)
    new_step, old_step = indent(new, 4), indent(old, 4)
    if new_quest.count(new_step) != 1:
        raise ValueError('unexpected serialized step shape')
    old_quest = new_quest.replace(new_step, old_step)
    newline = b'\r\n' if b'\r\n' in original else b'\n'
    old_bytes, new_bytes = [s.encode().replace(b'\n', newline) for s in (old_quest, new_quest)]
    if original.count(old_bytes) != 1:
        raise ValueError('unrecognized catalog serialization')
    updated = original.replace(old_bytes, new_bytes)
    if json.loads(updated) != doc:
        raise ValueError('unexpected catalog changes')
    return updated


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve()
    if args.write and not (root.is_relative_to(Path(__file__).resolve().parent) and (root / '.git').is_dir()):
        parser.error('--write requires an isolated Git clone under this layer')
    verify_sources(root)
    paths = [root / 'data/original-client/quests' / n for n in ('definitions-e25c.json', 'playable.json')]
    updates = [(p, proposed(p)) for p in paths]
    for path, content in updates:
        print(path.name, 'already bound' if content is None else 'needs QB35 binding')
    if args.write:
        for path, content in updates:
            if content is not None:
                path.write_bytes(content)
    elif any(content is not None for _, content in updates):
        raise SystemExit(1)
