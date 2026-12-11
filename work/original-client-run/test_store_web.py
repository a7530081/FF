"""Checks for store_web.py: loopback HTTP server, security gates, API, messages, WebURL page. Starts ONE short-lived listener on 127.0.0.1 with
a random free port (never 17431 / 54994-54996) and closes it. No client, no rules host (fake backend).
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 test_store_web.py [--data DIR]"""
import http.client
import json
import socket
import struct
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
DROP = HERE.parents[1]
sys.path.insert(0, str(DROP / 'tools' / 'store'))
REPO = Path('D:/Download/remake')
import store_web as sw   # noqa: E402
import exdio            # noqa: E402

FAILS = []


def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else ' ' + str(info)))
    if not cond:
        FAILS.append(name)


args = sys.argv[1:]
DATA = Path(args[args.index('--data') + 1]) if '--data' in args else next(
    (p for p in (REPO / 'work/lane-store-impl/web/out', HERE / 'store-web') if (p / 'data.json').is_file()), HERE / 'store-web')
cat = sw.Catalogue(DATA)


class FakeBackend:
    def __init__(self):
        self.on = True; self.calls = []; self.bal = 5000; self.inv = [36656]; self.st = {'minions': [], 'mountOrders': [], 'mailbox': []}
        self.script = []

    def online(self):
        return self.on

    def state(self):
        return dict(store=self.st, inventory=self.inv, balance=self.bal, mailbox=len(self.st['mailbox']))

    def buy(self, entry, piece, mail, timeout=1):
        self.calls.append((entry, piece, mail))
        return self.script.pop(0) if self.script else None


be = FakeBackend()
port = sw.free_port()
while port in sw.FORBIDDEN_PORTS:
    port = sw.free_port()
info = dict(port=port, token='T' * 8 + 'abcdefgh12345678')
web = sw.StoreWeb(lambda: be, info, data_dir=DATA, src_dir=HERE / 'store-web-src', mail_fallback=lambda: True, log=lambda *a: None).start()
P = web.port
H = '127.0.0.1:%d' % P
B = '/s/%s/' % info['token']


def req(method, path, body=None, headers=None):
    c = http.client.HTTPConnection('127.0.0.1', P, timeout=5)
    h = {'Host': H}
    h.update(headers or {})
    c.putrequest(method, path, skip_host=True)
    for k, v in h.items():
        if v is not None:
            c.putheader(k, v)
    data = json.dumps(body).encode() if isinstance(body, dict) else body
    if data is not None:
        c.putheader('Content-Length', str(len(data)))
    c.endheaders(data)
    r = c.getresponse()
    out = r.read()
    c.close()
    return r.status, dict(r.getheaders()), out


