"""Summarise server_load.py captures: python -I load_stats.py <capture.json> [...]

Latency uses the same index rule as server_load.py (median = sorted[n//2], p95 = sorted[int(n*.95)]).
Ticks/s is the least-squares slope of serverTick over the client send time of every reply. The longest stall is
the largest gap between consecutive reply send times divided into the server ticks that elapsed meanwhile, reported
as the worst 1-second window rate.
"""
import json, sys


def summarise(path):
    rows = json.load(open(path, encoding="utf-8"))["rows"]
    lat = sorted(r["ms"] for r in rows if "ms" in r)
    errors = sum(1 for r in rows if "error" in r)
    ticks = [(r["t"], r["serverTick"]) for r in rows if r.get("serverTick") is not None and "ms" in r]
    ticks.sort()
    # Reply tick is sampled when the server built the reply, i.e. between send time and send+latency; use send time.
    n = len(ticks)
    mt = sum(t for t, _ in ticks) / n
    mk = sum(k for _, k in ticks) / n
    slope = sum((t - mt) * (k - mk) for t, k in ticks) / sum((t - mt) ** 2 for t, _ in ticks)
    # Worst window: ticks advanced over any ~1 s span of replies.
    worst = None
    j = 0
    for i in range(n):
        while j < n and ticks[j][0] - ticks[i][0] < 1.0:
            j += 1
        if j < n:
            rate = (ticks[j][1] - ticks[i][1]) / (ticks[j][0] - ticks[i][0])
            worst = rate if worst is None else min(worst, rate)
    pick = lambda q: lat[min(len(lat) - 1, int(len(lat) * q))]
    return {"capture": path, "requests": len(rows), "errors": errors, "medianMs": lat[len(lat) // 2], "p95Ms": pick(.95),
            "p99Ms": pick(.99), "maxMs": lat[-1], "over250Ms": sum(1 for v in lat if v > 250), "over1000Ms": sum(1 for v in lat if v > 1000),
            "ticksPerSecond": round(slope, 2), "worstOneSecondTickRate": None if worst is None else round(worst, 1),
            "durationSeconds": round(ticks[-1][0] - ticks[0][0], 1),
            "enemyDefeatsObserved": defeats(rows), "encounters": sorted({r["encounter"] for r in rows if r.get("encounter")}),
            "lastPhase": next((r.get("phase") for r in reversed(rows) if r.get("phase")), None)}


def defeats(rows):
    """Drops in living enemies between consecutive replies of one encounter (a lower bound on kills)."""
    seen = 0
    previous = None
    for r in sorted((r for r in rows if "enemiesAlive" in r), key=lambda r: (r.get("serverTick") or 0)):
        key = (r.get("encounter"), r["enemiesAlive"])
        if previous and previous[0] == key[0] and key[1] < previous[1]:
            seen += previous[1] - key[1]
        previous = key
    return seen


if __name__ == "__main__":
    print(json.dumps([summarise(p) for p in sys.argv[1:]], indent=1))
