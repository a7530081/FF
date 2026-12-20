"""E26-duty: packet-side experiments for duty instances, all behind OF_DUTY_WIRE (default unset = nothing here runs).

ENGINEERING ONLY. Nothing in this file has been seen by the client. bridge_front.py holds only guarded one-line hooks into this module;
with OF_DUTY_WIRE unset (or OF_DUTY != 1) every function below returns without sending, logging or changing a value that reaches a packet
(checked byte for byte in test_duty_wire.py against `bridge_front.dwr = None`).

OF_DUTY_WIRE is a comma list, read at every call, only honoured with OF_DUTY=1. The tokens are independent of each other:

  spawnid      PlayerSpawn CommonSpawn +0x40 = the duty director handler (0x8003 << 16 | InstanceContent row) for the duty zone-in.
               Why: the ContentDirector constructor writes the duty name into text parameter 55 (the name inside the brackets of the
               "duty started" chat line) only when LocalPlayer+0xF4 equals the director handler (MEASURED-static, work/e26/ref/duty.md
               section 2). That PlayerSpawn +0x40 is the field copied to GameObject+0xF4 is INFERRED: the field order handler_id,
               one u32, tether target, max HP in the local Kawari copy (common_spawn.rs) matches zone_c's 0x40/0x44/0x48/0x4c (reference
               only), the client side was not re-read.
  acs-late     ACS 100 InitDirector goes out after the duty PlayerSpawn instead of right after InitZone. Whether this is needed at all is
               OPEN (the client queues ACS 100 while the player or map is not ready: work/lane-instance-wire/findings.md). INFERRED order.
  finder-log, finder, finder-auto, finder-797, finder-929     the minimal Duty Finder path, see duty_finder.py.

Evidence labels: MEASURED-static = read from a project file or the exe notes; INFERRED = reasoning or reference-level; OPEN = needs the client.
"""
import os

try:
    import duty_director as ddr
except ImportError:   # pragma: no cover
    ddr = None
try:
    import duty_finder as dfn
except ImportError:   # pragma: no cover
    dfn = None

SWITCH = 'OF_DUTY_WIRE'
TOKENS = ('spawnid', 'acs-late', 'finder-log', 'finder', 'finder-auto', 'finder-797', 'finder-929')
FINDER_OPS = (330, 635, 797, 929)      # C2S opcodes of the Duty Finder (MEASURED-static via work/e26/ref/duty.md section 3; never seen live)


def tokens(env=None):
    """The tokens of OF_DUTY_WIRE, read now. Empty unless OF_DUTY=1. Unknown words are kept (callers only test known ones)."""
    env = os.environ if env is None else env
    if env.get('OF_DUTY') != '1':
        return frozenset()
    return frozenset(t.strip().lower() for t in (env.get(SWITCH) or '').split(',') if t.strip())


def on(token, env=None):
    return token in tokens(env)


# Derived from the project's login_unlock.py (65fa3355^3) and
# work/e28/specs/login-unlock-state.md section 2.2. These are INSTANCE rows,
# never CFC ids, quest ids, UnlockLink ids or the adjacent clear arrays.
_CONTENT = ((1, 103, 0xa97, 18), (10001, 10014, 0xaa9, 10),
            (20001, 20105, 0xab3, 14), (30001, 30153, 0xa7b, 28),
            (40001, 40044, 0xac1, 3), (50001, 50006, 0xac4, 2))


def content_slot(row):
    if type(row) is int:
        for first, last, base, size in _CONTENT:
            if first <= row <= last and (row - first) // 8 < size:
                return base + (row - first) // 8, 1 << ((row - first) % 8)
    return None


def content_rows(message):
    """A rejected, truncated or unmapped list cannot change the player's state."""
    if (not isinstance(message, dict) or message.get('type') != 'duty-result'
            or message.get('accepted') is not True or message.get('op') != 'list'
            or message.get('action') != 'state' or not isinstance(message.get('unlocked'), list)
            or ddr is None):
        return None
    rows = set()
    for item in message['unlocked']:
        cfc = item.get('cfc') if isinstance(item, dict) else None
        if type(cfc) is not int or not 0 < cfc < 65536:
            return None
        try:
            info = ddr.load_duty_info(cfc)
        except (OSError, KeyError, TypeError, ValueError):
            return None
        if not info or info.get('cfc') != cfc or not content_slot(info.get('row')):
            return None
        rows.add(info['row'])
    return frozenset(rows)


def content_setup(payload, rows):
    if len(payload) != 2848:
        raise ValueError('unexpected PlayerSetup size')
    result = bytearray(payload)
    for row in rows:
        offset, mask = content_slot(row)
        result[offset] |= mask
    return bytes(result)


def unknown_tokens(env=None):
    return sorted(t for t in tokens(env) if t not in TOKENS)


def _log(b, text):
    try:
        b.L('DUTYWIRE ' + text)
    except Exception:   # noqa: BLE001  a log line must never stop a zone-in
        pass