POSTH = {'Origin': 'http://127.0.0.1:%d' % P, 'Content-Type': 'application/json', 'X-Store-Token': info['token']}
try:
    # binding
    check('listener bound to 127.0.0.1 only', web.httpd.server_address[0] == '127.0.0.1')
    check('port not reserved', P not in sw.FORBIDDEN_PORTS)
    # static and gates
    s, h, b = req('GET', B)
    check('index served with CSP self + no-store', s == 200 and b'<title>' in b and "default-src 'self'" in h.get('Content-Security-Policy', '')
          and h.get('Cache-Control') == 'no-store' and h.get('X-Frame-Options') == 'DENY')
    for f in ('app.js', 'style.css'):
        s, h, b = req('GET', B + 'static/' + f)
        check('static %s served' % f, s == 200 and b)
    allsrc = b''.join((HERE / 'store-web-src' / f).read_bytes() for f in ('index.html', 'app.js', 'style.css'))
    check('page has no external URL / CDN / font import', all(x not in allsrc.lower() for x in (b'http://', b'https://', b'//cdn', b'@import', b'url(')))
    check('page uses no innerHTML/eval', b'innerHTML' not in allsrc and b'eval(' not in allsrc)
    check('wrong token -> 404', req('GET', '/s/wrongtoken123456/')[0] == 404)
    check('no token -> 404', req('GET', '/')[0] == 404)
    check('wrong Host -> 403', req('GET', B, headers={'Host': 'evil.example:%d' % P})[0] == 403)
    check('Host localhost -> 403 (exact 127.0.0.1 only)', req('GET', B, headers={'Host': 'localhost:%d' % P})[0] == 403)
    for bad in ('static/../store_web.py', 'static/..%2fstore_web.py', 'icons/../../store_web.py', 'icons/1.png', 'static/data.json', '../store_web.py',
                'icons/%2e%2e/x.png', 'logs/store-web.json'):
        check('no file outside the store folders: %s' % bad, req('GET', B + bad)[0] == 404)
    s, h, b = req('GET', B + 'data.json')
    d = json.loads(b)
    check('data.json: 703 items, tabs, log rows', s == 200 and len(d['items']) == 703 and len(d['tabs']) == 7 and '1946' in d['logText'])
    ic = d['items'][0]['icon']
    s, h, b = req('GET', B + 'icons/%06d.png' % ic)
    check('icon served as PNG', s == 200 and b[:8] == b'\x89PNG\r\n\x1a\n' and h.get('Content-Type') == 'image/png', s)
    check('every sold item icon exists locally', all((DATA / 'icons' / ('%06d.png' % i['icon'])).is_file() for i in d['items'] if i['icon']))
    # state
    be.st['minions'] = [4]
    s, h, b = req('GET', B + 'api/state')
    st = json.loads(b)
    minion4 = [i['item'] for i in d['items'] if (i.get('unlock') or {}).get('kind') == 'minion' and i['unlock']['row'] == 4]
    check('state: online, balance, owned minion marked', st['online'] and st['balance'] == 5000 and set(minion4) <= set(st['owned']), st)
    be.inv.append(d['items'][[i['category'] for i in d['items']].index('outfit-piece')]['item'])
    st = json.loads(req('GET', B + 'api/state')[2])
    check('state: outfit held in inventory marked owned', be.inv[-1] in st['owned'])
    # buy gates
    item = next(i for i in d['items'] if i['onSale'] and i['tab'] == 'mount')
    body = {'entry': item['item'], 'piece': 0, 'confirm': True}
    check('GET buy -> 405', req('GET', B + 'api/buy')[0] == 405)
    check('PUT -> 405', req('PUT', B + 'api/buy', body, POSTH)[0] == 405)
    check('POST without Origin -> 403', req('POST', B + 'api/buy', body, dict(POSTH, Origin=None))[0] == 403)
    check('POST foreign Origin -> 403', req('POST', B + 'api/buy', body, dict(POSTH, Origin='http://evil.example'))[0] == 403)
    check('POST cross-site fetch -> 403', req('POST', B + 'api/buy', body, dict(POSTH, **{'Sec-Fetch-Site': 'cross-site'}))[0] == 403)
    check('POST without token header -> 403', req('POST', B + 'api/buy', body, dict(POSTH, **{'X-Store-Token': None}))[0] == 403)
    check('POST form content-type -> 415', req('POST', B + 'api/buy', body, dict(POSTH, **{'Content-Type': 'application/x-www-form-urlencoded'}))[0] == 415)
    check('POST oversized -> 413', req('POST', B + 'api/buy', b'{' + b' ' * 5000 + b'}', POSTH)[0] == 413)
    check('POST without confirm -> 400', req('POST', B + 'api/buy', {'entry': item['item']}, POSTH)[0] == 400)
    check('gates rejected before reaching the rules', be.calls == [])
    s, h, b = req('POST', B + 'api/buy', {'entry': 1, 'confirm': True}, POSTH)
    check('unknown entry -> 4523 text, no rules call', s == 200 and json.loads(b)['message'] == cat.render(4523, []) and be.calls == [])
    # outcomes
    be.script = [dict(type='store-result', ctx=1, op='buy', accepted=True, reason=None, mail=False, balance=4000,
                      bought=[dict(item=item['item'], price=item['price'], qty=1)])]
    s, h, b = req('POST', B + 'api/buy', body, POSTH)
    r = json.loads(b)
    want = cat.render(1946, [36656, item['price'], item['item'], 1])
    check('accepted -> TC receipt text 1946 with names', s == 200 and r['ok'] and r['message'] == want and '戰利水晶' in want and item['name'] in want, r)
    check('rules called with via web semantics (entry, piece, mail=False)', be.calls[-1] == (item['item'], 0, False))
    for reason, log, needs_item in (('not-enough-currency', 5282, False), ('already-unlocked', 1269, True), ('already-owned', 1268, True),
                                    ('held: hairstyle', 4523, False)):
        be.script = [dict(type='store-result', ctx=2, op='buy', accepted=False, reason=reason, log=log, balance=4000)]
        r = json.loads(req('POST', B + 'api/buy', body, POSTH)[2])
        check('refusal %s -> TC LogMessage %d text' % (reason, log), not r['ok'] and r['message'] == cat.render(log, [item['item']])
              and (item['name'] in r['message']) == needs_item, r)
    be.script = [dict(accepted=False, reason='bag-full', log=1780),
                 dict(accepted=True, mail=True, bought=[dict(item=item['item'], price=item['price'])], balance=3000)]
    r = json.loads(req('POST', B + 'api/buy', body, POSTH)[2])
    check('bag full -> retried to mailbox, receipt + mailbox note', r['ok'] and r['mailed'] and sw.NOTE_MAILED in r['message'] and be.calls[-1][2] is True)
    be.script = []
    s, h, b = req('POST', B + 'api/buy', body, POSTH)
    check('no answer -> 504 timeout text', s == 504 and json.loads(b)['message'] == sw.NOTE_TIMEOUT)
    be.on = False
    s, h, b = req('POST', B + 'api/buy', body, POSTH)
    check('offline -> 409, nothing sent', s == 409 and json.loads(b)['reason'] == 'offline')
    st = json.loads(req('GET', B + 'api/state')[2])
    check('offline state: browse only', st['online'] is False and st['owned'] == [])
    be.on = True
    sets = [x for x in d['sets'] if x['pieces']]
    be.script = [dict(accepted=True, bought=[dict(item=p, price=1) for p in sets[0]['pieces']], balance=1)]
    r = json.loads(req('POST', B + 'api/buy', {'entry': sets[0]['set'], 'confirm': True}, POSTH)[2])
    check('set purchase passes the set id to the rules and lists every piece', r['ok'] and be.calls[-1][0] == sets[0]['set']
          and r['message'].count('\n') == len(sets[0]['pieces']) - 1)
    s, h, b = req('GET', B + '?from=19')
    check('WebURL row hit recorded', 'from=19' in web.hits)
