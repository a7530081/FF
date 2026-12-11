"""Summarise a PerfProbe capture: python -I summarize_perf.py <capture.json> [summary.json]"""
import json, math, statistics, sys

HITCH_MS = 33.4  # two 60 Hz frames


def pct(values, p):
    if not values:
        return None
    ordered = sorted(values)
    return round(ordered[min(len(ordered) - 1, int(math.ceil(p / 100 * len(ordered))) - 1)], 3)


def stats(values):
    if not values:
        return None
    return {"n": len(values), "avg": round(statistics.fmean(values), 3), "median": round(statistics.median(values), 3),
            "p95": pct(values, 95), "p99": pct(values, 99), "max": round(max(values), 3), "min": round(min(values), 3)}


def main():
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    col = {name: i for i, name in enumerate(data["columns"])}
    frames = data["frames"]
    marks = data["marks"]
    phases = []
    for f in frames:
        if f[col["phase"]] not in phases:
            phases.append(f[col["phase"]])
    out = {"source": sys.argv[1], "scope": data["scope"], "meta": data["meta"], "hitchThresholdMs": HITCH_MS,
           "marks": marks, "benchmarks": {}, "phases": {}, "hitches": [], "stream": data.get("stream")}
    for name, bench in data["benchmarks"].items():
        out["benchmarks"][name] = {"page": bench["page"], "scene": bench["scene"], "stateJsonBytes": bench["stateJsonBytes"],
                                   "nodes": bench["nodes"], "jsonParseMs": stats(bench["jsonParseMs"]), "refreshMs": stats(bench["refreshMs"])}
    for phase in phases:
        idx = [i for i, f in enumerate(frames) if f[col["phase"]] == phase and i > 0]
        if len(idx) < 3:
            continue
        rows = [frames[i] for i in idx]
        ft = [r[col["frameMs"]] for r in rows]
        seconds = (rows[-1][col["ms"]] - rows[0][col["ms"]]) / 1000
        snaps = [r for r in rows if r[col["snapshot"]]]
        intervals = [b[col["ms"]] - a[col["ms"]] for a, b in zip(snaps, snaps[1:])]
        tick_rate = None
        if len(snaps) > 1 and snaps[-1][col["ms"]] > snaps[0][col["ms"]]:
            tick_rate = round((snaps[-1][col["serverTick"]] - snaps[0][col["serverTick"]]) / ((snaps[-1][col["ms"]] - snaps[0][col["ms"]]) / 1000), 2)
        summary = {"frames": len(rows), "seconds": round(seconds, 2), "fps": round(len(rows) / seconds, 1) if seconds else None,
                   "frameMs": stats(ft), "processMs": stats([r[col["processMs"]] for r in rows]),
                   "over16_7": sum(1 for v in ft if v > 16.7), "over25": sum(1 for v in ft if v > 25), "hitches": sum(1 for v in ft if v > HITCH_MS),
                   "snapshots": len(snaps), "snapshotIntervalMs": stats(intervals), "serverTicksPerSecond": tick_rate,
                   "snapshotFrameMs": stats([r[col["frameMs"]] for r in snaps]),
                   "otherFrameMs": stats([r[col["frameMs"]] for r in rows if not r[col["snapshot"]]]),
                   "snapshotProcessMs": stats([r[col["processMs"]] for r in snaps]),
                   "otherProcessMs": stats([r[col["processMs"]] for r in rows if not r[col["snapshot"]]]),
                   "nodes": stats([r[col["nodes"]] for r in rows]), "drawCalls": stats([r[col["drawCalls"]] for r in rows]),
                   "objects": stats([r[col["objects"]] for r in rows]), "primitives": stats([r[col["primitives"]] for r in rows])}
        # On-screen motion of the player and camera, frame to frame.
        player_speed, camera_speed, camera_still = [], [], 0
        # Same motion divided by the frame delta the engine advanced with (the presented vsync interval) rather
        # than by wall-clock time between _process calls, which jitters even when every vsync is presented.
        player_step_speed = []
        for i in idx:
            a, b = frames[i - 1], frames[i]
            dt = b[col["frameMs"]] / 1000
            if dt <= 0 or a[col["phase"]] != phase:
                continue
            player_speed.append(math.hypot(b[col["px"]] - a[col["px"]], b[col["pz"]] - a[col["pz"]]) / dt)
            if "deltaMs" in col and b[col["deltaMs"]] > 0:
                player_step_speed.append(math.hypot(b[col["px"]] - a[col["px"]], b[col["pz"]] - a[col["pz"]]) / (b[col["deltaMs"]] / 1000))
            moved = math.dist([a[col[k]] for k in ("cx", "cy", "cz")], [b[col[k]] for k in ("cx", "cy", "cz")])
            camera_speed.append(moved / dt)
            camera_still += moved < 1e-5
        if "walk" in phase or "combat" in phase:
            def spread(values):
                moving = [v for v in values if v > 0.05]
                if len(moving) < 3:
                    return None
                mean = statistics.fmean(moving)
                return {"movingFrames": len(moving), "meanUnitsPerSecond": round(mean, 3), "stdev": round(statistics.pstdev(moving), 3),
                        "coefficientOfVariation": round(statistics.pstdev(moving) / mean, 3), "p5": pct(moving, 5), "p95": pct(moving, 95), "max": round(max(moving), 3)}
            summary["playerScreenSpeed"] = spread(player_speed)
            if player_step_speed:
                summary["playerSpeedPerEngineDelta"] = spread(player_step_speed)
                # Jitter while moving steadily: CV inside 0.25 s windows (30 frames) where every frame moves,
                # so intended speed changes (cast slow, stops, turns at walls) between windows do not count.
                windows = []
                for start in range(0, len(player_step_speed) - 29, 30):
                    window = player_step_speed[start:start + 30]
                    if min(window) > 0.05:
                        windows.append(statistics.pstdev(window) / statistics.fmean(window))
                if windows:
                    summary["playerSteadyWindowCV"] = {"windows": len(windows), "median": round(statistics.median(windows), 4),
                                                       "p90": pct(windows, 90), "max": round(max(windows), 4)}
            summary["cameraSpeed"] = spread(camera_speed)
            summary["cameraFramesWithoutMotion"] = {"count": camera_still, "share": round(camera_still / max(1, len(camera_speed)), 3)}
            jumps = [math.hypot(b[col["sx"]] - a[col["sx"]], b[col["sz"]] - a[col["sz"]]) for a, b in zip(snaps, snaps[1:])]
            summary["serverPositionStepPerSnapshot"] = stats([j for j in jumps if j > 0.001])
        # Enemy nodes: how many frames carry a position change and how large it is.
        steps, tracked_frames, changed_frames = [], 0, 0
        for i in idx:
            before = {e[0]: e for e in frames[i - 1][col["enemies"]]}
            for e in frames[i][col["enemies"]]:
                if e[0] not in before:
                    continue
                tracked_frames += 1
                d = math.hypot(e[1] - before[e[0]][1], e[2] - before[e[0]][2])
                if d > 0.002:
                    changed_frames += 1
                    steps.append(d)
        if tracked_frames:
            summary["enemyMotion"] = {"enemyFrames": tracked_frames, "framesWithPositionChange": changed_frames,
                                      "share": round(changed_frames / tracked_frames, 4), "stepUnits": stats(steps),
                                      "changesOnSnapshotFrameOnly": None}
            on_snap = 0
            total = 0
            for i in idx:
                before = {e[0]: e for e in frames[i - 1][col["enemies"]]}
                for e in frames[i][col["enemies"]]:
                    if e[0] in before and math.hypot(e[1] - before[e[0]][1], e[2] - before[e[0]][2]) > 0.002:
                        total += 1
                        on_snap += 1 if (frames[i][col["snapshot"]] or frames[i - 1][col["snapshot"]]) else 0
            summary["enemyMotion"]["changesOnSnapshotFrameOnly"] = round(on_snap / total, 3) if total else None
        # Smoothness of other entities as drawn (enemies, other characters): frame-to-frame speed per entity.
        for column, name in (("enemies", "enemyScreenSpeed"), ("others", "otherActorScreenSpeed")):
            if column not in col:
                continue
            per_entity = {}
            for i in idx:
                a, b = frames[i - 1], frames[i]
                dt = b[col["frameMs"]] / 1000
                if dt <= 0 or a[col["phase"]] != phase:
                    continue
                before = {e[0]: e for e in a[col[column]]}
                for e in b[col[column]]:
                    if e[0] in before:
                        per_entity.setdefault(e[0], []).append(math.hypot(e[1] - before[e[0]][1], e[2] - before[e[0]][2]) / dt)
            cvs, pooled = [], []
            for speeds in per_entity.values():
                moving = [v for v in speeds if v > 0.2]
                if len(moving) >= 10:
                    mean = statistics.fmean(moving)
                    cvs.append(statistics.pstdev(moving) / mean)
                    pooled += [v / mean for v in moving]
            if cvs:
                summary[name] = {"entities": len(cvs), "movingFrames": len(pooled),
                                 "coefficientOfVariationMedian": round(statistics.median(cvs), 3), "coefficientOfVariationMax": round(max(cvs), 3),
                                 "pooledCoefficientOfVariation": round(statistics.pstdev(pooled), 3), "p95RelativeSpeed": pct(pooled, 95)}
        if "stream" in col:
            summary["streamHealthyShare"] = round(sum(1 for r in rows if r[col["stream"]]) / len(rows), 3)
            summary["renderDelayMs"] = stats([r[col["renderDelayMs"]] for r in rows])
            summary["predictionErrorUnits"] = stats([r[col["predictionError"]] for r in rows])
        out["phases"][phase] = summary
    for i in range(1, len(frames)):
        f, p = frames[i], frames[i - 1]
        if f[col["frameMs"]] <= HITCH_MS:
            continue
        near = [m["name"] for m in marks if abs(m["ms"] - f[col["ms"]]) <= 400]
        out["hitches"].append({"ms": f[col["ms"]], "frameMs": f[col["frameMs"]], "processMs": f[col["processMs"]], "phase": f[col["phase"]],
                               "page": f[col["page"]], "pageBefore": p[col["page"]], "snapshotThisFrame": f[col["snapshot"]], "snapshotPreviousFrame": p[col["snapshot"]],
                               "nodeDelta": f[col["nodes"]] - p[col["nodes"]], "actorDelta": f[col["actors"]] - p[col["actors"]],
                               "entityDelta": f[col["entities"]] - p[col["entities"]], "scene": f[col["scene"]], "sceneBefore": p[col["scene"]], "marksNearby": near,
                               "sections": f[col["sections"]] if "sections" in col else None,
                               "sectionsPreviousFrame": p[col["sections"]] if "sections" in col else None})
    text = json.dumps(out, ensure_ascii=False, indent=1)
    if len(sys.argv) > 2:
        open(sys.argv[2], "w", encoding="utf-8").write(text)
    print(text)


if __name__ == "__main__":
    main()
