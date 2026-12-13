"""E27 doh-BTN FINAL addition: cross-check the hand-over counts of the 13 definitions against the decoded quest Lua trade rows
(data/story/scenes/<id>.json hooks.GetNpcTradeItemInfo, client-lua-static) and the item names against the project item index
(data/original-client/items/items.json). Read-only; no sheets needed. usage: py -I -B -X utf8 tests/e27-doh-BTN/check_btn_trade.py"""
import json, re, sys
from pathlib import Path

if __name__ == "__main__":
    REPO = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists())
    D = REPO / 'data/original-client/quests/e27-doh-BTN'
    reg = json.loads((D / 'register.json').read_text(encoding='utf-8'))
    names = {r['id']: r['name'] for r in json.loads((REPO / 'data/original-client/items/items.json').read_text(encoding='utf-8'))['rows']}
    fails = []
    def check(name, ok, info=''):
        print(('PASS ' if ok else 'FAIL ') + name + (' ' + str(info) if info and not ok else ''))
        if not ok: fails.append(name)
    row = re.compile(r'\{1=(R?ITEM)(\d+), 2=(\d+), 3=(true|false)')
    for q in reg['quests']:
        qid = q['questId']
        f = json.loads((D / q['file']).read_text(encoding='utf-8'))
        sc = json.loads((REPO / f'data/story/scenes/{qid}.json').read_text(encoding='utf-8'))
        rows = []
        for s in sc['hooks'].get('GetNpcTradeItemInfo', {}).get('steps', []):
            for a in s.get('args', []):
                m = row.search(a.get('expr', ''))
                if m and m.group(1) == 'RITEM':
                    rows.append((int(m.group(2)), int(m.group(3)), m.group(4) == 'true'))
        want = {i: r for i, r in enumerate(f['itemRequirements'])}
        counts = {k for k in (r[1] for r in rows)}
        check(f'{qid} trade rows exist iff the definition has an item', bool(rows) == bool(want))
        for i, r in want.items():
            check(f'{qid} RITEM{i} count equals every Lua trade row', bool(rows) and all(c == r['count'] for k, c, _ in rows if k == i), (r['count'], rows))
            check(f'{qid} RITEM{i} is not an HQ-only row', all(h is False for k, _, h in rows if k == i))
            check(f'{qid} item {r["item"]} name equals items.json', names.get(r['item']) == r['name'], (names.get(r['item']), r['name']))
    print('FAILED' if fails else 'ALL PASS', len(fails))
    sys.exit(1 if fails else 0)
