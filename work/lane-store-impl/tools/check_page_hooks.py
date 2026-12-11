"""DELTA 2026-12-08b check: apply tools/hooks_page.py to COPIES of the current work/original-client-run files (read-only source) under
work/lane-store-impl/build/page-hooked/, py_compile them, and drive the hooked bridge's 商城 page methods without sockets or a client.
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/check_page_hooks.py"""
import argparse
import os
import py_compile
import shutil
import struct
import sys
import threading
from pathlib import Path

LANE = Path(__file__).resolve().parents[1]
REPO = LANE.parents[1]
SRC = REPO / 'work' / 'original-client-run'
OUT = LANE / 'build' / 'page-hooked'
RUN = OUT / 'work' / 'original-client-run'
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hooks import apply_text          # noqa: E402
from hooks_page import BRIDGE_PAGE_PY, LAUNCH_PAGE_PY   # noqa: E402
from hooks_web import BRIDGE_WEB_PY, LAUNCH_WEB_PY   # noqa: E402
from hooks_overlay import BRIDGE_OVERLAY_PY, LAUNCH_OVERLAY_PY   # noqa: E402

FAILS = []


def check(n, c, info=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' ' + str(info)))
    if not c:
        FAILS.append(n)


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    RUN.mkdir(parents=True)
    for f in SRC.glob('*.py'):
        shutil.copy(f, RUN / f.name)
    for f in ('store_flow.py', 'store_page.py', 'store_page_cave.py', 'test_store_page.py', 'store_web.py', 'test_store_web.py', 'store_overlay.py', 'store_host.py'):
        shutil.copy(LANE / 'drop' / 'work' / 'original-client-run' / f, RUN / f)
    (OUT / 'data' / 'original-client' / 'store').mkdir(parents=True)
    for f in ('catalogue.json', 'store-page-map.json'):
        shutil.copy(LANE / 'drop' / 'data' / 'original-client' / 'store' / f, OUT / 'data' / 'original-client' / 'store' / f)
    shutil.copytree(LANE / 'drop' / 'tools', OUT / 'tools')
    shutil.copytree(LANE / 'page' / 'out', RUN / 'store-pages')
    shutil.copytree(LANE / 'web' / 'out', RUN / 'store-web')
    shutil.copytree(LANE / 'drop' / 'work' / 'original-client-run' / 'store-web-src', RUN / 'store-web-src')
    # Sections 8, 9 and 10 are merged in the real tree (2026-12-08, re-checked): their edits must be present (no-ops here). Section 10
    # rewrote one line each that 9 had added, so 9's W4 / launcher block are checked through 10's text. Section 11 has no edit in these files.
    for name, edits in (('bridge_front.py', BRIDGE_PAGE_PY + BRIDGE_WEB_PY[:3] + BRIDGE_OVERLAY_PY),
                        ('launch_mem.py', LAUNCH_WEB_PY[1:] + LAUNCH_OVERLAY_PY)):
        p = RUN / name
        raw = p.read_bytes()
        bom = raw.startswith(b'\xef\xbb\xbf')
        text = (raw[3:] if bom else raw).decode('utf-8')
        out = apply_text(text, edits, name)
        check('%s: sections 8/9/10 present (or applied) and idempotent' % name, apply_text(out, edits, name) == out)
        p.write_bytes((b'\xef\xbb\xbf' if bom else b'') + out.encode('utf-8'))
        try:
            py_compile.compile(str(p), doraise=True)
            check('%s: compiles' % name, True)
        except py_compile.PyCompileError as e:
            check('%s: compiles' % name, False, e)


