"""E27 replay-real-host lane: harness that drives the REAL .NET rules host (Reimagined.OriginalFront.Bridge) from the live-replay scenarios.
Plan: work/e26/plan/replay-real-host.md. Status, evidence and open items: work/e27/lanes/replay-real-host/STATUS.md.
Engineering check only: a passing replay shows that this tree's Python front (event_flow) and this tree's rules host agree with each other and
with the bytes the front logged in the live session. It never shows how the client behaves.

Two transports, both inert unless an environment variable names a DLL (nothing here ever builds, and nothing starts by default):
  * StdioHost (default, FFXIV_REPLAYHOST_DLL = tests/Reimagined.ReplayHost build): the Bridge runs in-process in a child that speaks newline JSON
    on stdin/stdout. No socket, no listener, no port. Ticks are driven by the harness ({"type":"replay-tick"}), so a replay is deterministic.
  * SocketHost (plan option A, FFXIV_ORIGINALFRONT_DLL + REPLAY_TRANSPORT=socket + REPLAY_SOCKET_UNTESTED=1): the unchanged host process on an ephemeral 127.0.0.1 port with
    the plan's guards (reserved ports, identity check on "FRONT connected", --seconds orphan cap). NOT run by the lane that wrote it (STATUS.md).
    E27 FINAL fence: it opens a loopback listener, so it also needs REPLAY_SOCKET_UNTESTED=1 (an explicit acknowledgement that this code has
    never been executed) and must never be used while a live session holds the reserved ports.
Save state: always a fresh tempfile.mkdtemp(prefix='of-replay-') outside <root>/state, removed afterwards (REPLAY_KEEP=1 keeps it).
Host output is read as BYTES and decoded with errors='replace' (the host console code page is OPEN; plan s1 'Encoding')."""
import atexit
import json
import os
import queue
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
# bridge_front.py connect() list + Program.cs Args (17431/54994/54995 refused) + the owner's 17480 listener
RESERVED = frozenset({54992, 54993, 54994, 54995, 54996, 17431, 17480})
RESULT_TYPES = ('quest-result', 'aetheryte-result', 'shop-result')
STALE_PROJECTS = ('Reimagined.OriginalFront', 'Reimagined.Runs', 'Reimagined.Server', 'Reimagined.Combat', 'Reimagined.Domain', 'Reimagined.Geometry')


class HarnessError(RuntimeError):
    """the harness itself failed (no answer, host died, wrong listener): reported as 'harness:' FAIL, never as a rules finding"""


# ---------------------------------------------------------------------------------------------------------------- pure helpers (unit-tested)
def project_root():
    """the project root the HOST reads (config/, data/, state/conversion-cache); REPLAY_PROJECT_ROOT overrides it (read-only use)"""
    return os.path.normpath(os.environ.get('REPLAY_PROJECT_ROOT') or ROOT)


def under(path, parent):
    p, q = os.path.normcase(os.path.abspath(path)), os.path.normcase(os.path.abspath(parent))
    return p == q or p.startswith(q.rstrip('\\/') + os.sep)


def state_dir_ok(path, root):
    """a replay save must never be (inside) the owner's state folder"""
    return not under(path, os.path.join(root, 'state'))


def pick_port(bind=None, tries=50):
    """an ephemeral 127.0.0.1 port that is not reserved (plan s2 guard 1); bind(127.0.0.1, 0) -> read -> close (race window: guards 2-3)"""
    for _ in range(tries):
        if bind is not None:
            port = bind()
        else:
            s = socket.socket()
            try:
                s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]
            finally:
                s.close()
        if port not in RESERVED:
            return port
    raise HarnessError('no free non-reserved port in %d tries' % tries)


def switch_tokens(line):
    """'QUEST switches: A=1 B=- ...' -> {'A': '1', 'B': '-'}; None when the line is not a switch line"""
    if not line.startswith('QUEST switches:'):
        return None
    out = {}
    for tok in line[len('QUEST switches:'):].split():
        if '=' in tok:
            k, v = tok.split('=', 1); out[k] = v
    return out


