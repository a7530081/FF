"""商城 web front (改編): a loopback-only HTTP store page next to the in-game InclusionShop page. Same rules, same catalogue.

- Runs inside the Python protocol front (zone_c.py process). The front already holds the rules link (store-op / store-result) and the client
  connection, so a web purchase is the same `store-op` as an in-game one. Its `store-result` goes through the bridge's normal r_store_result,
  so the player gets the normal in-game packets (835 inventory, 1946 receipt). No new rules code.
- Binds 127.0.0.1 only. Every URL carries a random per-session token (/s/<token>/...). The Host header must be 127.0.0.1:<port>.
  Purchases are POST-only and need: Origin http://127.0.0.1:<port>, JSON body, an X-Store-Token header and "confirm": true.
- Static files are limited to store-web-src/ and store-web/. A missing default data.json uses the local rules catalogue
  projected in memory, without icons or source metadata. Malformed files still fail.
- No external requests: the page loads nothing but these files (Content-Security-Policy default-src 'self').
- Entry from the game: the TC WebURL sheet rows are replaced in memory with our loopback URL (weburl_page + the page cave), so the client's own
  web-link entries ShellExecute our page (HOOKS.md 9). Chat fallback: `store web` makes the front open the same loopback URL with the OS
  browser. Any non-loopback URL is refused.
Switch: OF_STORE_WEB (default OFF).
"""
import json
import os
import re
import secrets
import socket
import struct
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
SRC_DIR = HERE / 'store-web-src'
DATA_DIR = HERE / 'store-web'
RULES_CATALOGUE = HERE.parents[1] / 'data' / 'original-client' / 'store' / 'catalogue.json'
INFO = HERE / 'logs' / 'store-web.json'
SWITCHES = ('OF_STORE_WEB',)
DEFAULT_PORT = 17480                 # never 17431 / 54994-54996 (other servers); env OF_STORE_WEB_PORT overrides
FORBIDDEN_PORTS = {17431, 54994, 54995, 54996}
CURRENCY = 36656
SET_ID_BASE = 1000000
STATIC = {'index.html': 'text/html; charset=utf-8', 'app.js': 'text/javascript; charset=utf-8', 'style.css': 'text/css; charset=utf-8'}
ICON = re.compile(r'^icons/(\d{6})\.png$')
MAX_BODY = 4096
TIMEOUT = 10.0
WEBURL_STORE_ROWS = (19,)            # SHEET WebURL 19 = https://www.ffxiv.com.tw/link/Store (the FittingRoomStore button, MS 0xdd6b8b)
NOTE_OFFLINE = '角色不在線上，無法購買。'          # 新製
NOTE_MAILED = '道具已寄送到信箱。'                 # 新製
NOTE_BUSY = '正在處理上一筆購買。'                 # 新製
NOTE_TIMEOUT = '伺服器沒有回應，請稍後再試。'      # 新製


def enabled(name, env=None):
    if name not in SWITCHES:
        raise KeyError(name)
    return (os.environ if env is None else env).get(name, '0') == '1'


def is_loopback_url(url):
    try:
        u = urlsplit(url)
    except ValueError:
        return False
    return u.scheme == 'http' and u.hostname == '127.0.0.1' and u.username is None and u.port not in FORBIDDEN_PORTS


def open_in_browser(url, opener=None):
    """Chat fallback: ask the OS to open OUR loopback page (ShellExecute 'open', as the client itself does). Refuses anything else."""
    if not is_loopback_url(url):
        raise ValueError('refusing non-loopback url')
    if opener is None:
        opener = os.startfile          # Windows ShellExecute; no browser automation, no input
    opener(url)
    return url


# ---------------------------------------------------------------- session info (launcher <-> front)
def new_session(port=None, path=INFO):
    port = int(port or os.environ.get('OF_STORE_WEB_PORT') or DEFAULT_PORT)
    if port in FORBIDDEN_PORTS:
        raise ValueError('port %d is reserved' % port)
    info = dict(port=port, token=secrets.token_urlsafe(24), created=time.time())
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(info), encoding='utf-8')
    return info