def drive():
    sys.path.insert(0, str(RUN))
    os.chdir(RUN)
    import inventory_flow as flow
    import bridge_front as bf
    import e3_exp as e3
    import event_packets as ep
    import store_page as stp

    class Conn:
        def __init__(self): self.sent = []; self.payloads = []
        def ipc(self, name, payload, opcode=None, src=None): self.sent.append((name, opcode)); self.payloads.append(payload)

    class Link:
        def __init__(self): self.msgs = []
        def send(self, **m): self.msgs.append(m)

    def bridge():
        b = object.__new__(bf.BridgeConn)
        b.c = Conn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
        b.link = Link(); b.a = argparse.Namespace(char_class=1, territory=140)
        b.inv_pending = {}; b.inv_alloc = flow.CtxAllocator(); b.evflow = None
        b.in_world = True; b.zoning = False; b.actors = {}; b.party_ids = []; b.player = 0x10000005
        b.inv_mirror = flow.InventoryMirror({'slots': [{'c': 0, 's': 0, 'item': 36656, 'qty': 1000}]})
        b._conditions_release = lambda *a, **k: b.logs.append('released')
        return b

    def names(b): return [n for n, _ in b.c.sent]

    for k in ('OF_STORE', 'OF_STORE_PAGE', 'OF_STORE_PAGE_MENU', 'OF_STORE_MAIL', 'OF_STORE_FITTING_PATCH'):
        os.environ.pop(k, None)
    check('hooked bridge imports store_page', bf.stp is not None)
    b = bridge()
    trig = struct.pack('<HxxIIIIxxxxQ', 0xF101, 0, 0, 0, 0, 0)
    check('switches off: CT 0xF101 not consumed', b._store_client(e3.C_TRIGGER, trig) is False and b.c.sent == [])
    os.environ.update(OF_STORE='1', OF_STORE_PAGE='1', OF_STORE_PAGE_MENU='1', OF_STORE_MAIL='1')
    b = bridge()
    check('no launcher marker -> page refused', b._store_client(e3.C_TRIGGER, trig) is True and b.c.sent == [])
    stp.write_marker(stp.load_map()['mapSha256'], 1)
    check('CT 0xF101 -> page opens (EventStart + EventPlay)', b._store_client(e3.C_TRIGGER, trig) is True and names(b) == ['EventStart', 'EventPlay'], (names(b), b.logs[-3:]))
    pm = stp.load_map()
    e = pm['entries'][0]
    op, = [o for c, o, s in ep.EVENT_YIELD if c == 8]
    y = ep.encode_client(op, (stp.SHOP_HANDLER, 1, 0, [0, 0, e['specialShop'], 0, e['index']]))
    check('yield consumed -> store-op to the rules', b._store_client(op, y) is True and b.link.msgs and b.link.msgs[-1]['entry'] == e['item']
          and b.link.msgs[-1]['via'] == 'page', (b.link.msgs, b.logs[-3:]))
    ctx = b.link.msgs[-1]['ctx']
    b.r_store_result(dict(type='store-result', ctx=ctx, op='buy', accepted=False, reason='bag-full', log=1780))
    check('bag full -> resent with mail and a fresh ctx', b.link.msgs[-1].get('mail') is True and b.link.msgs[-1]['ctx'] != ctx)
    ctx = b.link.msgs[-1]['ctx']
    n0 = len(b.c.sent)
    b.r_store_result(dict(type='store-result', ctx=ctx, op='buy', accepted=True, reason=None, mail=True, changed=[],
                          bought=[dict(item=e['item'], price=e['price'])]))
    check('accepted -> receipt + EventPlay scene 2', names(b)[n0:][-1] == 'EventPlay' and len(names(b)[n0:]) >= 2, names(b)[n0:])
    rop, = [o for c, o, s in ep.EVENT_RETURN if c == 2]
    n1 = len(b.c.sent)
    check('scene 2 return keeps the page', b._store_client(rop, ep.encode_client(rop, (stp.SHOP_HANDLER, 2, 0, []))) is True
          and len(b.c.sent) == n1 and b.store_page is not None)
    b._store_page_open('again')
    check('second open replaces the session (no lock-out)', names(b)[-2:] == ['EventStart', 'EventPlay'] and b.store_page.open)
    r = ep.encode_client(rop, (stp.SHOP_HANDLER, 1, 0, []))
    check('close -> EventFinish + conditions released', b._store_client(rop, r) is True and names(b)[-1] == 'EventFinish'
          and 'released' in b.logs and b.store_page is None)
    b2 = bridge()
    b2.r_store_result(dict(type='store-result', ctx=1, op='buy', accepted=False, reason='x', log=0))
    check('store-result without page goes to the old path', 'EventPlay' not in names(b2))
    # ---- web front through the hooked bridge (one loopback listener on a random port, closed at the end)
    import json as _j, http.client, store_web as stw
    for k in ('OF_STORE_PAGE', 'OF_STORE_PAGE_MENU'):
        os.environ.pop(k, None)
    os.environ['OF_STORE_WEB'] = '1'
    port = stw.free_port()
    info = stw.new_session(port)
    b = bridge(); b.store_state = {'mountOrders': [], 'mailbox': []}
    check('hooked bridge imports store_web', bf.stw is not None)
    b._store_on()
    srv = stw._SERVER
    check('in-world bridge starts the loopback server on the session port', srv is not None and srv.port == port and stw.CURRENT is b)
    pm = _j.loads((RUN / 'store-web' / 'data.json').read_text(encoding='utf-8'))
    it = next(i for i in pm['items'] if i['onSale'] and i['tab'] == 'mount')
    out = {}
    def post():
        c = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
        body = _j.dumps({'entry': it['item'], 'confirm': True}).encode()
        c.request('POST', '/s/%s/api/buy' % info['token'], body, {'Host': '127.0.0.1:%d' % port, 'Origin': 'http://127.0.0.1:%d' % port,
                  'Content-Type': 'application/json', 'X-Store-Token': info['token']})
        r = c.getresponse(); out['status'] = r.status; out['body'] = _j.loads(r.read()); c.close()
    t = threading.Thread(target=post); t.start()
    import time as _t
    for _ in range(100):
        if any(m.get('via') == 'web' for m in b.link.msgs):
            break
        _t.sleep(0.05)
    sent = [m for m in b.link.msgs if m.get('via') == 'web']
    check('web purchase -> store-op via web on the rules link', len(sent) == 1 and sent[0]['entry'] == it['item'] and sent[0]['op'] == 'buy')
    n0 = len(b.c.sent)
    b.r_store_result(dict(type='store-result', ctx=sent[0]['ctx'], op='buy', accepted=True, reason=None, mail=False, balance=10,
                          changed=[], bought=[dict(item=it['item'], price=it['price'], qty=1)]))
    t.join(10)
    check('HTTP answer = TC receipt text', out.get('status') == 200 and out['body']['ok'] and it['name'] in out['body']['message'], out)
    check('client got the normal in-game receipt packets', len(b.c.sent) > n0, names(b)[n0:])
    calls = []
    stw.open_in_browser.__defaults__ = (calls.append,)
    b._store_web_open()
    check('chat store web -> OS opens our loopback URL only', calls == [srv.url()] and stw.is_loopback_url(calls[0]))
    # ---- overlay mode (section 10) through the hooked bridge; no Edge is started here (no game window -> browser fallback)
    import store_overlay as sov
    os.environ['OF_STORE_OVERLAY'] = '1'
    fb = []
    built = LANE / 'build' / 'store-host'
    if (built / 'store-host.exe').is_file():          # the locally built host next to the front, as the copy list puts it
        shutil.copytree(built, RUN / 'store-host')
    ov = sov.install(srv, log=b.L, pid_provider=lambda: 0, profile_root=OUT / 'overlay-profiles', browser=lambda: fb.append(srv.url()))
    import store_host as shost
    if (RUN / 'store-host' / 'store-host.exe').is_file():
        check('overlay chain: our own host first (store-host.exe found next to the front)', isinstance(ov, shost.HostOverlay))
    b._store_web_open()
    check('overlay on, no game window -> chat store web falls back to the browser tab', fb == [srv.url()] and ov.state == 'closed'
          and any('no-game-window (browser)' in str(x) for x in b.logs), b.logs[-3:])
    c = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
    c.request('POST', '/s/%s/api/overlay' % info['token'], b'{"action":"close"}', {'Host': '127.0.0.1:%d' % port,
              'Content-Type': 'application/json', 'X-Store-Token': info['token']})
    r = c.getresponse(); ok = r.status == 200 and _j.loads(r.read())['result'] == 'not-open'; c.close()
    check('api/overlay close (ping form: token header, no Origin) answered', ok)
    c = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
    c.request('POST', '/s/%s/api/overlay' % info['token'], b'{"action":"close"}', {'Host': '127.0.0.1:%d' % port,
              'Content-Type': 'application/json', 'X-Store-Token': 'wrong-token-wrong-token'})
    r = c.getresponse(); check('api/overlay refuses a wrong token', r.status == 403); r.read(); c.close()
    os.environ.pop('OF_STORE_OVERLAY')
    calls.clear()
    srv.overlay_action = None
    b._store_web_open()
    check('overlay off -> browser path unchanged', calls == [srv.url()])
    srv.stop()
    lm = (RUN / 'launch_mem.py').read_text(encoding='utf-8')
    check('launch_mem: WebURL page joins the same block only with OF_STORE_WEB', "SW=store_web.new_session() if os.environ.get('OF_STORE_WEB','0')=='1' else None" in lm
          and "store_web.weburl_page(SW,target=OVT)] if SW else []" in lm
          and lm.count('store_page_cave.patches(BA)') == 1)
    check('launch_mem: page block before the E3 loop, behind OF_STORE_PAGE', lm.index("OF_STORE_PAGE','0')=='1'") < lm.index('    for rva,orig,new in E3:'))
    check('launch_mem: overlay ping target only with OF_STORE_OVERLAY and an existing exe; pid noted for the front',
          'store_web.overlay_ping_target(store_web.OVERLAY_PING) if SW and store_web.overlay_on() and store_web.OVERLAY_PING.is_file()' in lm
          and 'store_web.note_game_pid(pi.pid)' in lm and lm.index('note_game_pid') < lm.index('    for rva,orig,new in E3:'))
    # the launcher statements themselves, run against copies (session file and page bytes), no process
    sess = RUN / 'logs' / 'store-web.json'
    info2 = stw.new_session(stw.free_port(), path=sess)
    stw.note_game_pid(4242, path=sess)
    check('session file carries the game pid for the front', stw.session_pid(sess) == 4242 and stw.read_session(sess)['token'] == info2['token'])
    exe = LANE / 'build' / 'overlay-ping' / 'overlay-ping.exe'
    if exe.is_file():
        fp, page = stw.weburl_page(info2, target=stw.overlay_ping_target(exe))
        check('WebURL page with overlay target: exe path rows, no URL', str(exe.resolve()).encode() in page and b'127.0.0.1' not in page)


if __name__ == '__main__':
    build()
    drive()
    print('%d failed' % len(FAILS) if FAILS else 'ALL PASS')
    sys.exit(1 if FAILS else 0)