def switch_tokens_ok(lines, live):
    """plan s3 check: the live values are set exactly, every other token is '-' (a new name added later still passes; a leaked shell switch fails)"""
    toks = next((t for t in (switch_tokens(x) for x in lines) if t is not None), None)
    if toks is None:
        return False, 'no QUEST switches line'
    bad = {k: v for k, v in toks.items() if (live.get(k, '-') != v)}
    missing = [k for k in live if k not in toks]
    return (not bad and not missing), dict(bad=bad, missing=missing, tokens=toks)


def child_env(host_env, base=None, root=None):
    """plan s3: the child environment is os.environ minus every OF_* key, plus the host switches only"""
    base = dict(os.environ if base is None else base)
    env = {k: v for k, v in base.items() if not k.startswith('OF_')}
    env.update(host_env)
    env["DOTNET_ADD_GLOBAL_TOOLS_TO_PATH"] = "false"
    env['DOTNET_CLI_HOME'] = os.path.join(root or project_root(), 'work', 'engine_route', 'dotnet-home')
    env.setdefault('DOTNET_CLI_TELEMETRY_OPTOUT', '1'); env.setdefault('DOTNET_NOLOGO', '1')
    return env


def newest_source(root):
    best = 0.0
    for proj in STALE_PROJECTS:
        for d, _, files in os.walk(os.path.join(root, 'src', proj)):
            if os.sep + 'bin' in d or os.sep + 'obj' in d:
                continue
            for f in files:
                if f.endswith('.cs'):
                    best = max(best, os.path.getmtime(os.path.join(d, f)))
    return best


def find_host(env=None, root=None):
    """(transport, dll, None) or (None, None, why). Nothing is ever chosen without an explicit variable (run-suites.sh runs every test_*.py)."""
    env = os.environ if env is None else env
    root = root or project_root()
    if env.get('REPLAY_TRANSPORT', 'stdio') == 'socket':
        dll, transport = env.get('FFXIV_ORIGINALFRONT_DLL'), 'socket'
        if not dll:
            return None, None, 'REPLAY_TRANSPORT=socket but FFXIV_ORIGINALFRONT_DLL is not set'
        if env.get('REPLAY_SOCKET_UNTESTED') != '1':
            return None, None, 'REPLAY_TRANSPORT=socket is fenced: the socket transport has never been run (set REPLAY_SOCKET_UNTESTED=1 to acknowledge)'
    else:
        dll, transport = env.get('FFXIV_REPLAYHOST_DLL'), 'stdio'
        if not dll:
            return None, None, 'FFXIV_REPLAYHOST_DLL is not set (build tests/Reimagined.ReplayHost and name its DLL)'
    if not os.path.isfile(dll):
        return None, None, 'no DLL at %s' % dll
    if env.get('REPLAY_ALLOW_STALE') != '1' and os.path.getmtime(dll) < newest_source(root):
        return None, None, 'DLL %s is older than the newest src/*.cs (REPLAY_ALLOW_STALE=1 to run anyway)' % dll
    return transport, dll, None


def dotnet_exe(root=None):
    root = root or project_root()
    for name in ('dotnet.exe', 'dotnet'):
        p = os.path.join(root, 'work', 'engine_route', 'dotnet', name)
        if os.path.isfile(p):
            return p
    return 'dotnet'


