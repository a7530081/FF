#!/usr/bin/env python
"""Parse raw.txt (DOM text of thewakingsands.github.io/blue-mage) into sources.json.

usage: python -I -B parse.py <raw.txt> <sources.json>
"""
import json
import re
import sys

PATCH = re.compile(r'^\d\.\d+$')
HEAD = re.compile(r'^No\.(\d+) (.+?) \(Lv\.(\d+)\)$')
SRC = re.compile(r'^(?P<body>.+?) Lv\.(?P<lv>\d+)$')
COORD = re.compile(r'\s*\(x:(?P<x>[\d.]+), y:(?P<y>[\d.]+)\)')
RANK = re.compile(r'\s*\[(?P<r>[ABS])\]')

TRIAL_KEYS = ('歼灭战', '歼殛战', '讨伐战', '镇魂战', '诗魂战', '幽夜歼灭战', '破坏作战', '狂想作战')
RAID_KEYS = ('亚历山大机神城', '欧米茄', '伊甸', '巴哈姆特大迷宫')


def classify_place(place, has_coord, rank, parts):
    if len(parts) == 3:
        return 'fate'
    if rank:
        return 'hunt'
    if has_coord:
        return 'field'
    return None


def main(raw, out):
    lines = [l.rstrip('\n') for l in open(raw, encoding='utf8') if not l.startswith('#')]
    spells = []
    cur = None
    patch = None
    last_src = None
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        if PATCH.match(s) and not ln.startswith(' '):
            patch = s
            continue
        m = HEAD.match(s)
        if m and not ln.startswith(' '):
            cur = {'no': int(m.group(1)), 'cnName': m.group(2), 'minLevel': int(m.group(3)),
                   'patch': patch, 'sources': []}
            spells.append(cur)
            last_src = None
            continue
        if cur is None:
            continue
        if not ln.startswith(' '):
            # note line: belongs to the preceding source
            if last_src is not None:
                last_src['note'] = (last_src['note'] + ' / ' if last_src['note'] else '') + s
            continue
        src = {'kind': None, 'zoneCn': None, 'x': None, 'y': None, 'rank': None, 'fateCn': None,
               'monstersCn': [], 'level': None, 'note': None, 'rawLine': s}
        if s.startswith('自动习得'):
            src['kind'] = 'auto'
            src['level'] = int(re.search(r'Lv\.(\d+)', s).group(1))
        elif '天青图腾' in s:
            src['kind'] = 'totem'
            src['level'] = int(re.search(r'Lv\.(\d+)$', s).group(1))
            src['note'] = re.sub(r' Lv\.\d+$', '', s)
        else:
            m2 = SRC.match(s)
            body, lv = m2.group('body'), int(m2.group('lv'))
            src['level'] = lv
            parts = body.split(' - ')
            if len(parts) == 3:
                place, extra, mons = parts
                src['fateCn'] = extra
            elif len(parts) == 2:
                place, mons = parts
            else:
                raise SystemExit('cannot split: ' + s)
            mc = COORD.search(place)
            if mc:
                src['x'], src['y'] = float(mc.group('x')), float(mc.group('y'))
                place = COORD.sub('', place)
            mr = RANK.search(place)
            if mr:
                src['rank'] = mr.group('r')
                place = RANK.sub('', place)
            src['zoneCn'] = place.strip()
            # leve: "理符任务：xxx 怪" / "焚书任务：xxx 怪"
            ml = re.match(r'^((?:理符|焚书)任务：.+?》)\s*(.+)$', mons)
            if ml:
                src['kind'] = 'leve'
                src['fateCn'] = ml.group(1)
                mons = ml.group(2)
            elif len(parts) == 3:
                src['kind'] = 'fate'
            elif src['rank']:
                src['kind'] = 'hunt'
            elif mc:
                src['kind'] = 'field'
            elif '假面狂欢' in place:
                src['kind'] = 'carnivale'
            elif any(k in place for k in TRIAL_KEYS):
                src['kind'] = 'trial'
            elif any(k in place for k in RAID_KEYS):
                src['kind'] = 'raid'
            else:
                src['kind'] = 'duty'  # dungeon (or field zone without coords; fixed below)
            src['monstersCn'] = [x.strip() for x in mons.split('、') if x.strip()]
        cur['sources'].append(src)
        last_src = src

    # a place that appears as field/hunt/fate/leve somewhere is a field zone, so 'duty'
    # entries pointing at those places are really field entries without coordinates
    field_zones = {s['zoneCn'] for sp in spells for s in sp['sources']
                   if s['kind'] in ('field', 'hunt', 'fate', 'leve')}
    for sp in spells:
        for s in sp['sources']:
            if s['kind'] == 'duty' and s['zoneCn'] in field_zones:
                s['kind'] = 'field'
    json.dump({'schema': 'wakingsands-blu-sources/1', 'url': 'https://thewakingsands.github.io/blue-mage/',
               'fetched': '2026-12-08', 'tier': 'T3', 'spellCount': len(spells), 'spells': spells},
              open(out, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    import collections
    kinds = collections.Counter(s['kind'] for sp in spells for s in sp['sources'])
    print(len(spells), 'spells', sum(len(sp['sources']) for sp in spells), 'sources', dict(kinds))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
