"""Generates the lane files from local data. Writes only into --out (never into the repo unless you point it there).
usage: python -I -B -X utf8 build.py --out <dir> [--root <repo>]"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gc4_lib as L

SELECTION = Path(__file__).resolve().parent / 'selection.json'


def dump(p, o):
    Path(p).write_text(json.dumps(o, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--root', default=None)
    a = ap.parse_args()
    sel = json.loads(SELECTION.read_text(encoding='utf-8'))
    D = L.Data(a.root)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    quests = []
    for e in sel['authored']:
        q = D.defs[e['id']]
        f = L.build_quest(D, q)
        dump(out / ('%d.json' % e['id']), f)
        quests.append({'questId': e['id'], 'name': q['name'], 'level': q['level'], 'file': '%d.json' % e['id'], 'requiredCapabilities': f['capabilities'],
                       'missingCapabilities': f['missingCapabilities'], 'mergeable': False,
                       'whyNotMergeable': 'status closed; missing capabilities %s; %d gate/hazard rows' % (f['missingCapabilities'], len(f['e27']['loaderAndGateHazards']))})
    reg = dict(sel['register'])
    reg['definitionsSha256'] = D.defs_sha
    reg['quests'] = quests
    reg['mergeableNow'] = []
    dump(out / 'register.json', reg)


main()