# ---------------------------------------------------------------------------------------------------------------- hosts
class _HostBase:
    def __init__(self, dll, env, territory=130, extra=(), root=None):
        self.dll, self.env, self.territory, self.extra = dll, dict(env), territory, list(extra)
        self.root = root or project_root()
        self.p = None; self.state = None; self.err = bytearray(); self.transcript = []; self.seq = 0
        self._lock = threading.Lock()

    @property
    def ascii_lines(self):
        """host diagnostics (stderr / stdout of the socket host) as text lines; non-ASCII replaced (encoding OPEN)"""
        with self._lock:
            return bytes(self.err).decode('utf-8', errors='replace').splitlines()

    def _drain(self, stream):
        try:
            for chunk in iter(lambda: stream.read1(65536) if hasattr(stream, 'read1') else stream.read(4096), b''):
                with self._lock:
                    self.err += chunk
        except (OSError, ValueError):
            pass

    def _mkstate(self):
        self.state = tempfile.mkdtemp(prefix='of-replay-')
        if not state_dir_ok(self.state, self.root):
            raise HarnessError('refused: temp state %s lies under %s/state' % (self.state, self.root))

    def _log(self, direction, m):
        self.transcript.append(dict(dir=direction, t=round(time.monotonic(), 4), m=m))

    def stop(self):
        p, self.p = self.p, None
        if p is not None and p.poll() is None:
            try:
                self._bye()
            except Exception:
                pass
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.terminate()
                try:
                    p.wait(10)
                except subprocess.TimeoutExpired:
                    p.kill(); p.wait(10)
        if self.state:
            try:
                with open(os.path.join(self.state, 'host.out'), 'wb') as f:
                    f.write(bytes(self.err))
                with open(os.path.join(self.state, 'transcript.jsonl'), 'w', encoding='utf-8') as f:
                    for row in self.transcript:
                        f.write(json.dumps(row, ensure_ascii=False) + '\n')
            except OSError:
                pass
            if os.environ.get('REPLAY_KEEP') == '1':
                print('KEPT replay state %s' % self.state)
            else:
                shutil.rmtree(self.state, ignore_errors=True)
            self.state = None

    def __enter__(self):
        atexit.register(self.stop)
        try:
            self.start()
        except BaseException:
            self.stop()          # a failed start leaves no child and no temp save behind
            raise
        return self

    def __exit__(self, *exc):
        self.stop()


