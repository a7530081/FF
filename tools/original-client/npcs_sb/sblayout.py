"""Raw LGB reader (layouts from tools/scene_bridge/Program.cs and nj4h96/batch_scene.py) for the nj4h96 completed index.
Reads nj4h96/raw/lgb/* through the read-only assets.sqlite index; nothing is extracted or rescanned."""
import sqlite3, struct, math
import os
from pathlib import Path

BASE = Path(os.environ.get("E27_NJ") or Path(__file__).resolve().parents[4] / "nj4h96").resolve()
NJ = BASE.as_posix() + "/"
SQLITE = (BASE / "index/assets.sqlite").as_uri() + "?mode=ro"
TYPES = {1: 'BG', 3: 'Light', 4: 'VFX', 5: 'PositionMarker', 6: 'SharedGroup', 7: 'Sound', 8: 'EventNPC', 9: 'BattleNPC', 12: 'Aetheryte', 13: 'EnvSet',
         14: 'Gathering', 16: 'Treasure', 40: 'PopRange', 41: 'ExitRange', 43: 'MapRange', 45: 'EventObject', 47: 'EnvLocation', 49: 'EventRange',
         51: 'QuestMarker', 57: 'CollisionBox', 59: 'LineVFX', 65: 'ClientPath', 66: 'ServerPath', 67: 'GimmickRange', 68: 'TargetMarker',
         69: 'ChairMarker', 71: 'PrefetchRange', 72: 'FateRange'}


def raw_path(db, game_path):
    r = db.execute("select raw from assets where game_path=?", (game_path,)).fetchone()
    return r[0] if r and r[0] else None


def read_raw(db, game_path):
    """(bytes|None, reason). None when the index has no raw file or the file is a stub."""
    rp = raw_path(db, game_path)
    if not rp:
        return None, "no raw path in assets.sqlite"
    try:
        path = (BASE / rp).resolve()
        if not path.is_relative_to(BASE / "raw/lgb"):
            raise ValueError("unexpected asset outside raw/lgb")
        b = path.read_bytes()
    except OSError as e:
        return None, "raw file unreadable: %s" % e
    if b[:4] != b"LGB1" or len(b) < 64:
        return None, "raw file is a %d-byte stub" % len(b)
    return b, None


def parse(b):
    u32 = lambda o: struct.unpack_from('<I', b, o)[0]
    i32 = lambda o: struct.unpack_from('<i', b, o)[0]
    def cstr(o):
        if not 0 <= o < len(b):
            return ''
        return b[o:b.index(b'\0', o)].decode('utf-8', 'replace')
    c = 12 if b[12:16] == b'LGP1' else 32
    start = c + 8
    n = i32(start + 12); table = start + 16
    layers = []
    for k in range(n):
        o = table + i32(table + k * 4)
        ioff, icnt = i32(o + 8), i32(o + 12)
        festival, phase = struct.unpack_from('<2H', b, o + 24)
        temp, housing = b[o + 28], b[o + 29]
        # LayerSetReferencedList (Program.cs:142,155-159): at o+0x14 an offset to {type, setsOffset, count}; the set ids sit at list+setsOffset
        lp = o + i32(o + 0x14)
        lt, loff, lcnt = i32(lp), i32(lp + 4), i32(lp + 8)
        sets = [u32(lp + loff + 4 * j) for j in range(lcnt)] if 0 <= lcnt < 64 else None
        inst = []
        for j in range(icnt):
            q = o + ioff + i32(o + ioff + j * 4)
            t = u32(q)
            v = struct.unpack_from('<9f', b, q + 12)
            x = {'type': TYPES.get(t, t), 'tcode': t, 'id': u32(q + 4), 'pos': list(v[:3]), 'rot': list(v[3:6]), 'scale': list(v[6:])}
            d = q + 48
            if t in (8, 9, 12, 14, 16, 45):
                x['baseId'] = u32(d)
            if t == 12:
                x['bound'] = u32(d + 4)
            if t == 41:
                x['exit'] = dict(shape=u32(d), priority=struct.unpack_from('<h', b, d + 4)[0], enabled=b[d + 6], exitType=u32(d + 12),
                                 zoneId=struct.unpack_from("<H", b, d + 16)[0], territory=struct.unpack_from("<H", b, d + 18)[0], index=i32(d + 20),
                                 dest=u32(d + 24), ret=u32(d + 28), direction=struct.unpack_from("<f", b, d + 32)[0])
            nm = cstr(q + i32(q + 8))
            if nm:
                x['name'] = nm
            inst.append(x)
        layers.append(dict(id=u32(o), name=cstr(o + i32(o + 4)), festival=festival, phase=phase, temporary=bool(temp), housing=bool(housing),
                           refType=lt, layerSets=sets, instances=inst))
    return layers


def rot_matrix(rot, scale, pos):
    """Row-major 4x4 as the bridge writes it (translation in elements 12-14); rotation order X, Y, Z (batch_scene.py header)."""
    rx, ry, rz = rot
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    # R = Rz * Ry * Rx (column vectors); returned row-major with the row-vector convention of System.Numerics (transpose)
    r = [[cy * cz, sx * sy * cz - cx * sz, cx * sy * cz + sx * sz],
         [cy * sz, sx * sy * sz + cx * cz, cx * sy * sz - sx * cz],
         [-sy, sx * cy, cx * cy]]
    m = [0.0] * 16
    for i in range(3):
        for j in range(3):
            m[i * 4 + j] = r[j][i] * scale[i]
    m[12], m[13], m[14], m[15] = pos[0], pos[1], pos[2], 1.0
    return m
