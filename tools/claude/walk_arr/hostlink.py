"""E27 lane tool-walker: the link to the REAL rules host (Reimagined.OriginalFront, Program.Main + Bridge.Serve).

The host is started as a child process on an ephemeral 127.0.0.1 port with a temp save directory (--state). The walker speaks the same
newline-delimited JSON the Python front (work/original-client-run/bridge_front.py / event_flow.py) speaks to it. Engineering only:
nothing here touches the game client, and nothing here says anything about client behaviour.

Safety rules (lane rules, enforced in code):
  * the port is picked here (bind 127.0.0.1:0) and never one of RESERVED_PORTS;
  * --state must be outside the project tree (the default <root>/state/original-client is the owner's save);
  * every inherited OF_* variable is dropped from the child's environment; only the profile's switches are set;
  * --seconds caps the child's life; close() sends bye, then terminate/kill only the child this object started.
"""
import json
import os
import queue
import socket
import subprocess
import threading
import time

RESERVED_PORTS = frozenset({54992, 54993, 54994, 54995, 54996, 17431, 17480})


def free_port(tries=20):
    """An ephemeral loopback port that is not reserved (bind 127.0.0.1:0 and release it)."""
    for _ in range(tries):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        finally:
            s.close()
        if port not in RESERVED_PORTS:
            return port
    raise RuntimeError('no free non-reserved loopback port')


def state_dir_ok(state_dir, project_root):
    """True when the save directory lies outside the project tree."""
    s = os.path.normcase(os.path.abspath(state_dir))
    r = os.path.normcase(os.path.abspath(project_root))
    return not (s == r or s.startswith(r.rstrip('\\/') + os.sep))


def child_env(base, switches):
    env = {k: v for k, v in base.items() if not k.upper().startswith('OF_')}
    env.update({k: str(v) for k, v in switches.items()})
    env.setdefault('DOTNET_CLI_TELEMETRY_OPTOUT', '1')
    env.setdefault('DOTNET_NOLOGO', '1')
    return env


class Transport:
    """What the walker needs from a host: send one message; messages arrive through on_message."""

    def send(self, m):
        raise NotImplementedError

    def close(self):
        pass


class SocketHost(Transport):
    """The real host as a child: dotnet <Reimagined.OriginalFront.dll> --port <ephemeral> --state <temp> --seconds <cap>."""

    def __init__(self, dll, project_root, state_dir, switches, out_path, territory=130, seconds=3600, dotnet='dotnet',
                 start_timeout=120.0, on_message=None):
        if not state_dir_ok(state_dir, project_root):
            raise ValueError('state dir inside the project tree: %s' % state_dir)
        self.port = free_port()
        self.dll, self.root, self.state_dir = dll, project_root, state_dir
        self.on_message = on_message or (lambda m: None)
        self.out = open(out_path, 'w', encoding='utf-8', errors='replace')
        self.ready = threading.Event()
        self.closed = False
        cmd = [dotnet, dll, '--project-root', project_root, '--state', state_dir, '--port', str(self.port),
               '--territory', str(territory), '--seconds', str(int(seconds)), '--name', 'Walker']
        self.out.write('CMD ' + ' '.join(cmd) + '\nSWITCHES ' + json.dumps(switches, sort_keys=True) + '\n')
        self.proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     env=child_env(os.environ, switches), cwd=state_dir)
        threading.Thread(target=self._pump_out, daemon=True).start()
        if not self.ready.wait(start_timeout) or self.proc.poll() is not None:
            self.close()
            raise RuntimeError('host did not print READY (exit %s)' % self.proc.poll())
        self.sock = socket.create_connection(('127.0.0.1', self.port), timeout=10)
        self.sock.settimeout(None)
        self.lock = threading.Lock()
        threading.Thread(target=self._pump_sock, daemon=True).start()

    def _pump_out(self):
        for raw in self.proc.stdout:
            line = raw.decode('utf-8', 'replace').rstrip('\r\n')
            try:
                self.out.write(line + '\n')
            except ValueError:
                pass
            if line.startswith('READY port='):
                self.ready.set()

    def _pump_sock(self):
        buf = b''
        while not self.closed:
            try:
                chunk = self.sock.recv(65536)
            except OSError:
                break
            if not chunk:
                break
            buf += chunk
            while b'\n' in buf:
                line, buf = buf.split(b'\n', 1)
                if line.strip():
                    try:
                        self.on_message(json.loads(line.decode('utf-8')))
                    except ValueError:
                        self.on_message({'type': 'walker-bad-line', 'raw': line[:200].decode('utf-8', 'replace')})

    def send(self, m):
        with self.lock:
            self.sock.sendall((json.dumps(m, ensure_ascii=False) + '\n').encode('utf-8'))

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            self.send({'type': 'bye'})
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass
        try:
            self.proc.wait(20)
        except subprocess.TimeoutExpired:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        try:
            self.out.flush()
            self.out.close()
        except Exception:
            pass


class Link:
    """Request/answer helper over a transport. Every message both ways is kept (transcript) with a wall time."""

    def __init__(self, transcript_path=None):
        self.msgs = []
        self.cv = threading.Condition()
        self.transport = None
        self.ctx = 0
        self.t0 = time.monotonic()
        self.tx = open(transcript_path, 'w', encoding='utf-8') if transcript_path else None
        self.txlock = threading.Lock()
        self.responders = []      # f(message) called on the reader thread (the walker's client-side answers, e.g. intent -> confirm)
        self.noise = {'hp', 'move', 'cast', 'effect', 'spawn', 'despawn', 'stats', 'gauge', 'status', 'intent', 'cancel', 'party',
                      'enmity', 'tick', 'player-stats', 'target'}

    def on_message(self, m):
        with self.cv:
            self.msgs.append(m)
            self.cv.notify_all()
        if self.tx and m.get('type') not in self.noise:
            with self.txlock:
                if self.tx:
                    self.tx.write(json.dumps({'t': round(time.monotonic() - self.t0, 3), 'dir': 'host>walker', 'm': m}, ensure_ascii=False) + '\n')
        for f in self.responders:
            try:
                f(m)
            except Exception:  # noqa: BLE001 - a responder never stops the reader
                pass

    def attach(self, transport):
        self.transport = transport

    def next_ctx(self):
        self.ctx += 1
        return self.ctx

    def cursor(self):
        with self.cv:
            return len(self.msgs)

    def send(self, m):
        if self.tx and m.get('type') not in ('confirm', 'pos'):
            with self.txlock:
                if self.tx:
                    self.tx.write(json.dumps({'t': round(time.monotonic() - self.t0, 3), 'dir': 'walker>host', 'm': m}, ensure_ascii=False) + '\n')
        self.transport.send(m)

    def wait(self, pred, since, timeout):
        """First message at index >= since that satisfies pred, or None after timeout seconds."""
        end = time.monotonic() + timeout
        i = since
        with self.cv:
            while True:
                while i < len(self.msgs):
                    if pred(self.msgs[i]):
                        return self.msgs[i]
                    i += 1
                left = end - time.monotonic()
                if left <= 0:
                    return None
                self.cv.wait(min(left, 0.5))

    def since(self, since):
        with self.cv:
            return list(self.msgs[since:])

    def call(self, m, pred, timeout=8.0):
        c = self.cursor()
        self.send(m)
        return self.wait(pred, c, timeout)

    def close(self):
        if self.transport:
            self.transport.close()
        with self.txlock:
            if self.tx:
                self.tx.close()
                self.tx = None
