"""Offline E28 login isolation regression. Run with -B in its own process.
Uses the local B snapshot only with --snapshot. Otherwise exercises the installed source.
No connections, character files, installed client, or host process.
"""
import argparse
import importlib.abc
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import threading

ROOT = Path(__file__).resolve().parents[3]
FRONT = ROOT / 'work/original-client-run'
STASH = '65fa3355d920abee984259e28f2d230d83b7df4d'
sys.dont_write_bytecode = True


class Snapshot(importlib.abc.MetaPathFinder, importlib.abc.SourceLoader):
    """Load project front-end modules from the audited local Git objects in memory."""
    def __init__(self):
        self.files = {}
        for rev in (STASH, STASH + '^3'):
            paths = self.git('ls-tree', '-r', '--name-only', rev, '--', 'work/original-client-run').decode()
            for name in paths.splitlines():
                path = ROOT / name
                if path.parent == FRONT and path.suffix == '.py':
                    self.files[path] = rev + ':' + name

    @staticmethod
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=ROOT)

    def find_spec(self, fullname, path, target=None):
        file = FRONT / (fullname + '.py')
        if file in self.files:
            return importlib.util.spec_from_file_location(fullname, file, loader=self)

    def get_filename(self, fullname):
        return str(FRONT / (fullname + '.py'))

    def get_data(self, path):
        if Path(path) not in self.files:
            raise FileNotFoundError(path)
        return self.git('show', self.files[Path(path)])


class Link:
    def __init__(self, travel, duty):
        self.travel, self.duty, self.calls = travel, duty, []

    def request_travel(self, *args, **kwargs):
        self.calls.append('travel')
        return self.travel

    def request_duty(self, *args, **kwargs):
        self.calls.append('duty')
        return self.duty

    def request_inventory(self, *args, **kwargs):
        return None

    request_flight = request_inventory


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshot', action='store_true')
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('checks require assertions')
    if args.snapshot:
        sys.meta_path.insert(0, Snapshot())
    elif not (FRONT / 'login_unlock.py').exists():
        raise SystemExit('OPEN: build-5 not integrated. Use --snapshot only on the original takeover machine.')
    for name in list(os.environ):
        if name.startswith('OF_'):
            del os.environ[name]
    sys.path.insert(0, str(FRONT))
    import login_unlock
    import bridge_front as bf
    import zone_c as zc
    import lobby_b
    import weather_front
    weather_front.clock = lambda: 1400 * 1285000 + 300
    os.environ.update(OF_DUTY='1', OF_MOUNT_LIST='0')
    link = Link(None, None)
    bf.LINK = link

    def login(number, travel, duty, enabled):
        os.environ['OF_LOGIN_UNLOCK'] = str(int(enabled))
        assert login_unlock.on() == enabled
        link.travel, link.duty = travel, duty
        link.calls.clear()
        cz = lobby_b.DEFAULT_CUSTOMIZE
        c = dict(name='Test' + str(number), content_id=number, actor_id=0x10000000 + number, world_id=4033,
                 class_id=25, exp_index=5, level=50, race=cz[0], tribe=cz[4], gender=cz[1], customize=cz,
                 hp=1000, mp=10000, pos=(1.0, 2.0, 3.0), rot=0.0, gear=False, unlock_links=(1, 4))
        a = SimpleNamespace(skip=set(), territory=141, weather=2, initzone_flags=zc.INITZONE_FLAG_LOGIN,
                            bridge=1, spawn_timeout=0, finish_opcodes={866})
        z = object.__new__(zc.ZoneConn)
        z.zs = SimpleNamespace(a=a, chara=c, overrides={}, stop=threading.Event(), opcode=lambda name: zc.OPS[name][0])
        z.a, z.actor, z.stage, z.kind, z.n = a, c['actor_id'], 'init_sent', 'zone', 1
        z.e3 = SimpleNamespace(before_burst=lambda: None, after_initzone=lambda: None, set_inventory=lambda inv: None)
        packets = []
        z.ipc = lambda name, payload, **kw: packets.append((name, payload))
        z.send = lambda *args: None
        z.L = lambda line: None
        z.burst_a('test')
        assert link.calls == (['travel', 'duty'] if enabled else []), link.calls
        setup, = [p for name, p in packets if name == 'PlayerSetup']
        return setup, getattr(z.e3, 'login_content', None)

    travel = dict(type='travel-state', home=9, attuned=[9, 125], mounts=[], mountOrders=[])
    duty = dict(type='duty-state', unlocked=[4], cleared=[], active=None, content=[dict(cfc=4, ic=4, quest=65781)])
    empty = dict(duty, unlocked=[], content=[])
    nobody = dict(travel, home=0, attuned=[])
    clean = {i: login(i, travel, duty, False)[0] for i in (1, 2)}
    assert clean[1] != clean[2]
    for cycle in range(3):
        for i, state, flags, expected in (
                (1, travel, duty, [4]), (2, nobody, empty, []), (2, None, None, []),
                (1, None, duty, [4]), (2, travel, None, []), (1, travel, duty, [4])):
            payload, rows = login(i, state, flags, True)
            want = bytearray(clean[i])
            if state is travel:
                want[0x8c] = 9
                want[0x3c0] |= 2
                want[0x3ce] |= 32
            if expected:
                want[0xa97] |= 8
            assert payload == bytes(want), (cycle, i, [j for j, v in enumerate(want) if payload[j] != v][:15])
            assert not rows if not expected else rows == expected, rows
        assert login(1, travel, duty, False)[0] == clean[1]
    print('PASS 18 enabled logins, 5 disabled controls, two synthetic identities, one fake link')


if __name__ == '__main__':
    main()
