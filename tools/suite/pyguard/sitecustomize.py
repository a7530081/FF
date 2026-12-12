"""tools/suite port guard (loaded only because tools/suite/run.py puts this folder on PYTHONPATH for the python tests it starts).

The project's reserved loopback ports (the owner's real front / lobby / log listeners: 54992-54996, 17431, 17480) must never be bound by
a test. Several tests pick a "free" port with bind(('127.0.0.1', 0)); on Windows the ephemeral range (49152-65535) contains 54992-54996,
so such a pick can, rarely, land on a reserved port (test_e3's 'zone port collides with a lobby/log-only port' failure). This module:
  * refuses (OSError EADDRINUSE) a bind to a reserved port;
  * turns a bind to port 0 into a bind to an ephemeral port that is not reserved (probe, close, bind that port).
Nothing else changes. Children inherit PYTHONPATH, so python children of a test are guarded too. Stdlib only.
"""
import errno
import socket

RESERVED = frozenset({54992, 54993, 54994, 54995, 54996, 17431, 17480})
_bind = socket.socket.bind


def _guarded_bind(self, address):
    if self.family in (socket.AF_INET, socket.AF_INET6) and isinstance(address, tuple) and len(address) >= 2 and isinstance(address[1], int):
        host, port = address[0], address[1]
        if port in RESERVED:
            raise OSError(errno.EADDRINUSE, 'tools/suite port guard: %d is a reserved port' % port)
        if port == 0:
            for _ in range(64):
                probe = socket.socket(self.family, self.type)
                try:
                    _bind(probe, (host, 0) + tuple(address[2:]))
                    picked = probe.getsockname()[1]
                finally:
                    probe.close()
                if picked in RESERVED:
                    continue
                try:
                    return _bind(self, (host, picked) + tuple(address[2:]))
                except OSError:
                    continue
    return _bind(self, address)


socket.socket.bind = _guarded_bind
