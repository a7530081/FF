"""E27 c5-sys-blue-mage: re-derive the Blue Mage (青魔道士, ClassJob 36) spell catalogue from the installed TC sheets (read-only).

Writes data/original-client/e27-sys-blue-mage/spells.json. Reads only the installed named_tables/exd export via
tools/store/exdio.py. Column positions are hard-coded (index, type code, byte offset) and asserted against each EXH before reading, so a
changed sheet layout fails instead of reading the wrong column. The column NAMES come from the R10 schema files (clue data, INFERRED);
their type/offset match the local EXH (MEASURED) and the values look like their names (Action ids 11383.., ClassJob 36, links 102..).

Usage: python -I -B -X utf8 work/original-client-run/e27_blue_mage_build.py [--check]   (--check: compare with the file, write nothing)
"""
import hashlib
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'store'))
from exdio import Exh, load_page, read_col  # noqa: E402

OUT = os.path.join(ROOT, 'data', 'original-client', 'e27-sys-blue-mage', 'spells.json')
from pathlib import Path
EXD = Path(os.environ.get('E27_TC_EXD') or os.environ.get('TC_EXD') or
           Path(os.environ.get('E27_TC') or Path(ROOT).parent / 'FINAL FANTASY XIV TC') / '素材提取/named_tables/exd')
BLU = 36
UNLOCK_BITS = 92 * 8          # PlayerSetup 0x363, 92 B (docs/original-client-travel-packets.md:140; zone_c.py:155-160)

# sheet -> {name: (column index, type code, offset)}
COLS = {
    'AozAction': {'Action': (0, 7, 0), 'Rank': (1, 3, 4)},
    'AozActionTransient': {'Number': (0, 3, 22), 'Description': (3, 0, 4), 'Icon': (1, 7, 8), 'RequiredForQuest': (6, 7, 12),
                           'PreviousQuest': (7, 7, 16), 'Location': (5, 5, 20), 'LocationKey': (4, 3, 23)},
    'Action': {'Name': (0, 0, 0), 'UnlockLink': (48, 7, 4), 'ClassJob': (10, 2, 55)},
    'ClassJob': {'Name': (0, 0, 0), 'Abbreviation': (1, 0, 4), 'IsLimitedJob': (48, 25, 108)},
    'BNpcName': {'Singular': (0, 0, 0)},
    'HowToPage': {'Text0': (4, 0, 0)},
}
MACRO = re.compile(rb'\x02.*?\x03', re.S)
NEWLINE = '\x02\x10\x01\x03'


def rows(sheet, keys=None):
    h = Exh(sheet, EXD)
    spec = COLS[sheet]
    for name, (ci, t, o) in spec.items():
        if tuple(h.cols[ci]) != (t, o):
            raise ValueError('%s.%s: EXH column %d is %r, expected %r' % (sheet, name, ci, h.cols[ci], (t, o)))
    out = {}
    for page, _ in h.pages:
        for key, _, _, _, body in load_page(sheet, page, root=EXD)[3]:
            if keys is not None and key not in keys:
                continue
            out[key] = {name: read_col(h, body, ci) for name, (ci, _, _) in spec.items()}
    return out


def plain(s):
    return MACRO.sub(b'', (s or '').encode('utf-8')).decode('utf-8')


def first_line(s):
    """The first line of an AozActionTransient description, verbatim TC text (it names the teaching monster or source)."""
    return plain((s or '').split(NEWLINE)[1] if (s or '').startswith(NEWLINE) else (s or '').split(NEWLINE)[0]).strip()


def build():
    aoz = rows('AozAction')
    tr = rows('AozActionTransient')
    act = rows('Action')
    by_name = {}
    for k, v in act.items():
        by_name.setdefault(v['Name'], []).append(k)
    spells = []
    for k in sorted(aoz):
        a = aoz[k]
        if not a['Action']:
            continue                      # row 0 is the empty row
        t = tr[k]
        ac = act[a['Action']]
        if ac['ClassJob'] != BLU:
            raise ValueError('AozAction %d -> Action %d is ClassJob %r' % (k, a['Action'], ac['ClassJob']))
        spells.append({
            'aozRow': k, 'number': t['Number'], 'action': a['Action'], 'name': ac['Name'], 'rank': a['Rank'],
            'unlockLink': ac['UnlockLink'], 'location': t['Location'], 'locationKey': t['LocationKey'],
            'requiredForQuest': t['RequiredForQuest'], 'previousQuest': t['PreviousQuest'], 'icon': t['Icon'],
            'sourceLine': first_line(t['Description']),
            'sameNameOtherActions': sorted(x for x in by_name.get(ac['Name'], []) if x != a['Action']),
        })
    cj = rows('ClassJob', {BLU})[BLU]
    guide = {k: plain(v['Text0']) for k, v in rows('HowToPage', {2502, 2503, 2504, 2505}).items()}
    sheet_hash = {s: hashlib.sha256((EXD / (s + '.exh')).read_bytes()).hexdigest()
                  for s in COLS}
    return {
        'schema': 'e27-sys-blue-mage/spells-v1',
        'source': 'installed TC named_tables (AozAction, AozActionTransient, Action, ClassJob, HowToPage); built by work/original-client-run/e27_blue_mage_build.py',
        'evidence': {'labels': 'values MEASURED (sheet rows); column names INFERRED (R10 schema, type/offset matched); LocationKey meaning OPEN',
                     'exhSha256': sheet_hash},
        'classJob': {'row': BLU, 'name': cj['Name'], 'abbreviation': cj['Abbreviation'], 'isLimitedJob': cj['IsLimitedJob']},
        'guide': {str(k): guide[k] for k in sorted(guide)},
        'activeLimit': 24,
        'spells': spells,
    }


def main():
    data = build()
    text = json.dumps(data, ensure_ascii=False, indent=1) + '\n'
    if '--check' in sys.argv:
        with open(OUT, encoding='utf-8') as f:
            same = f.read() == text
        print('spells.json', 'matches the sheets' if same else 'DIFFERS from the sheets')
        return 0 if same else 1
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    print('wrote', OUT, len(data['spells']), 'spells')
    return 0


if __name__ == '__main__':
    sys.exit(main())
