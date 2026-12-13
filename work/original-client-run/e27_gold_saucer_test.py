"""E27 wire-gold-saucer engineering checks, front side (switch OF_SAUCER=1, default off). Offline replay: no sockets, no client, no rules
host. Drives e27_gold_saucer_front with the C2S Talk 766 payloads of e27_gold_saucer_replay.json (layout: docs/original-client-event-packets.md
section 3) on a fake bridge, compares every rules-host message with the fixture (the host side replays the same fixture in
src/Reimagined.OriginalFront/E27/GoldSaucerHost.cs GoldSaucerChecks), checks that the client answer of the same packet is still the existing
EventStart 721 + EventFinish 177 pair (event_flow.unhandled_start_step), feeds every recorded host reply to on_host, and re-reads the
MEASURED constants from the read-only TC sheets and the NPC data. Nothing here proves client behaviour.

Run: python -I -B -X utf8 e27_gold_saucer_test.py [--root <repo root>]"""
import argparse
from pathlib import Path
import glob
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import e27_gold_saucer_front as gsf   # noqa: E402

FAILS = []
COUNT = [0]


def check(ok, what):
    COUNT[0] += 1
    if not ok:
        FAILS.append(what)
    print(('ok   ' if ok else 'FAIL ') + what)


class Link:
    def __init__(self):
        self.sent = []

    def send(self, **m):
        self.sent.append(m)


class Bridge:
    def __init__(self, territory):
        self.in_world, self.zoning, self.link, self.lines = True, False, Link(), []
        self.a = type('A', (), {'territory': territory})()
        self.evflow = None

    def L(self, s):
        self.lines.append(s)


def with_env(env, fn):
    before = os.environ.get(gsf.SWITCH)
    try:
        os.environ.pop(gsf.SWITCH, None)
        if set(env) - {gsf.SWITCH}:
            raise ValueError('unexpected fixture environment')
        os.environ.update(env)
        return fn()
    finally:
        os.environ.pop(gsf.SWITCH, None)
        if before is not None:
            os.environ[gsf.SWITCH] = before


def replay(root):
    doc = json.load(open(os.path.join(HERE, 'e27_gold_saucer_replay.json'), encoding='utf-8'))
    try:
        import event_flow as evf
    except Exception as e:   # pragma: no cover
        evf = None
        check(False, 'event_flow import failed: %r' % (e,))
    b = Bridge(130)
    check(with_env({}, lambda: gsf.on_host(b, {'op': 'mgp-sync'})) is None and not b.lines,
          'disabled host result has no side effects')
    sent_before = 0
    for c in doc['cases']:
        if c.get('client') is None:
            continue
        b.a.territory = c['territory']
        op, payload = c['client']['opcode'], bytes.fromhex(c['client']['payloadHex'])
        got = with_env(c.get('env', {}), lambda: gsf.on_client(b, op, payload, root=root))
        new = b.link.sent[sent_before:]
        sent_before = len(b.link.sent)
        want = c['toHost']
        check(got == want and new == ([want] if want is not None else []),
              'front %s: sent %s' % (c['name'], json.dumps(new, ensure_ascii=False)))
        # the client answer is the existing code's, unchanged by the switch: one start + one finish naming the clicked handler
        if evf is not None and op == gsf.C_TALK and len(payload) >= 12:
            d = evf.ep.decode_client(op, payload)
            st = with_env(c.get('env', {}), lambda: evf.unhandled_start_step(d, 0x10000001, c['territory']))
            names = [p[0] for p in st.packets]
            opcodes = [p[1] for p in st.packets]
            start = st.packets[0][2]
            fin = st.packets[1][2]
            check(names == ['EventStart', 'EventFinish'] and opcodes == [721, 177] and st.finished == [d['handler']] and
                  struct.unpack_from('<I', start, 8)[0] == d['handler'] and struct.unpack_from('<I', fin, 0)[0] == d['handler'],
                  'client answer %s: %s %s handler %#x (existing safety-net pair)' % (c['name'], names, opcodes, d['handler']))
    # not in world / zoning / no link: nothing
    for attr, val in (('in_world', False), ('zoning', True), ('link', None)):
        z = Bridge(130)
        setattr(z, attr, val)
        p = bytes.fromhex(doc['cases'][0]['client']['payloadHex'])
        check(with_env({'OF_SAUCER': '1'}, lambda: gsf.on_client(z, 766, p, root=root)) is None and (z.link is None or not z.link.sent),
              'front: nothing sent with %s=%r' % (attr, val))
    # every recorded host reply is logged only (no client packet is built: window and MGP display OPEN)
    for c in doc['cases']:
        if c.get('fromHost') is None:
            continue
        h = Bridge(130)
        line = with_env({gsf.SWITCH: '1'}, lambda: gsf.on_host(h, c['fromHost']))
        check(line is not None and line.startswith('SAUCER host %s' % c['fromHost']['op']) and not h.link.sent and h.lines == [line],
              'on_host %s: %s' % (c['name'], line))
    mgp = [c for c in doc['cases'] if c['name'] == 'mgp-sync'][0]
    check(gsf.mgp_sync_message(6) == mgp['toHost'], 'mgp_sync_message equals the fixture request')
    check(not gsf.on({}) and not gsf.on({'OF_SAUCER': '0'}) and gsf.on({'OF_SAUCER': '1'}), 'switch parsing: only OF_SAUCER=1 is on')