def director_handler(cfc):
    """The director handler of a duty, or 0 when the duty file or its InstanceContent row is missing. Never raises."""
    try:
        if ddr is None:
            return 0
        row = int((ddr.load_duty_info(int(cfc)) or {}).get('row', 0) or 0)
        return ddr.handler_id(row) if row > 0 else 0
    except Exception:   # noqa: BLE001
        return 0


def pre_zone(b, z):
    """Hook at the top of bridge_front._duty_zone_in, before zone_change (timer thread). Must never raise: an exception here would leave
    the player outside the instance. spawnid: z['_director'] = handler, which zone_chara() copies into the spawn dict under the lock."""
    try:
        b.__dict__.pop('duty_init_pending', None)
        tk = tokens()
        if not tk:
            return
        bad = unknown_tokens()
        if bad:
            _log(b, 'unknown %s tokens ignored: %s (known: %s)' % (SWITCH, ','.join(bad), ','.join(TOKENS)))
        if 'spawnid' in tk:
            h = director_handler(z.get('_duty') or 0)
            if h:
                z['_director'] = h
                _log(b, 'spawnid: the duty PlayerSpawn will carry director handler %#x at CommonSpawn+0x40 (INFERRED field; cfc %s)' % (h, z.get('_duty')))
            else:
                _log(b, 'spawnid: no InstanceContent row for cfc %s, PlayerSpawn +0x40 stays 0' % (z.get('_duty'),))
    except Exception as e:   # noqa: BLE001
        _log(b, 'pre_zone failed, nothing changed: %r' % (e,))


def zone_chara(b, m):
    """Hook in bridge_front.zone_change (under the bridge lock), next to the spawn position: the handler is valid for this zone only, so
    every zone change without z['_director'] removes it (the return city must not carry a stale handler). Without the switch the key never
    exists and nothing happens."""
    try:
        ch = b.c.zs.chara
        if m.get('_director'):
            ch['director'] = int(m['_director'])
        elif 'director' in ch:
            ch.pop('director', None)
            _log(b, 'spawnid: director handler removed from the spawn data (zone change to %s)' % (m.get('territory'),))
        if m.get('_initZone') is None:
            b.__dict__.pop('duty_init_pending', None)
        if dfn is not None:
            dfn.on_zone(b, m)
    except Exception as e:   # noqa: BLE001
        _log(b, 'zone_chara failed: %r' % (e,))


def defer_init(b, st):
    """Hook in _duty_zone_in where ACS 100 is sent (caller holds the bridge lock). True = the caller must not send it now.
    acs-late: exactly one of two places sends st.init(): here at once when the duty PlayerSpawn has already gone out (after_spawn ran,
    in_world is true again), otherwise after_spawn() below. Both run under the same RLock."""
    if 'acs-late' not in tokens():
        return False
    b.duty_init_pending = st
    if getattr(b, 'in_world', False):
        _flush(b, 'acs-late: PlayerSpawn already sent when the director was built')
    else:
        _log(b, 'acs-late: ACS 100 held until the duty PlayerSpawn (INFERRED order InitZone -> PlayerSpawn -> ACS 100)')
    return True


def _flush(b, why):
    st = b.__dict__.pop('duty_init_pending', None)
    if st is None:
        return
    if b.__dict__.get('duty_director') is not st or st.inited:
        _log(b, 'acs-late: held ACS 100 dropped (director gone or already initialised)')
        return
    b._dsend(st.init(), why)


def after_spawn(b):
    """Hook in bridge_front.after_spawn (connection reader thread; the PlayerSpawn of this zone has just been sent)."""
    try:
        with b.lock:
            _flush(b, 'acs-late: after the duty PlayerSpawn')
    except Exception as e:   # noqa: BLE001
        _log(b, 'after_spawn failed: %r' % (e,))


def on_close(b):
    """Hook in bridge_front.close: the spawn data belongs to the server, not the connection, so a relog after a disconnect inside a duty
    must not send the login PlayerSpawn with the old handler. Also ends an open Duty Finder registration."""
    try:
        ch = getattr(getattr(getattr(b, 'c', None), 'zs', None), 'chara', None)
        if ch is not None and 'director' in ch:
            ch.pop('director', None)
            _log(b, 'spawnid: director handler removed from the spawn data (disconnect)')
        b.__dict__.pop('duty_init_pending', None)
        if dfn is not None:
            dfn.on_close(b)
    except Exception as e:   # noqa: BLE001
        _log(b, 'on_close failed: %r' % (e,))


def on_client(b, op, p):
    """Hook in bridge_front.on_client_ipc for FINDER_OPS with OF_DUTY=1. Never raises; the caller goes on as before either way."""
    try:
        if dfn is not None:
            return dfn.on_client(b, op, p, tokens())
    except Exception as e:   # noqa: BLE001
        _log(b, 'on_client op %s failed: %r' % (op, e))
    return False


def on_result(b, m):
    """Hook in bridge_front.r_duty_result after its log line (under the bridge lock). True = consumed (a Duty Finder result)."""
    try:
        if dfn is not None:
            return dfn.on_result(b, m, tokens())
    except Exception as e:   # noqa: BLE001
        _log(b, 'on_result failed: %r' % (e,))
    return False
