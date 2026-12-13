"""E27 c5-sys-treasure-hunt data check: re-reads data/original-client/e27-sys-treasure-hunt/treasure-g1.json against the read-only TC
named_tables (tools/store/exdio.py). Verifies the page hashes, names (verbatim), the 45 TreasureSpot row 1 Level points, the dig radius
text and the LogMessage bytes. Fails closed when the TC export is not present. Run: python -B e27_treasure_hunt_check_data.py"""
import hashlib
import json
import os
import struct
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
DATA = os.path.join(ROOT, 'data', 'original-client', 'e27-sys-treasure-hunt', 'treasure-g1.json')
N = [0, 0]


def check(ok, what):
    N[0] += 1
    if ok:
        N[1] += 1
    print(('PASS ' if ok else 'FAIL ') + what)


def main():
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'store'))
    from exdio import Exh, load_page, read_col
    tc = Path(os.environ.get("E27_TC") or Path(ROOT).parent / "FINAL FANTASY XIV TC")
    EXD = Path(os.environ.get("E27_EXD") or os.environ.get("TC_EXD") or tc / "素材提取/named_tables/exd").resolve()
    if not os.path.isdir(EXD):
        print('FAIL e27_treasure_hunt_check_data: TC export %s not present' % EXD)
        return 1
    with open(DATA, encoding='utf-8') as f:
        d = json.load(f)

    def row(sheet, key, cols):
        h = Exh(sheet, EXD)
        for page, cnt in h.pages:
            if page <= key < page + cnt:
                for k, _, _, n, body in load_page(sheet, page, root=EXD)[3]:
                    if k == key:
                        if h.variant == 2:
                            return [[read_col(h, body, c, j) for c in cols] for j in range(n)], h, body
                        return [read_col(h, body, c) for c in cols], h, body
        return None, h, None

    expected = {'Action': ['Action_0_tc.exd'], 'EventItem': ['EventItem_2000000_tc.exd'], 'GeneralAction': ['GeneralAction_0_tc.exd'], 'HowToPage': ['HowToPage_0_tc.exd'], 'Item': ['Item_6500_tc.exd'], 'Level': ['Level_1034660.exd'], 'LogMessage': ['LogMessage_0_tc.exd'], 'Quest': ['Quest_65536_tc.exd'], 'TreasureHuntRank': ['TreasureHuntRank_0.exd'], 'TreasureSpot': ['TreasureSpot_0.exd']}
    if {k: [x['page'] for x in vals] for k, vals in d['sources'].items()} != expected:
        raise ValueError("unexpected source inventory")
    for sheet, pages in d['sources'].items():
        for p in pages:
            fp = EXD / p['page']
            if fp.resolve() != fp:
                raise ValueError('redirected source page')
            with open(fp, 'rb') as f:
                check(hashlib.sha256(f.read()).hexdigest() == p['sha256'], 'source page %s unchanged' % p['page'])
    r = d['rank']
    # physical columns (index, type, offset) as the builder checked them against the R10 schema
    v, _, _ = row("TreasureHuntRank", 1, [2, 3, 5])   # ItemName i32@4, KeyItemName i32@8, MaxPartySize u8@19
    check(v == [r['mapItem'], r['keyItem'], r['maxPartySize']], 'TreasureHuntRank 1 = map %s key %s party %s' % tuple(v))
    v, h, _ = row('Item', r['mapItem'], [9])
    check(h.cols[9][0] == 0 and v[0] == r['mapItemName'], 'Item %d name %s' % (r['mapItem'], v[0]))
    v, h, _ = row('EventItem', r['keyItem'], [0])
    check(h.cols[0][0] == 0 and v[0] == r['keyItemName'], 'EventItem %d name %s' % (r['keyItem'], v[0]))
    u = d['unlock']
    v, h, _ = row('Quest', u['quest'], [0])
    check(v[0] == u['questName'], 'Quest %d name %s' % (u['quest'], v[0]))
    v, h, _ = row('GeneralAction', 20, [0, 1])
    check(v[0] == d['actions']['dig']['name'] and ('半徑%d米' % d['actions']['dig']['radiusMetres']) in v[1],
          'GeneralAction 20 %s description holds 半徑%d米' % (v[0], d['actions']['dig']['radiusMetres']))
    spots, h, _ = row('TreasureSpot', 1, [0])
    locs = [s[0] for s in spots]
    check(locs == [s['level'] for s in d['spots']] and len(locs) == 45, 'TreasureSpot 1: %d subrows, Level ids in order' % len(locs))
    bad = 0
    for s in d['spots']:
        # Level physical columns: X/Y/Z = 0/1/2 (f32 @0/@4/@8), Territory = 9 (u16 @30), as the builder checked against the schema
        lv, lh, _ = row('Level', s['level'], [0, 1, 2, 9])
        if lv is None or lh.cols[9] != (5, 30) or lh.cols[0] != (9, 0):
            bad += 1; continue
        if [round(x, 4) for x in lv[:3]] != [s['x'], s['y'], s['z']] or lv[3] != s['territory']:
            bad += 1
    check(bad == 0, 'Level xyz and territory of all %d spots match (%d mismatches)' % (len(d['spots']), bad))
    lh = Exh('LogMessage', EXD)
    so_col = lh.cols[5][1]   # Text = column 5 (string @0), schema-checked by the builder
    bad = []
    for k, m in d['logMessages'].items():
        _, _, body = row('LogMessage', int(k), [])
        so = struct.unpack_from('>I', body, so_col)[0]
        raw = body[lh.dsz + so: body.index(b'\0', lh.dsz + so)]
        if raw.hex() != m['textHex']:
            bad.append(k)
    check(not bad, 'LogMessage bytes of %d rows match %s' % (len(d['logMessages']), bad))
    print('%s e27_treasure_hunt_check_data %d/%d' % ('PASS' if N[0] == N[1] else 'FAIL', N[1], N[0]))
    return 0 if N[0] == N[1] else 1


if __name__ == '__main__':
    sys.exit(main())