finally:
    web.stop()
try:
    socket.create_connection(('127.0.0.1', P), timeout=1).close()
    closed = False
except OSError:
    closed = True
check('listener closed after the test', closed)

# BridgeBackend + notify_result with a fake bridge (no sockets)
class Mirror:
    slots = {(0, 0): {'item': 36656, 'qty': 777}, (0, 1): {'item': 5, 'qty': 1}}


class FakeLink:
    def __init__(self): self.sent = []
    def send(self, **m):
        self.sent.append(m)
        threading.Timer(0.05, lambda: sw.notify_result(dict(m, type='store-result', accepted=True, bought=[]))).start()


class Alloc:
    n = 100
    def next(self):
        Alloc.n += 1; return Alloc.n


class FakeBridge:
    def __init__(self):
        self.link = FakeLink(); self.inv_alloc = Alloc(); self.inv_mirror = Mirror(); self.in_world = True; self.store_state = {'mailbox': [1, 2]}


fb = FakeBridge()
bb = sw.BridgeBackend(fb)
st = bb.state()
check('BridgeBackend state: balance from the inventory mirror, mailbox count', st['balance'] == 777 and st['mailbox'] == 2 and 5 in st['inventory'])
m = bb.buy(1234, 0, False, timeout=2)
check('BridgeBackend buy: store-op via web, result matched by ctx', m and m['accepted'] and fb.link.sent[-1]['via'] == 'web'
      and fb.link.sent[-1]['ctx'] == m['ctx'] and not sw._RESULTS)
check('notify_result for an unknown ctx is not consumed', sw.notify_result({'ctx': -5}) is False)

# loopback guard and chat fallback
opened = []
check('open_in_browser opens our loopback URL', sw.open_in_browser('http://127.0.0.1:%d/s/x/' % P, opened.append) and opened)
for bad in ('https://www.ffxiv.com.tw/link/Store', 'http://localhost:1/', 'http://127.0.0.1.evil.com/', 'file:///C:/x', 'http://127.0.0.1:54996/',
            'http://user@127.0.0.1:1/', 'javascript:alert(1)'):
    try:
        sw.open_in_browser(bad, opened.append); ok = False
    except ValueError:
        ok = True
    check('open_in_browser refuses %s' % bad, ok)
with tempfile.TemporaryDirectory() as td:
    inf = sw.new_session(17480, Path(td) / 'i.json')
    check('session: random token, readable, reserved ports refused', sw.read_session(Path(td) / 'i.json') == inf and len(inf['token']) >= 24)
    try:
        sw.new_session(54996, Path(td) / 'j.json'); ok = False
    except ValueError:
        ok = True
    check('session refuses port 54996', ok)
check('switch default OFF', not sw.enabled('OF_STORE_WEB', {}))

# WebURL page
fp, page = sw.weburl_page(info)
src = (exdio.EXD / 'WebURL_0_tc.exd').read_bytes()
exh = exdio.Exh('WebURL')
a = {r[0]: r for r in exdio.parse_exd(src)}
g = {r[0]: r for r in exdio.parse_exd(page)}
check('WebURL fingerprint = TC page head', fp == src[:0x28])
check('WebURL: same row ids', list(a) == list(g))
urls = {k: exdio.read_col(exh, g[k][4], 0) for k in g}
olds = {k: exdio.read_col(exh, a[k][4], 0) for k in a}
check('WebURL: every row >= 1 now our loopback URL (+from=row), row 0 unchanged',
      all((urls[k] == sw.store_url(info, k)) if k else (g[k][3:] == a[k][3:]) for k in g))
check('WebURL: the 7 TC-empty rows (28-30, 32-34) are filled too (the entry behind 官方網站 is not yet identified)',
      sorted(k for k in a if k and not olds[k]) == [28, 29, 30, 32, 33, 34])
check('WebURL: no official URL left', not any('ffxiv' in u for u in urls.values()) and all(sw.is_loopback_url(u) for u in urls.values() if u))
check('WebURL row 19 was the official store link', olds[19].endswith('/link/Store'))
check('WebURL page padding follows TC', all(len(r[4]) % 4 == 2 for r in g.values()))
print('%d failed' % len(FAILS) if FAILS else 'ALL PASS')
sys.exit(1 if FAILS else 0)