def read_session(path=INFO):
    try:
        info = json.loads(Path(path).read_text(encoding='utf-8'))
        return info if re.fullmatch(r'[A-Za-z0-9_-]{16,64}', info.get('token', '')) and int(info.get('port', 0)) > 0 else None
    except (OSError, ValueError):
        return None


OVERLAY_PING = HERE / 'overlay-ping' / 'overlay-ping.exe'      # tools/store/build_overlay_ping.py output (OF_STORE_OVERLAY)


def overlay_on(env=None):
    return (os.environ if env is None else env).get('OF_STORE_OVERLAY', '0') == '1'


def note_game_pid(pid, path=INFO):
    """Launcher: add the game's pid to this launch's session file, so the front can find the game window (read-only) for the overlay."""
    info = json.loads(Path(path).read_text(encoding='utf-8'))
    info['pid'] = int(pid)
    Path(path).write_text(json.dumps(info), encoding='utf-8')


def session_pid(path=INFO):
    try:
        return int(json.loads(Path(path).read_text(encoding='utf-8')).get('pid') or 0)
    except (OSError, ValueError, TypeError):
        return 0


FALLBACK = ('fallback-browser', 'no-game-window', 'edge-start-failed', 'no-edge-window')


def open_store(srv, opener=None):
    """Chat `store web` and the ping helper: the overlay when OF_STORE_OVERLAY=1 (toggle), else / on any overlay failure our page in the
    default browser."""
    if overlay_on() and srv.overlay_action is not None:
        r = srv.overlay_action('toggle', None)
        return 'overlay ' + str(r)
    return 'opened ' + (open_in_browser(srv.url()) if opener is None else open_in_browser(srv.url(), opener))


def store_url(info, row=None):
    return 'http://127.0.0.1:%d/s/%s/%s' % (info['port'], info['token'], '' if row is None else '?from=%d' % row)


# ---------------------------------------------------------------- WebURL page (in-memory sheet override)
def overlay_ping_target(exe):
    """OF_STORE_OVERLAY: the WebURL string becomes the absolute path of OUR overlay-ping.exe (built from source in this repo). The client's
    ShellExecuteA(0, "open", <string>, 0, 0, 5) then starts it instead of a browser; it POSTs {"action": "toggle"} to 127.0.0.1 and exits.
    ShellExecuteA takes an ANSI path and no arguments, so the path must be ASCII, absolute and an existing .exe."""
    p = Path(exe).resolve()
    s = str(p)
    if not (p.is_file() and p.suffix.lower() == '.exe' and s.isascii() and p.is_absolute()):
        raise ValueError('overlay ping target must be an existing ASCII absolute .exe path: %s' % s)
    return lambda rid: s


def weburl_page(info, exd_dir=None, target=None):
    """TC WebURL_0_tc.exd with every URL row except 0 (TC-empty ones included) set to by our loopback store URL (?from=<row> so the server log names the entry that was
    used). Returns (fingerprint 0x28, page bytes) for store_page_cave.block_bytes. Rows stay where they are; strings only."""
    sys.path.insert(0, str(HERE.parents[1] / 'tools' / 'store'))
    import exdio
    src = Path(exd_dir or exdio.EXD) / 'WebURL_0_tc.exd'
    raw = src.read_bytes()
    exh = exdio.Exh('WebURL', Path(exd_dir or exdio.EXD))
    rows = exdio.parse_exd(raw)
    ot, data = bytearray(), bytearray()
    base = 0x20 + 8 * len(rows)
    for rid, off, size, sub, body in rows:
        so = struct.unpack_from('>I', body, exh.cols[0][1])[0]
        if rid:   # every row but 0, TC-empty ones too: the row behind 官方網站 is not identified yet (MS: 0xde700 skips an empty string)
            if target is None:
                url = store_url(info, rid)
                assert is_loopback_url(url)
            else:
                url = target(rid)
                assert url.isascii() and url.lower().endswith('.exe')
            fixed = bytearray(body[:exh.dsz]); struct.pack_into('>I', fixed, exh.cols[0][1], 0)
            body = bytes(fixed) + url.encode('ascii') + b'\0'
            body += b'\0' * ((-(len(body) + 6)) % 4)
        ot += struct.pack('>II', rid, base + len(data))
        data += struct.pack('>IH', len(body), sub) + body
    hdr = bytearray(raw[:0x20]); struct.pack_into('>II', hdr, 8, len(ot), len(data))
    return raw[:0x28], bytes(hdr) + bytes(ot) + bytes(data)


