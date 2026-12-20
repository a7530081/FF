"""Read-only TC 613 geometry check. Run with python -B ruby_corridor.py and NumPy.

The waypoints are one measured route, not a recording of client movement.
The two-sided gate uses local DestInstanceId because destination.popRange is null.
This does not exercise the host's mover, unlock timing or original client.
"""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/territory"))
import _pcb

CACHE = ROOT / "work/codex/cache/territories/e3f1"
RADIUS = .4
STAND = np.cos(np.deg2rad(50))
SHEETS = ((0xbc0d, 0, 1), (0xa06400, -.6, 1), (0x1202400, -20, -1))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def local(marker, p):
    matrix = np.array(marker["matrix"]).reshape(4, 4)
    return (p - matrix[3, :3]) @ np.linalg.inv(matrix[:3, :3])


def clip(bounds, g0, g1):
    """Clip each triangle's interval of motion to g(t) >= 0 for affine g."""
    lo, hi = bounds
    speed = g1 - g0
    rising, falling = speed > 1e-12, speed < -1e-12
    lo[rising] = np.maximum(lo[rising], -g0[rising] / speed[rising])
    hi[falling] = np.minimum(hi[falling], -g0[falling] / speed[falling])
    hi[~(rising | falling) & (g0 < -1e-9)] = -1


def sweep(v, start, end, wet):
    """Continuous triangle vs moving box. Wet box extends up to the deep sheet.
    Dry box covers the mover above its 0.3 m lip plus 0.1 m of floor variation.
    """
    def box(p):
        bottom, top = (p[1], -20.1) if wet else (p[1] + .2, p[1] + 1.9)
        return np.array([p[0], (bottom + top) / 2, p[2]]), np.array([RADIUS, (top - bottom) / 2, RADIUS])

    a, b = box(start), box(end)
    near = ((v.max(1) >= np.minimum(a[0]-a[1], b[0]-b[1])) &
            (v.min(1) <= np.maximum(a[0]+a[1], b[0]+b[1]))).all(1)
    triangles = v[near]
    edges = np.roll(triangles, -1, axis=1) - triangles
    lo, hi = np.zeros(len(triangles)), np.ones(len(triangles))

    def project(axis):
        projections = (triangles * axis[:, None, :]).sum(2)
        low, high = projections.min(1), projections.max(1)
        for sign, limit in ((1, low), (-1, -high)):
            clip((lo, hi), *(sign * (axis * c).sum(1) + (abs(axis) * r).sum(1) - limit
                             for c, r in (a, b)))

    for unit in np.eye(3):
        project(np.broadcast_to(unit, (len(triangles), 3)))
        for edge in edges.transpose(1, 0, 2):
            project(np.cross(edge, unit))
    project(np.cross(edges[:, 0], edges[:, 1]))
    return np.count_nonzero(lo <= hi)


def supports(v, ids, material, start, end, wet):
    """Intersect horizontal paths with projected triangles. Require the union
    of qualifying intervals to cover the entire segment without gaps.
    """
    a, b, c = v.transpose(1, 0, 2)
    u, w = b-a, c-a
    normal = np.cross(u, w)
    ny = normal[:, 1] / np.maximum(np.linalg.norm(normal, axis=1), 1e-12)
    determinant = np.where(abs(normal[:, 1]) > 1e-9, -normal[:, 1], 1)
    eligible = (ny >= STAND) & (abs(normal[:, 1]) > 1e-9)
    if not wet:
        eligible &= material == 0x7009

    def project(p):
        x, z = p[0] - a[:, 0], p[2] - a[:, 2]
        f = (x*w[:, 2] - z*w[:, 0]) / determinant
        g = (z*u[:, 0] - x*u[:, 2]) / determinant
        return f, g, 1-f-g, a[:, 1] + f*u[:, 1] + g*w[:, 1]

    def cover(mask, first, last, label, floor=False):
        lo, hi = np.zeros(mask.sum()), np.ones(mask.sum())
        for f, g in zip(first[:3], last[:3]):
            clip((lo, hi), f[mask]+1e-7, g[mask]+1e-7)
        if floor:
            y0, y1 = first[3][mask], last[3][mask]
            above = .02 if wet else .1
            low0, low1 = (-210, -210) if wet else (start[1]-.1, end[1]-.1)
            clip((lo, hi), start[1]+above-y0, end[1]+above-y1)
            clip((lo, hi), y0-low0, y1-low1)
        keep = np.where(lo <= hi)[0]
        order = keep[np.argsort(lo[keep])]
        reach = np.maximum.accumulate(hi[order])
        check(len(order) and reach[-1] >= 1-1e-8 and
              (lo[order] <= np.r_[0., reach[:-1]] + 1e-8).all(), label + " gap")
        if floor:
            def highest(samples, use):
                k = use[np.argmax(samples[3][mask][use])]
                return [int(ids[mask][k]), round(float(samples[3][mask][k]), 5)]
            return (highest(first, np.where((lo <= 1e-8) & (hi >= 0))[0]),
                    highest(last, np.where((lo <= 1) & (hi >= 1-1e-8))[0]))

    endpoints = cover(eligible, project(start), project(end), "floor", True)
    if wet:
        for mat, y, direction in SHEETS:
            sheet = (material == mat) & (ny*direction >= .999) & (abs(v[:, :, 1] - y) < .02).all(1)
            for off in [[0, 0, 0]] + [[RADIUS*np.cos(t), 0, RADIUS*np.sin(t)] for t in np.arange(8)*np.pi/4]:
                cover(sheet, project(start+off), project(end+off), hex(mat))
    return endpoints


