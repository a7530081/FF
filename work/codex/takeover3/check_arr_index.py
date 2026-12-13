"""Report local pack drift and check the two source variants of 144. Never write the live index."""
import contextlib
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.server import build_served_index as builder


class Capture:
    def write_text(self, text, **kwargs):
        self.rows = json.loads(text)['territories']


def read(path):
    return json.loads(path.read_bytes())


def main():
    original = builder.OUT
    live = read(original)['territories']
    capture = Capture()
    try:
        builder.OUT = capture
        with contextlib.redirect_stdout(io.StringIO()):
            if builder.main():
                raise ValueError('index generation failed')
    finally:
        builder.OUT = original
    rebuilt = capture.rows
    for name, rows in [('live', live), ('rebuilt', rebuilt)]:
        print(name, 'packs', len(rows), 'served', sum(bool(r['served']) for r in rows.values()))
    for key in sorted(set(live) | set(rebuilt)):
        old, new = live.get(key, {}), rebuilt.get(key, {})
        if old.get('served') != new.get('served'):
            print('OPEN', key, new.get('territoryId'), old.get('served'), '->', new.get('served'))
    for t in [144, 250, 339, 340, 341, 388]:
        maps = [(k, r['territoryId'], r['served']) for k, r in rebuilt.items() if t in r['siblings']]
        print('candidate', t, 'pack and canonical territory', maps)
    path = Path('data/original-client/npcs/144.json')
    lanes = ROOT / 'work/e27/lanes'
    base = read(lanes / 'blk-territories-arr/stage' / path)['npcs']
    other = read(lanes / 'blk-npcs-sb/stage' / path)
    chosen = read(ROOT / path)
    if chosen != other or len(base) != 14 or len(chosen['npcs']) != 138 or len(chosen['eobjs']) != 73:
        raise ValueError('unexpected placement set')
    changes = {key: [] for key in ('levelRow', 'layer', 'position')}
    for entry in base:
        match, = [n for n in chosen['npcs'] if n['instanceId'] == entry['instanceId']]
        if match['enpcBaseId'] != entry['enpcBaseId'] or match['name'] != entry['name']:
            raise ValueError('identity conflict')
        for key, ids in changes.items():
            if entry[key] != match[key]:
                ids.append(entry['instanceId'])
    print('144 identity matches', len(base), 'differences', changes)
    if len(changes['levelRow']) != 14 or len(changes['layer']) != 14 or sorted(changes['position']) != [4981824, 5653245]:
        raise ValueError('review changed 144 source differences')


if __name__ == '__main__':
    main()