# ---------------------------------------------------------------- data, messages, owned marks
def _local_catalogue(source):
    """Project the local rules catalogue into the web fields only. No art or source metadata is published."""
    if source['currency']['item'] != CURRENCY:
        raise ValueError('unexpected store currency')
    tabs = {'outfit-piece': ('outfit', '服裝'), 'mount': ('mount', '坐騎'), 'minion': ('minion', '寵物'),
            'emote': ('emote', '動作'), 'facewear': ('facewear', '面飾'), 'hairstyle': ('hairstyle', '髮型'),
            'orchestrion': ('orchestrion', '樂譜')}
    products, sets = {}, {}
    for row in source['items']:
        item, price, category = row['item'], row['price'], row['category']
        if (type(item) is not int or not 0 < item < SET_ID_BASE or item in products or not row['name']
                or type(price) is not int or price <= 0 or type(row['onSale']) is not bool):
            raise ValueError('invalid store item')
        unlock = row.get('unlock') or {}
        products[item] = dict(item=item, name=row['name'], tab=tabs[category][0], price=price, icon=0, onSale=row['onSale'],
                              unlock={k: unlock[k] for k in ('kind', 'order', 'row', 'args') if k in unlock} or None)
    if not products:
        raise ValueError('empty store catalogue')
    for row in source['sets']:
        key = row['set']
        if type(key) is not int or key < SET_ID_BASE or key in sets or not isinstance(row['name'], str):
            raise ValueError('invalid store set')
        # Same join as StoreCatalog.Resolve: only pieces that resolve to a catalogue product.
        pieces = [p['item'] for p in row['pieces'] if p['item'] in products]
        sets[key] = dict(set=key, name=row['name'].strip() or f'#{key}', pieces=pieces)
    present = {p['tab'] for p in products.values()}
    currency = source['currency']['name']
    # Local receipt labels only. The optional generated pack has its own log text and icons.
    logs = {'1946': [dict(kind='item', p=2), ' × ', dict(kind='number', p=3), '（', dict(kind='number', p=1), ' ', currency, '）'],
            '4523': ['目前無法購買此商品。'], '5282': [currency, '不足。'], '1780': ['背包空間不足。'],
            '1268': ['已持有此商品。'], '1269': ['已解鎖此商品。']}
    return dict(items=list(products.values()), sets=list(sets.values()), logText=logs, currencyName=currency, currencyIcon=0,
                tabs=[dict(key=k, name=n) for k, n in tabs.values() if k in present])


