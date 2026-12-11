"""E12 item 3: make the no-input login (E3_AUTO_CHARA=1) pick the first lobby record (slot 0).

MEASURED (E12): the game's own user config (work/original-client-run/userdata/FFXIV.cfg) holds "LastLogin0" = low 32 bits and
"LastLogin1" = high 32 bits (decimal) of the last content id, e.g. 1 / 4194304 = 0x0040000000000001. e12-l1: with LastLogin set to
0x...02 (Aera Glad, slot 1) the E11 run e11-cm3 logged in Aera Glad; with this script setting it to slot 0 first, e12-l1 (same
5-record list) logged in Local Tester (GameLogin content_id 0x...01, index bytes 0 instead of 1). That the list cursor is restored
from LastLogin inside the client (rather than [agent+0x1179], set to 0/-1 at 0x4b3656) is INFERRED from those two runs.
This script rewrites only those two lines of the copy under work/original-client-run/userdata (never the install folder) to the
slot-0 record of the lobby file (or the legacy seed 0x0040000000000001 when the file does not exist yet).

usage: set_last_login.py <FFXIV.cfg> [<lobby-characters.json>]   -> prints one line: old -> new
"""
import json, os, sys

LEGACY_CONTENT_ID = 0x0040000000000001   # chara_lobby.LEGACY_CONTENT_ID (kept here so the script imports nothing)


def slot0_content_id(lobby_path):
    if not lobby_path or not os.path.exists(lobby_path):
        return LEGACY_CONTENT_ID
    with open(lobby_path, encoding='utf-8') as f:
        chars = json.load(f).get('characters') or []
    if not chars:
        return LEGACY_CONTENT_ID
    first = min(chars, key=lambda c: c.get('slot', 99))
    return int(first['contentId'], 16)


def rewrite(cfg_bytes, content_id):
    """Returns (new bytes, old content id or None). Only the LastLogin0/1 lines change; CRLF and every other byte are kept."""
    lo, hi = content_id & 0xFFFFFFFF, content_id >> 32
    eol = b'\r\n' if b'\r\n' in cfg_bytes else b'\n'
    lines = cfg_bytes.split(eol)
    old = {}
    found = set()
    for i, ln in enumerate(lines):
        for k, v in ((b'LastLogin0', lo), (b'LastLogin1', hi)):
            if ln.startswith(k + b'\t'):
                try:
                    old[k] = int(ln.split(b'\t', 1)[1])
                except ValueError:
                    old[k] = None
                lines[i] = k + b'\t' + str(v).encode()
                found.add(k)
    if found != {b'LastLogin0', b'LastLogin1'}:
        return cfg_bytes, None        # unknown layout: leave the file alone
    prev = None
    if old.get(b'LastLogin0') is not None and old.get(b'LastLogin1') is not None:
        prev = (old[b'LastLogin1'] << 32) | old[b'LastLogin0']
    return eol.join(lines), prev


def main(argv):
    if not argv:
        print(__doc__); return 2
    cfg = argv[0]; lobby = argv[1] if len(argv) > 1 else ''
    want = slot0_content_id(lobby)
    if not os.path.exists(cfg):
        print('LASTLOGIN no config yet (%s): the client starts on its first record' % cfg); return 0
    with open(cfg, 'rb') as f:
        b = f.read()
    nb, prev = rewrite(b, want)
    if nb is b:
        print('LASTLOGIN layout not recognised, file left unchanged'); return 0
    if nb != b:
        with open(cfg, 'wb') as f:
            f.write(nb)
    print('LASTLOGIN %s -> 0x%016x (slot 0 of %s)' % ('0x%016x' % prev if prev is not None else '?', want, lobby or 'legacy seed'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