def main():
    def read(path):
        return json.loads(path.read_bytes())

    stage = read(CACHE / "stage.json")
    scene, pack = CACHE / "scene/markers.json", CACHE / "collision/collision.rcol"
    check(stage["territoryId"] == 613 and stage["bgName"] == "e3f1" and
          _pcb.sha256_file(scene) == stage["markerSha256"] and
          _pcb.sha256_file(pack) == stage["collisionSha256"], "wrong territory or cache")
    markers = read(scene)["markers"]

    def marker(group, instance):
        item, = [r for r in markers[group] if r["InstanceId"] == instance and not r["festivalId"]]
        return item

    quest = read(ROOT / "data/story/msq/quests/68020.json")
    params = {r["instruction"]: r["value"] for r in quest["questParams"]}
    target = quest["target"]["placement"]
    spawn, actor = marker("popRanges", 6841288), marker("eventNpcs", 6830042)
    check((params["POPRANGE0"], params["ACTOR5"], params["TERRITORYTYPE0"]) == (6841288, 1019970, 613)
          and (target["levelId"], target["object"]) == (6830042, 1019970)
          and actor["nativeData"]["ParentData"]["ParentData"]["BaseId"] == 1019970
          and actor["layer"] == spawn["layer"] == "QST_StmBda308", "quest binding")
    for entry, back, outside in ((7010177, 7010178, 7010179), (6904130, 6904131, 6904135)):
        for eid, dest, origin in ((entry, 6904136, outside), (back, outside, 6904136)):
            gate = marker("exits", eid)
            dest_data = gate["destination"]
            check(gate["layer"] == "LVD_WaterRange_01" and gate["trigger"]["enabled"] and
                  gate["trigger"]["shape"] == "TriggerBoxShapeBox" and
                  (dest_data["territoryType"], dest_data["exitType"], dest_data["destInstanceId"],
                   dest_data["returnInstanceId"]) == (0, 2, dest, origin)
                  and marker("popRanges", dest)["layer"] == gate["layer"], "water gate pair")

    gate = marker("exits", 7010177)
    vfx = marker("vfx", 7010170)
    check(vfx["layer"] == gate["layer"] and vfx["transform"]["rotation"] == gate["transform"]["rotation"]
          and vfx["nativeData"]["AssetPath"] == "bgcommon/world/common/vfx_for_sea/eff/b1062dor02_o.avfx"
          and np.linalg.norm(np.subtract(vfx["position"], gate["position"])) < 2, "gate effect")
    start = np.array(spawn["position"])
    rise = np.array([start[0], -78, start[2]])
    outside = np.array(marker("popRanges", 7010179)["position"])
    approach = np.array(gate["position"]) + .35*np.array(gate["matrix"][8:11])
    landing = np.array(marker("popRanges", 6904136)["position"])
    report = np.array(actor["position"])
    route = np.array([start, rise, outside, approach, landing, report])
    check(abs(local(gate, approach)).max() < 1 and abs(local(gate, outside)).max() > 1 and
          abs(local(gate, approach + [0, .9, 0])).max() < 1 and
          abs(local(marker("exits", 7010178), approach)).max() > 1, "entry or reverse trigger")
    check(abs(local(marker("mapRanges", 6972132), route)).max() <= 1 and
          abs(local(marker("collisionBoxes", 6941341), route)[:, :2]).max() <= 1, "map or water board")
    bgm = marker("musicRanges", 6973251)
    check(bgm["shape"] == "TriggerBoxShapeSphere" and
          (np.linalg.norm(local(bgm, route), axis=1) <= 1).tolist() == [False]*4+[True]*2, "BGM boundary")

    tris, materials, _, _ = _pcb.read_pack(pack)
    roi = np.array([0, 2])
    ids = np.where(((tris.max(1)[:, roi] >= route.min(0)[roi]-RADIUS) &
                    (tris.min(1)[:, roi] <= route.max(0)[roi]+RADIUS)).all(1))[0]
    v = tris[ids].astype(float)
    floors = []
    for i in (0, 1, 2, 4):
        p, q = route[i:i+2]
        check(not sweep(v, p, q, i != 4), "obstruction on segment " + str(i))
        floors.append(supports(v, ids, materials[ids], p, q, i != 4))
    check(sweep(v, start, outside, False) > 0 and sweep(v, landing, report, True) > 0,
          "expected blocked shortcut and covered village")
    print(json.dumps(dict(quest=68020, territory=613, geometryOnly=True, gate=7010177,
                          wet=route[:4].round(6).tolist(), startFloor=floors[0][0], pop=6904136,
                          dryFloors=floors[-1], dryMaterial="0x7009",
                          walkMetres=round(float(np.linalg.norm(report-landing)), 3)), separators=(",", ":")))


if __name__ == "__main__":
    main()
