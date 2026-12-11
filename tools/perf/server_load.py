"""Client-less repro: same request cadence as the Godot client (state 5 Hz, move 10 Hz), blocking sockets, no spin."""
import json, sys, threading, time, urllib.request, uuid

BASE = "http://127.0.0.1:17431"
token = ""
rows = []
lock = threading.Lock()
start = time.perf_counter()


def call(path, body=None, timeout=120):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    began = time.perf_counter()
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read())
    ended = time.perf_counter()
    return payload, began - start, (ended - began) * 1000


def command(character, kind, args):
    return call("/api/command", {"requestId": uuid.uuid4().hex, "characterId": character, "kind": kind, "args": args})


def record(kind, sent, ms, state):
    combat = (state or {}).get("combat") or {}
    run = ((state or {}).get("character") or {}).get("run") or {}
    with lock:
        rows.append({"t": round(sent, 3), "kind": kind, "ms": round(ms, 2), "serverTick": (state or {}).get("serverTick"),
                     "combatTick": combat.get("tick"), "phase": run.get("phase"), "encounter": combat.get("encounterId"),
                     "enemiesAlive": sum(1 for e in combat.get("enemies", []) if e["health"] > 0),
                     "actorsAlive": sum(1 for a in combat.get("actors", []) if a["health"] > 0)})


def main():
    global token
    moving = sys.argv[1] == "move"
    seconds = float(sys.argv[2])
    out = sys.argv[3]
    # "cycle": after a run completes or fails, settle and enter a new one so kills continue for the whole capture.
    cycle = len(sys.argv) > 4 and sys.argv[4] == "cycle"
    runs_started = 1
    token = call("/api/session", {})[0]["token"]
    appearance = {"modelRaceCode": "c0101", "raceId": 1, "tribeId": 1, "gender": 0, "faceId": 1, "hairId": 1, "skinTone": "#CAC2B0", "hairColor": "#423627", "eyeColor": "#998C70", "height": 0.5}
    career = call("/api/characters", {"requestId": uuid.uuid4().hex, "name": "負載量測", "jobId": "THM", "appearance": appearance})[0]
    character = career["career"]["characterId"]
    reply, sent, ms = command(character, "enter", {"buildId": "thm.foundation"})
    record("enter", sent, ms, reply.get("state"))
    stop = time.perf_counter() + seconds
    pending = []

    def fire(kind, fn):
        def work():
            try:
                reply, sent, ms = fn()
                record(kind, sent, ms, reply.get("state", reply))
                state = reply.get("state", reply)
                offer = ((state.get("character") or {}).get("run") or {}).get("offers")
                if kind == "state" and offer and offer.get("options"):
                    option = offer["options"][0]
                    args = {"offerId": offer["id"], "abilityId": option["abilityId"]}
                    if option.get("replacementRequired"):
                        args["replacementAbilityId"] = option["replaceableAbilityIds"][0]
                    try:
                        command(character, "select", args)
                    except Exception:
                        pass
            except Exception as error:
                with lock:
                    rows.append({"t": round(time.perf_counter() - start, 3), "kind": kind, "error": str(error)})
        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        pending.append(thread)

    step = 0
    directions = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    walk_from = time.perf_counter() + 10.0  # same 10 s of standing still as the probe
    while time.perf_counter() < stop:
        now = time.perf_counter()
        if cycle and step % 10 == 0:
            with lock:
                latest = max((r for r in rows if r.get("phase") and r.get("serverTick") is not None), key=lambda r: r["serverTick"], default=None)
            if latest and latest["phase"] in ("completed", "failed"):
                try:
                    current = call("/api/state?characterId=" + character)[0]
                    run = (current.get("character") or {}).get("run") or {}
                    if run.get("phase") in ("completed", "failed"):
                        reply, sent, ms = command(character, "settle", {"runId": run["id"]})
                        record("settle", sent, ms, reply.get("state"))
                        reply, sent, ms = command(character, "enter", {"buildId": "thm.foundation"})
                        record("enter", sent, ms, reply.get("state"))
                        runs_started += 1
                except Exception as error:
                    with lock:
                        rows.append({"t": round(time.perf_counter() - start, 3), "kind": "cycle", "error": str(error)})
        if step % 2 == 0:
            fire("state", lambda: call("/api/state?characterId=" + character))
        if moving and now >= walk_from:
            x, z = directions[int((now - walk_from) // 3) % 4]
            fire("move", lambda x=x, z=z: command(character, "move", {"x": x, "z": z}))
        step += 1
        time.sleep(max(0, 0.1 - (time.perf_counter() - now)))
    for thread in pending:
        thread.join(timeout=130)
    rows.sort(key=lambda r: r["t"])
    json.dump({"mode": sys.argv[1], "cycle": cycle, "runsStarted": runs_started, "rows": rows}, open(out, "w", encoding="utf-8"), ensure_ascii=False)
    slow = [r for r in rows if r.get("ms", 0) > 250 or "error" in r]
    lat = sorted(r["ms"] for r in rows if "ms" in r)
    print("requests", len(rows), "median ms", lat[len(lat) // 2], "p95", lat[int(len(lat) * .95)], "p99", lat[int(len(lat) * .99)], "max", lat[-1])
    print("slow (>250 ms) or failed:", len(slow))
    for r in slow[:40]:
        print(r)
    last = [r for r in rows if r.get("combatTick")][-1]
    print("last", last, "runs started", runs_started)


main()