class StdioHost(_HostBase):
    """tests/Reimagined.ReplayHost: request() returns exactly the Drain() lines of that input (terminated by replay-done)."""
    transport = 'stdio'

    def start(self, timeout=240):
        self._mkstate()
        cmd = [dotnet_exe(self.root), self.dll, '--project-root', self.root, '--state', self.state, '--territory', str(self.territory)] + self.extra
        self.p = subprocess.Popen(cmd, env=child_env(self.env, root=self.root), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.q = queue.Queue()
        threading.Thread(target=self._drain, args=(self.p.stderr,), daemon=True, name='replay-stderr').start()
        threading.Thread(target=self._reader, daemon=True, name='replay-stdout').start()
        m = self._next(timeout)
        if m.get('type') != 'replay-ready':
            raise HarnessError('replay host did not start: %r; stderr tail %r' % (m, self.ascii_lines[-5:]))
        self.pid = m.get('pid')

    def _reader(self):
        for raw in iter(self.p.stdout.readline, b''):
            line = raw.decode('utf-8', errors='replace').strip()
            if line:
                try:
                    self.q.put(json.loads(line))
                except ValueError:
                    self.q.put(dict(type='replay-garbage', line=line))
        self.q.put(None)

    def _next(self, timeout):
        try:
            m = self.q.get(timeout=timeout)
        except queue.Empty:
            raise HarnessError('host sent nothing within %ss' % timeout)
        if m is None:
            raise HarnessError('host exited (rc %s); stderr tail %r' % (self.p.poll(), self.ascii_lines[-5:]))
        return m

    def _write(self, m):
        self._log('front>host', m)
        try:
            self.p.stdin.write((json.dumps(m, ensure_ascii=False) + '\n').encode('utf-8')); self.p.stdin.flush()
        except OSError as e:
            raise HarnessError('host stdin closed: %r' % (e,))

    def request(self, m, expect=None, timeout=30):
        self._write(m)
        out = []
        while True:
            r = self._next(timeout)
            if r.get('type') == 'replay-done':
                return out
            self._log('host>front', r)
            out.append(r)

    def tick(self, n):
        return self.request(dict(type='replay-tick', n=int(n)))

    def _bye(self):
        self._write(dict(type='bye')); self.p.stdin.close()


class SocketHost(_HostBase):
    """Plan option A: the unchanged Reimagined.OriginalFront process on an ephemeral loopback port (guards of plan s2). Not run by this lane."""
    transport = 'socket'

    def start(self, timeout=240):
        self._mkstate()
        for _attempt in range(3):
            self.port = pick_port()
            cmd = [dotnet_exe(self.root), self.dll, '--project-root', self.root, '--state', self.state, '--port', str(self.port),
                   '--territory', str(self.territory), '--seconds', '900'] + self.extra
            with self._lock:
                self.err = bytearray()
            self.p = subprocess.Popen(cmd, env=child_env(self.env, root=self.root), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            threading.Thread(target=self._drain, args=(self.p.stdout,), daemon=True, name='host-stdout').start()
            t0 = time.time()
            while time.time() - t0 < timeout and self.p.poll() is None and not any(x.startswith('READY port=') for x in self.ascii_lines):
                time.sleep(0.2)
            if self.p.poll() is None and self._connect():
                return
            self.stop_process()
        raise HarnessError('host did not start on 3 ports')

    def stop_process(self):
        p, self.p = self.p, None
        if p is not None and p.poll() is None:
            p.terminate()
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()

    def _connect(self, timeout=15):
        t0 = time.time()
        while time.time() - t0 < timeout and self.p.poll() is None:
            s = socket.socket()
            try:
                while True:
                    s.bind(('127.0.0.1', 0))
                    if s.getsockname()[1] not in RESERVED:
                        break
                    s.close(); s = socket.socket()
                s.settimeout(5); s.connect(('127.0.0.1', self.port)); s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except OSError:
                s.close(); time.sleep(0.3); continue
            mine = s.getsockname()[1]
            t1 = time.time()
            while time.time() - t1 < 5:           # guard 3: the host must report OUR source port
                if any(x.startswith('FRONT connected 127.0.0.1:%d' % mine) for x in self.ascii_lines):
                    self.s = s; self.q = queue.Queue(); self.s.settimeout(None)
                    threading.Thread(target=self._reader, daemon=True, name='rules-link').start()
                    return True
                time.sleep(0.1)
            s.close()
            raise HarnessError('connected to another listener on port %d (no FRONT connected line for %d)' % (self.port, mine))
        return False

    def _reader(self):
        buf = b''
        try:
            while True:
                chunk = self.s.recv(65536)
                if not chunk:
                    break
                buf += chunk
                while b'\n' in buf:
                    line, buf = buf.split(b'\n', 1)
                    if line.strip():
                        self.q.put(json.loads(line.decode('utf-8', errors='replace')))
        except OSError:
            pass
        self.q.put(None)

    def _write(self, m):
        self._log('front>host', m)
        self.s.sendall((json.dumps(m, ensure_ascii=False) + '\n').encode('utf-8'))

    def request(self, m, expect=None, timeout=10, settle=0.3):
        """no batch terminator on the socket: collect until expect(msgs) is true (then a settle window) or the timeout"""
        self._write(m)
        out, t0, done_at = [], time.time(), None
        while True:
            now = time.time()
            if done_at is not None and now - done_at >= settle:
                return out
            if done_at is None and now - t0 >= (timeout if expect else settle):
                if expect:
                    raise HarnessError('no expected answer within %ss to %s' % (timeout, m.get('type')))
                return out
            try:
                r = self.q.get(timeout=0.05)
            except queue.Empty:
                continue
            if r is None:
                raise HarnessError('host closed the link')
            self._log('host>front', r); out.append(r)
            if expect and done_at is None and expect(out):
                done_at = time.time()

    def tick(self, n):
        """real-time host: n ticks of 1/60 s pass by themselves"""
        return self._wait(n / 60.0)

    def _wait(self, seconds):
        out, t0 = [], time.time()
        while time.time() - t0 < seconds:
            try:
                r = self.q.get(timeout=0.05)
            except queue.Empty:
                continue
            if r is None:
                raise HarnessError('host closed the link')
            self._log('host>front', r); out.append(r)
        return out

    def _bye(self):
        try:
            self._write(dict(type='bye')); self.s.close()
        except OSError:
            pass


def open_host(transport, dll, env, territory=130, extra=()):
    return (StdioHost if transport == 'stdio' else SocketHost)(dll, env, territory=territory, extra=extra)


# ---------------------------------------------------------------------------------------------------------------- RealWorld (plan s4)
class RealWorld:
    """Same shape of answer as test_live_replay.World.send, with the rules answered by the REAL host. One EventFlow per zone connection (a zone
    message drops the flow of the territory it enters, as BridgeConn rebuilds evflow at zone-in). The mirror is fed only by quest-state."""

    SETTLE_TICKS = 18          # plan s4 item 5: ~300 ms at 60 ticks/s

    def __init__(self, host, F, ep, data_dir, player_id):
        self.host, self.F, self.ep, self.data = host, F, ep, data_dir
        import scene_flow as SF
        self.plans = F.QuestPlans.load(os.path.join(data_dir, 'quests', 'playable.json'), scenes_new=True)
        self.shops = F.load_shops(os.path.join(data_dir, 'items', 'shops.json'))
        self.docs = SF.SceneDocs(os.path.join(data_dir, 'quests', 'scenes'))
        self.player_id = player_id
        self.mirror = F.QuestMirror(); self.flows = {}; self.logs = []; self.cur = None; self.entered = None; self.seen = []
        self.ctx = 0x7e000000

    # -- routing
    def _route(self, msgs, out=None, fl=None, pend=None):
        for m in msgs:
            self.seen.append(m)
            t = m.get('type')
            if out is not None:
                out['host'].append(m)
            if t == 'replay-error':
                raise HarnessError('host Handle threw: %s' % m.get('error'))
            if t == 'zone':
                if out is not None:
                    out['zones'].append(m)
                self.cur = int(m['territory']); self.flows.pop(self.cur, None)
                self.sync(out)
            elif t == 'quest-update' and fl is not None and pend is not None:
                pend.append(fl.on_rules(m))

    def sync(self, out=None):
        msgs = self.host.request(dict(type='quest-sync'), expect=lambda ms: any(x.get('type') == 'quest-state' for x in ms))
        qs = [m for m in msgs if m.get('type') == 'quest-state']
        if not qs:
            raise HarnessError('no quest-state after quest-sync')
        self.mirror.apply_sync(qs[-1]); self.last_state = qs[-1]
        if out is not None:
            out['host'] += msgs
        self.seen += msgs
        return qs[-1]

    def flow(self, t):
        if t not in self.flows:
            F = self.F
            fl = F.EventFlow(F.NpcTable.load_runtime(self.data, t), self.plans, self.mirror, self.shops,
                             scene_docs=self.docs, log=self.logs.append)
            fl.player_id = self.player_id
            self.flows[t] = fl
        return self.flows[t]

    # -- front messages
    def hello(self):
        msgs = self.host.request(dict(type='hello'), expect=lambda ms: any(x.get('type') == 'entered' for x in ms))
        self.seen += msgs
        return next((m for m in msgs if m.get('type') == 'entered'), None)

    def select(self, career, job='PGL', class_job=2, opening=182, weapon=1680, start=(130, (-144.305, -3.155, -163.06)), name='Replay'):
        m = dict(type='select', careerId=career, name=name, job=job, classJob=class_job, startTerritory=start[0], startPos=list(start[1]),
                 weaponItem=weapon)
        if opening:
            m['openingTerritory'] = opening
        msgs = self.host.request(m, expect=lambda ms: any(x.get('type') in ('entered', 'select-failed') for x in ms))
        self.seen += msgs
        failed = next((x for x in msgs if x.get('type') == 'select-failed'), None)
        if failed is not None:
            raise HarnessError('select %s refused: %s' % (career, failed.get('reason')))
        self.entered = next((x for x in msgs if x.get('type') == 'entered'), None)
        if self.entered is None:
            raise HarnessError('no entered after select %s' % career)
        self.mirror = self.F.QuestMirror(); self.flows = {}; self.cur = int(self.entered['territory'])
        self.sync()
        return self.entered

    def send(self, t, op, hexs):
        fl = self.flow(t)
        out = dict(packets=[], rules=[], finished=[], notes=[], plays=[], host=[], zones=[], answers=[], travel=[])
        pend = [fl.on_client(op, bytes.fromhex(hexs))]
        guard = 0
        while pend:
            guard += 1
            if guard > 40:
                raise HarnessError('rules loop did not end')
            st = pend.pop(0)
            out['packets'] += [(n, bytes(p).hex()) for n, o, p in st.packets]
            out['plays'] += [self.ep.decode_event_play(bytes(p)) for n, o, p in st.packets if n == 'EventPlay']
            out['rules'] += list(st.rules); out['finished'] += list(st.finished); out['notes'] += list(st.notes)
            for r in st.rules:
                ctx = r.get('ctx')

                def match(ms, ctx=ctx):
                    return any(x.get('type') in RESULT_TYPES and x.get('ctx') == ctx for x in ms)
                msgs = self.host.request(dict(r), expect=match)
                ans = next((x for x in msgs if x.get('type') in RESULT_TYPES and x.get('ctx') == ctx), None)
                if ans is None:
                    raise HarnessError('no %s answer with ctx %s for %s' % ('/'.join(RESULT_TYPES), ctx, r))
                # Apply the answer in wire order. A later zone in this batch triggers sync()
                # and would otherwise make the opening accept look like a duplicate.
                for message in msgs:
                    self._route((message,), out, fl, pend)
                    if message is ans:
                        out['answers'].append(ans)
                        pend.append(fl.on_rules(ans))
                if ans.get('type') == 'quest-result' and ans.get('completeFlag'):
                    self.sync(out)          # bridge_front.py _events_rules: completion -> quest-sync
            for tr in getattr(st, 'travel', ()):
                tr = dict(tr); self.ctx += 1
                m = dict(type='travel-op', ctx=self.ctx, **tr)
                msgs = self.host.request(m, expect=lambda ms, c=self.ctx: any(x.get('type') == 'travel-result' and x.get('ctx') == c for x in ms))
                out['travel'].append(m); self._route(msgs, out)
        self.settle(out)
        return out

    def settle(self, out=None):
        self._route(self.host.tick(self.SETTLE_TICKS), out)

    def pos(self, x, y, z, rot=0.0):
        self._route(self.host.request(dict(type='pos', x=float(x), y=float(y), z=float(z), rot=float(rot))))

    def ready(self):
        self._route(self.host.request(dict(type='ready')))

    def zonejump(self, exit_id, ticks=SETTLE_TICKS):
        """client 527 forwarded as bridge_front.py does ({type: zonejump, exitId}); then a settle of `ticks` (field exit boxes act in Tick)"""
        out = dict(host=[], zones=[])
        msgs = self.host.request(dict(type='zonejump', exitId=int(exit_id)),
                                 expect=lambda ms: any(x.get('type') in ('zone', 'travel-result') for x in ms))
        self._route(msgs, out)
        self._route(self.host.tick(ticks), out)
        out['travel'] = [m for m in out['host'] if m.get('type') == 'travel-result']
        out['logs'] = [m.get('text') for m in out['host'] if m.get('type') == 'log']
        return out


def names(o):
    return [n for n, _ in o['packets']]


def pre(o, name, nth=0, n=16):
    xs = [p for nm, p in o['packets'] if nm == name]
    return xs[nth][:2 * n] if len(xs) > nth else None


def near(m, territory, x, y, z, rot=None, tol=0.01):
    if not m or int(m.get('territory', -1)) != territory:
        return False
    ok = abs(float(m['x']) - x) < tol and abs(float(m['y']) - y) < tol and abs(float(m['z']) - z) < tol
    return ok and (rot is None or abs(float(m.get('rot', 0)) - rot) < tol)


def describe(o):
    """characterization line for a zone-line leg: which path answered (plan R6/R8)"""
    z = [m['territory'] for m in o.get('zones', [])]
    tr = [(m.get('accepted'), m.get('reason'), m.get('code')) for m in o.get('travel', [])]
    via = 'travel-result' if any(t[0] for t in tr) else ('refused' if tr else ('pos/exit-box or town exit' if z else 'nothing'))
    return 'zone->%s via %s travel=%s logs=%s' % (z or '-', via, tr or '-', [x for x in o.get('logs', []) if x][:2] or '-')
