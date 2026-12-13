"""Reproduce a deferred combat-end callback after close without starting sockets or timers."""
import os
from pathlib import Path
import sys
import threading
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'original-client-run'))
import bridge_front as bf


def exercise(enabled, close_first):
    conn = object.__new__(bf.BridgeConn)
    conn.lock = threading.RLock()
    conn.threads = []
    conn.stop_ev = threading.Event()
    conn.link = None
    conn.L = lambda msg: None
    conn.COMBAT_END_GRACE_S = 1.5
    conn.zoning = False
    callbacks, sent = [], []
    conn._combat_apply = sent.append

    class Deferred:
        def __init__(self, delay, callback):
            self.callback = callback

        def start(self):
            callbacks.append(self.callback)

    with patch.dict(os.environ, {'OF_COMBAT_CLOSE_GUARD': str(int(enabled))}), \
            patch.object(bf.threading, 'Timer', Deferred), patch.object(bf, 'dwr', None), patch.object(bf, 'eab', None):
        conn.r_combat({'on': False})
        conn.r_combat({'on': False})
        assert len(callbacks) == 2
        callbacks[0]()
        assert not sent, 'superseded timer fired'
        if close_first:
            conn.close()
        callbacks[1]()
        callbacks[1]()
        if not close_first:
            conn.close()
        assert conn.stop_ev.is_set() and not conn.combat_end_pending
        assert bool(conn.__dict__.get('combat_closed')) == enabled
        conn.r_combat({'on': False})
        conn.r_combat({'on': True})
        assert len(callbacks) == 2, 'late event was scheduled after close'
    expected = [] if close_first else [False]
    assert sent == expected, (enabled, close_first, sent)
    print('PASS guard=%d close_first=%d callbacks_applied=%d' % (enabled, close_first, len(sent)))


if __name__ == '__main__':
    for guard in (False, True):
        for closed in (True, False):
            exercise(guard, closed)