def data_checks(root):
    t = gsf.triad_npcs(130, root)
    check(t.get(0x230009) == (1001353, '莫莫蒂'), 'npc data: 130 handler 0x230009 -> %r' % (t.get(0x230009),))
    hs = {}
    direct = set()
    for f in glob.glob(os.path.join(root, 'data', 'original-client', 'npcs', '*.json')):
        terr = int(os.path.splitext(os.path.basename(f))[0])
        with open(f, encoding="utf8") as source:
            npc_doc = json.load(source)
        direct.update((terr, a["handlerId"]) for n in npc_doc.get("npcs", [])
                      for a in n.get("handlers", []) if a["kind"] == "TripleTriad")
        check_ids = set(gsf.triad_npcs(terr, root))
        if check_ids != {x for area, x in direct if area == terr}:
            check(False, 'triad link mismatch in territory %s' % terr)
        for h in check_ids:
            hs[h] = terr
    check(len(hs) == 115 and set(hs) == {x for _, x in direct} and all(gsf.is_triad_handler(h) and gsf.TRIAD_FIRST_ROW <= h <= gsf.TRIAD_LAST_ROW for h in hs),
          'npc data: %d TripleTriad handler links, all type 0x23 inside the sheet range' % len(hs))
    try:
        sys.path.insert(0, os.path.join(root, 'tools', 'store'))
        from exdio import Exh, parse_exd, read_col
        tc = Path(os.environ.get("E27_TC") or Path(root).resolve().parent / "FINAL FANTASY XIV TC")
        EXD = Path(os.environ.get("E27_EXD") or os.environ.get("TC_EXD") or tc / "素材提取/named_tables/exd")
    except Exception as e:
        check(False, 'exdio import failed %r' % (e,)); return
    if not EXD.exists():
        check(False, 'missing TC sheets'); return
    h = Exh('TripleTriad', EXD)
    rows = [r[0] for r in parse_exd((EXD / h.page_name(h.pages[0][0])).read_bytes())]
    check(h.rows == 142 and h.pages == [(0x230000, 142)] and rows[0] == gsf.TRIAD_FIRST_ROW and rows[-1] == gsf.TRIAD_LAST_ROW
          and len(rows) == 142 and set(hs) <= set(rows),
          'sheet TripleTriad: %d rows %#x..%#x, page %s, every NPC handler is a row' % (len(rows), rows[0], rows[-1], h.pages))
    it = Exh('Item', EXD)
    name = None
    for rid, off, size, sub, body in parse_exd((EXD / it.page_name(0)).read_bytes()):
        if rid == gsf.MGP_ITEM:
            name = read_col(it, body, 0)
    check(name == '金碟幣', 'sheet Item %d name %r' % (gsf.MGP_ITEM, name))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=gsf.ROOT)
    a = ap.parse_args()
    replay(a.root)
    data_checks(a.root)
    print('%s e27_gold_saucer %d/%d' % ('PASS' if not FAILS else 'FAIL', COUNT[0] - len(FAILS), COUNT[0]))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