class Catalogue:
    def __init__(self, data_dir=DATA_DIR):
        path = Path(data_dir) / 'data.json'
        try:
            self.raw = path.read_bytes()
        except FileNotFoundError:
            # A broken pack or a missing explicitly supplied pack must stay visible to the operator.
            if Path(data_dir) != DATA_DIR:
                raise
            local = _local_catalogue(json.loads(RULES_CATALOGUE.read_bytes()))
            self.raw = json.dumps(local, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        d = json.loads(self.raw)
        self.d = d
        self.items = {i['item']: i for i in d['items']}
        self.sets = {s['set']: s for s in d['sets']}
        self.names = {i['item']: i['name'] for i in d['items']}
        self.names[CURRENCY] = d.get('currencyName') or '戰利水晶'

    def render(self, row, params):
        parts = self.d['logText'].get(str(row))
        if parts is None:
            return None
        out = []
        for p in parts:
            if isinstance(p, str):
                out.append(p)
            else:
                v = params[p['p']] if p['p'] < len(params) else 0
                out.append(self.names.get(int(v), str(v)) if p['kind'] == 'item' else str(v))
        return ''.join(out)


LIST_KEY = {'minion': 'minions', 'orchestrion': 'orchestrion', 'facewear': 'glassesStyles', 'unlock-link': 'unlockLinks', 'mount': 'mountOrders'}


def owned_items(cat, store_state, inventory_items):
    """Display only (the rules decide): unlock items by the same keys the bridge keeps (_store_unlocked); outfits by any copy held."""
    st = store_state or {}
    have = set(inventory_items or ()) | set(st.get('mailbox') or ()) | set(st.get('inDelivery') or ())
    out = []
    for it, i in cat.items.items():
        # Unused unlock items count, as do purchases awaiting delivery or collection.
        if it in have:
            out.append(it)
            continue
        u = i.get('unlock')
        if u and u.get('kind') in LIST_KEY:
            val = (u.get('args') or [0])[0] if u['kind'] == 'facewear' else u.get('order') if u['kind'] == 'mount' else u.get('row')
            if val is not None and val in (st.get(LIST_KEY[u['kind']]) or []):
                out.append(it)
    return sorted(out)


# ---------------------------------------------------------------- backend: the running bridge
_RESULTS = {}
_RES_LOCK = threading.Lock()


def notify_result(m):
    """bridge r_store_result calls this first (non-consuming): wakes a waiting web purchase with the same ctx."""
    with _RES_LOCK:
        w = _RESULTS.get(m.get('ctx'))
    if w is not None:
        w['msg'] = m
        w['ev'].set()
        return True
    return False


class BridgeBackend:
    """Adapter over a BridgeConn (duck-typed: link, inv_alloc, store_state, inv_mirror, in_world)."""

    def __init__(self, bridge):
        self.b = bridge

    def online(self):
        b = self.b
        return b is not None and getattr(b, 'link', None) is not None and bool(getattr(b, 'in_world', False))

    def state(self):
        b = self.b
        st = dict(b.__dict__.get('store_state') or {})
        inv = [int(s.get('item', 0)) for s in (b.inv_mirror.slots.values() if getattr(b, 'inv_mirror', None) else [])]
        bal = sum(int(s.get('qty', 0)) for s in (b.inv_mirror.slots.values() if getattr(b, 'inv_mirror', None) else [])
                  if int(s.get('item', 0)) == CURRENCY) if getattr(b, 'inv_mirror', None) else st.get('balance')
        return dict(store=st, inventory=inv, balance=bal, mailbox=len(st.get('mailbox') or []) + len(st.get('inDelivery') or []))

    def buy(self, entry, piece, mail, timeout=TIMEOUT, *, expected_total=None, expected_items=None):
        ctx = self.b.inv_alloc.next()
        w = dict(ev=threading.Event(), msg=None)
        with _RES_LOCK:
            _RESULTS[ctx] = w
        try:
            msg = dict(type='store-op', ctx=ctx, op='buy', entry=int(entry), piece=int(piece), via='web', mail=bool(mail))
            if expected_total is not None:
                msg['expectedTotal'] = expected_total
            if expected_items is not None:
                msg['expectedItems'] = expected_items
            self.b.link.send(**msg)
            if not w['ev'].wait(timeout):
                return None
            return w['msg']
        finally:
            with _RES_LOCK:
                _RESULTS.pop(ctx, None)


# ---------------------------------------------------------------- HTTP server
class StoreWeb:
    def __init__(self, backend_provider, info, data_dir=DATA_DIR, src_dir=SRC_DIR, mail_fallback=None, log=print):
        self.backend_provider = backend_provider      # () -> backend | None (the bridge that is currently in the world)
        self.info = info
        self.port = int(info['port'])
        self.token = info['token']
        self.data_dir = Path(data_dir)
        self.src_dir = Path(src_dir)
        self.cat = Catalogue(data_dir)
        self.mail_fallback = (lambda: os.environ.get('OF_STORE_MAIL', '0') == '1') if mail_fallback is None else mail_fallback
        self.log = log
        self.buy_lock = threading.Lock()
        self.httpd = None
        self.thread = None
        self.hits = []
        self.overlay_action = None                    # (action, row) -> str; set by the front when OF_STORE_OVERLAY=1

    def start(self):
        if self.port in FORBIDDEN_PORTS:
            raise ValueError('port %d is reserved' % self.port)
        web = self

        class H(Handler):
            store = web
        self.httpd = ThreadingHTTPServer(('127.0.0.1', self.port), H)
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        self.info = dict(self.info, port=self.port)
        self.thread = threading.Thread(target=self.httpd.serve_forever, name='store-web', daemon=True)
        self.thread.start()
        self.log('STORE web on %s' % store_url(self.info))
        return self

    def stop(self):
        if self.httpd:
            self.httpd.shutdown(); self.httpd.server_close(); self.httpd = None

    def url(self, row=None):
        return store_url(self.info, row)

    # -- API
    def api_state(self):
        be = self.backend_provider()
        if be is None or not be.online():
            return dict(online=False, balance=None, owned=[], mailbox=0, mail=self.mail_fallback())
        s = be.state()
        return dict(online=True, balance=s['balance'], owned=owned_items(self.cat, s['store'], s['inventory']), mailbox=s['mailbox'],
                    mail=self.mail_fallback(), cannotEquip=(s['store'] or {}).get('cannotEquip') or [])

    def api_buy(self, body):
        if body.get('confirm') is not True:
            return 400, dict(ok=False, message='confirm required')
        # Older local callers can send decimal IDs as strings. Do not coerce booleans or fractional values into IDs.
        def number(value):
            return int(value) if isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 10 else value
        entry, piece = number(body.get('entry')), number(body.get('piece', 0))
        if type(entry) is not int or type(piece) is not int or not 0 <= piece < SET_ID_BASE:
            return 400, dict(ok=False, reason='bad-entry', message='商品編號無效。')
        quote = {}
        if 'expectedTotal' in body:
            total = body['expectedTotal']
            if type(total) is not int or not 0 < total <= 2147483647:
                return 400, dict(ok=False, reason='bad-quote', message='確認金額無效。')
            quote['expected_total'] = total
        if 'expectedItems' in body:
            parts = body['expectedItems']
            if (not quote or not isinstance(parts, list) or not parts
                    or any(type(p) is not int or not 0 < p < SET_ID_BASE for p in parts)):
                return 400, dict(ok=False, reason='bad-quote', message='確認品項無效。')
            quote['expected_items'] = parts
        if entry not in self.cat.items and entry not in self.cat.sets:
            return 200, dict(ok=False, reason='not-for-sale', message=self.cat.render(4523, []))
        be = self.backend_provider()
        if be is None or not be.online():
            return 409, dict(ok=False, reason='offline', message=NOTE_OFFLINE)
        if not self.buy_lock.acquire(blocking=False):
            return 429, dict(ok=False, reason='busy', message=NOTE_BUSY)
        try:
            m = be.buy(entry, piece, False, **quote)
            if m is not None and not m.get('accepted') and m.get('reason') == 'bag-full' and self.mail_fallback():
                m = be.buy(entry, piece, True, **quote)
        finally:
            self.buy_lock.release()
        if m is None:
            return 504, dict(ok=False, reason='timeout', message=NOTE_TIMEOUT)
        return 200, self.result_message(m, entry)

    def result_message(self, m, entry):
        if m.get('accepted'):
            lines = [self.cat.render(1946, [CURRENCY, int(b.get('price', 0)), int(b['item']), int(b.get('qty') or 1)]) for b in m.get('bought') or []]
            # The host sends "mailed". Older replay fixtures used "mail".
            mailed = bool(m.get('mailed', m.get('mail')))
            if mailed:
                lines.append(NOTE_MAILED)
            return dict(ok=True, message='\n'.join(lines), bought=[int(b['item']) for b in m.get('bought') or []], balance=m.get('balance'),
                        mailed=mailed)
        row = int(m.get('log') or 0)
        item = entry if entry in self.cat.items else 0
        msg = self.cat.render(row, [item]) if row else None
        if m.get('reason') == 'quote-changed':
            msg = '商品或價格已變更，請重新確認。'
        return dict(ok=False, reason=m.get('reason'), log=row, message=msg or self.cat.render(4523, []), balance=m.get('balance'))


class Handler(BaseHTTPRequestHandler):
    store = None
    server_version = 'store'
    sys_version = ''

    def log_message(self, fmt, *args):           # keep the front log clean; hits are recorded instead
        pass

    def _send(self, code, body, ctype='application/json; charset=utf-8'):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; "
                         "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.end_headers()
        if self.command != 'HEAD':
            try:
                self.wfile.write(body)
            except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
                pass                              # the page/window was closed while a request was in flight

    def _route(self):
        st = self.store
        if self.headers.get('Host') != '127.0.0.1:%d' % st.port:
            return None, 'host'
        path = urlsplit(self.path).path
        pre = '/s/%s/' % st.token
        if not path.startswith(pre):
            return None, 'token'
        return path[len(pre):], None

    def do_GET(self):
        rest, err = self._route()
        if err:
            return self._send(403 if err == 'host' else 404, dict(ok=False))
        st = self.store
        q = urlsplit(self.path).query
        if q.startswith('from='):
            st.hits.append(q)                     # which WebURL row the client opened (measurement W2)
            st.log('STORE web opened from WebURL row %s' % q[5:])
        if rest in ('', 'index.html'):
            return self._file(st.src_dir / 'index.html', STATIC['index.html'])
        if rest.startswith('static/') and rest[7:] in STATIC:
            return self._file(st.src_dir / rest[7:], STATIC[rest[7:]])
        if rest == 'data.json':
            return self._send(200, st.cat.raw)
        m = ICON.match(rest)
        if m:
            return self._file(st.data_dir / 'icons' / (m.group(1) + '.png'), 'image/png')
        if rest == 'api/state':
            return self._send(200, st.api_state())
        if rest == 'api/buy':
            return self._send(405, dict(ok=False, message='POST only'))
        return self._send(404, dict(ok=False))

    def do_POST(self):
        rest, err = self._route()
        if err:
            return self._send(403 if err == 'host' else 404, dict(ok=False))
        st = self.store
        if rest == 'api/overlay':
            return self._overlay()
        if rest != 'api/buy':
            return self._send(404, dict(ok=False))
        if self.headers.get('Origin') != 'http://127.0.0.1:%d' % st.port:
            return self._send(403, dict(ok=False, message='origin'))
        if self.headers.get('Sec-Fetch-Site') not in (None, 'same-origin'):
            return self._send(403, dict(ok=False, message='site'))
        if self.headers.get('X-Store-Token') != st.token:
            return self._send(403, dict(ok=False, message='token'))
        if not (self.headers.get('Content-Type') or '').startswith('application/json'):
            return self._send(415, dict(ok=False))
        n = int(self.headers.get('Content-Length') or 0)
        if n <= 0 or n > MAX_BODY:
            return self._send(413, dict(ok=False))
        try:
            body = json.loads(self.rfile.read(n))
            assert isinstance(body, dict)
        except (ValueError, AssertionError):
            return self._send(400, dict(ok=False))
        code, out = st.api_buy(body)
        st.log('STORE web buy %s -> %s' % (body.get('entry'), out.get('reason') or 'ok'))
        return self._send(code, out)

    def _overlay(self):
        """POST api/overlay {"action": "toggle"|"open"|"close"} (OF_STORE_OVERLAY). Two accepted callers, both need X-Store-Token:
        - the overlay page itself: same Origin, Sec-Fetch-Site same-origin (Esc / close button);
        - the overlay-ping helper started by the client's WebURL (ShellExecute): no Origin and no Sec-Fetch-* headers at all, which a
          browser never produces for a cross-site POST."""
        st = self.store
        origin, site = self.headers.get('Origin'), self.headers.get('Sec-Fetch-Site')
        same = origin == 'http://127.0.0.1:%d' % st.port and site in (None, 'same-origin')
        tool = origin is None and site is None and self.headers.get('Sec-Fetch-Mode') is None
        if not (same or tool):
            return self._send(403, dict(ok=False, message='origin'))
        if self.headers.get('X-Store-Token') != st.token:
            return self._send(403, dict(ok=False, message='token'))
        if not (self.headers.get('Content-Type') or '').startswith('application/json'):
            return self._send(415, dict(ok=False))
        n = int(self.headers.get('Content-Length') or 0)
        if n <= 0 or n > MAX_BODY:
            return self._send(413, dict(ok=False))
        try:
            body = json.loads(self.rfile.read(n))
            action = body.get('action')
            assert action in ('toggle', 'open', 'close')
        except (ValueError, AssertionError, AttributeError):
            return self._send(400, dict(ok=False))
        if st.overlay_action is None:
            return self._send(409, dict(ok=False, reason='overlay-off'))
        row = body.get('from')
        r = st.overlay_action(action, int(row) if isinstance(row, int) else None)
        st.log('STORE overlay %s -> %s' % (action, r))
        return self._send(200, dict(ok=True, result=r))

    def do_HEAD(self):
        return self.do_GET()

    def _other(self):
        self._send(405, dict(ok=False))
    do_PUT = do_DELETE = do_PATCH = do_OPTIONS = _other

    def _file(self, p, ctype):
        p = Path(p)
        root = (self.store.src_dir if p.parent == self.store.src_dir else self.store.data_dir / 'icons').resolve()
        rp = p.resolve()
        if rp.parent != root or not rp.is_file():
            return self._send(404, dict(ok=False))
        return self._send(200, rp.read_bytes(), ctype)


# ---------------------------------------------------------------- front glue
_SERVER = None


def ensure_started(backend_provider, log=print):
    """Start once per front process (OF_STORE_WEB=1). Uses the launcher's session file when present, else makes one."""
    global _SERVER
    if _SERVER is None:
        info = read_session() or new_session()
        _SERVER = StoreWeb(backend_provider, info, log=log).start()
        if overlay_on():                      # HOOKS.md 10 (DELTA 2026-12-08d): the in-game overlay mode, default OFF
            import store_overlay
            store_overlay.install(_SERVER, log=log)
    return _SERVER


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close()
    return p


CURRENT = None


def attach(bridge, log=print):
    """The bridge in the world calls this (OF_STORE_WEB=1): purchases go to the current bridge; the server starts once per process."""
    global CURRENT
    CURRENT = bridge
    if not bridge.__dict__.get('_store_web_wrapped'):
        # Refresh the inventory/ownership mirror before waking a waiting buyer. The bridge dispatches rules
        # messages through getattr(self, 'r_' + type), so an instance attribute wraps it without another edit inside r_store_result.
        orig = bridge.r_store_result

        def r_store_result(m, _orig=orig):
            try:
                return _orig(m)
            finally:
                notify_result(m)
        bridge.r_store_result = r_store_result
        bridge._store_web_wrapped = True
    return ensure_started(lambda: BridgeBackend(CURRENT) if CURRENT is not None else None, log)
