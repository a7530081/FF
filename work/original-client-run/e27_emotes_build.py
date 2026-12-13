"""E27 c5-sys-emotes: build data/original-client/e27-sys-emotes/emotes.json from the read-only TC Emote sheet (named_tables/exd).
Column NAMES (UnlockLink 23, HasCancelEmote 15, ActionTimeline[0] 1) come from Codex's schema file (a clue): the type/offset pairs were
re-checked against Emote.exh here; their MEANING is INFERRED (no local text names the columns). Only rows with a TC name are kept.
Reads only. `python e27_emotes_build.py --check` re-derives and compares with the stored file; without flags it prints the JSON."""
import json
from pathlib import Path
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'store'))
OUT = os.path.join(ROOT, 'data', 'original-client', 'e27-sys-emotes', 'emotes.json')
# (column index, (type code, offset)) as in Emote.exh at the TC 7.3 export
COLS = {'name': (0, (0, 0)), 'timeline0': (1, (5, 12)), 'cancel': (15, (30, 38)), 'unlock': (23, (7, 4))}


def derive():
    from exdio import Exh, load_page, read_col
    tc = Path(os.environ.get('E27_TC') or Path(ROOT).parent / 'FINAL FANTASY XIV TC')
    exd = Path(os.environ.get('E27_TC_EXD') or os.environ.get('TC_EXD') or tc / '\u7d20\u6750\u63d0\u53d6/named_tables/exd')
    h = Exh('Emote', root=exd)
    for key, (i, tc) in COLS.items():
        if tuple(h.cols[i]) != tc:
            raise ValueError('Emote.exh column %d is %r, expected %r (%s)' % (i, h.cols[i], tc, key))
    rows = {}
    for start, _ in h.pages:
        for k, _, _, n, body in load_page('Emote', start, root=exd)[3]:
            name = read_col(h, body, COLS['name'][0])
            if not name:
                continue
            rows[str(k)] = {'name': name, 'timeline0': read_col(h, body, 1), 'unlockLink': read_col(h, body, 23), 'hasCancel': bool(read_col(h, body, 15))}
    return {'source': 'Emote sheet (TC 7.3 named_tables), cols name/timeline0/unlockLink/hasCancel; column meanings INFERRED (see STATUS.md)',
            'count': len(rows), 'emotes': rows}


if __name__ == '__main__':
    d = derive()
    if '--check' in sys.argv:
        with open(OUT, encoding='utf-8') as f:
            stored = json.load(f)
        print('MATCH' if stored == d else 'DIFFERENT')
        sys.exit(0 if stored == d else 1)
    print(json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True))
