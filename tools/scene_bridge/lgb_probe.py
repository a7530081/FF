"""Standalone probe of LGB layouts (file header 12 vs 32 bytes, chunk header, layer header 0x34 vs 0x2c).

Reverse-engineering aid for the third layer layout of w1f1 / w1f2 planner.lgb (see docs/territory-pipeline.md).
Not used by the pipeline. Run: python tools/scene_bridge/lgb_probe.py <file.lgb> [--objects]
"""
import json
import struct
import sys

TYPES = {1: "BG", 3: "LayLight", 4: "Vfx", 5: "PositionMarker", 6: "SharedGroup", 7: "Sound", 8: "EventNPC", 9: "BattleNPC",
         0x0c: "Aetheryte", 0x0d: "EnvSet", 0x0e: "Gathering", 0x28: "Treasure", 0x2d: "EventObject", 0x2f: "MapRange",
         0x31: "ClickableRange", 0x32: "PrefetchRange", 0x39: "EventRange", 0x3a: "PopRange", 0x3b: "ExitRange",
         0x3c: "SphereCastRange", 0x3d: "CollisionBox", 0x3e: "DoorRange", 0x3f: "LineVFX", 0x40: "ClientPath",
         0x41: "ServerPath", 0x42: "GimmickRange", 0x43: "TargetMarker", 0x44: "ChairMarker", 0x45: "ClickableRange",
         0x46: "PrefetchRange", 0x47: "FateRange", 0x49: "VfxDespawn", 0x4a: "EnvLocation"}


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def i32(b, o):
    return struct.unpack_from("<i", b, o)[0]


def cstr(b, o):
    if o < 0 or o >= len(b):
        return None
    e = b.find(b"\0", o)
    return b[o:e].decode("utf-8", "replace") if e >= 0 else None


def parse(b, objects=False):
    if b[:4] != b"LGB1":
        raise ValueError("not LGB1")
    variant = b[0x20:0x24] == b"LGP1"
    out = {"bytes": len(b), "fileHeader": 32 if variant else 12, "chunkCount": u32(b, 8), "groups": []}
    pos = 0x20 if variant else 0x0c
    for _ in range(max(1, u32(b, 8))):
        if b[pos:pos + 4] != b"LGP1":
            raise ValueError("no LGP1 at %#x" % pos)
        hsize = u32(b, pos + 4)
        idp = pos + (16 if variant else 8)
        gid, name_off, layer_off, count = (u32(b, idp + 4 * k) for k in range(4))
        group = {"id": gid, "name": cstr(b, idp + name_off), "chunkHeader": hsize, "layers": []}
        arr = idp + layer_off
        for i in range(count):
            lp = arr + i32(b, arr + 4 * i)
            lid, nameo, insto, cnt = (u32(b, lp + 4 * k) for k in range(4))
            lay = {"id": lid, "name": cstr(b, lp + nameo), "at": lp, "instanceCount": cnt, "instanceOffsetRaw": i32(b, lp + 8),
                   "flags": b[lp + 16:lp + 20].hex()}
            if objects and cnt:
                ia = lp + i32(b, lp + 8)
                objs = []
                for j in range(cnt):
                    op = ia + i32(b, ia + 4 * j)
                    t, oid, noff = u32(b, op), u32(b, op + 4), u32(b, op + 8)
                    tr = struct.unpack_from("<9f", b, op + 12)
                    objs.append({"at": op, "type": t, "typeName": TYPES.get(t, "type%d" % t), "id": oid, "name": cstr(b, op + noff),
                                 "pos": [round(x, 3) for x in tr[:3]], "next4": u32(b, op + 48)})
                lay["objects"] = objs
            group["layers"].append(lay)
        out["groups"].append(group)
        pos += 4  # only the first chunk is probed
        break
    return out


if __name__ == "__main__":
    data = open(sys.argv[1], "rb").read()
    print(json.dumps(parse(data, "--objects" in sys.argv), indent=1, ensure_ascii=False))
