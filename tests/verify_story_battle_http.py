"""Play the six adapted story battles through the ordinary HTTP command interface."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory, TemporaryFile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4


def verify(project, dotnet, server, port):
    url = f"http://127.0.0.1:{port}"

    def api(path, data=None, token=None):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        req = Request(url + path, None if data is None else json.dumps(data).encode(), headers)
        try:
            with urlopen(req, timeout=30) as response:
                return json.load(response)
        except HTTPError as exc:
            return json.load(exc)

    def command(entry, kind, args):
        return api("/api/command", {"characterId": entry["cid"], "requestId": uuid4().hex,
                   "kind": kind, "args": args}, entry["token"])

    campaign = json.loads((project/"config/story/campaign.json").read_text("utf-8"))
    quests = [q for ch in campaign["chapters"] for q in ch["quests"] if q.get("cityId") in (None, "uldah")]
    with TemporaryDirectory(prefix="ffxiv-story-battle-") as directory, TemporaryFile() as log:
        def start_host():
            process = subprocess.Popen([dotnet, server, "--project-root", project, "--data-directory", directory,
                                        "--listen", url], stdout=log, stderr=subprocess.STDOUT)
            for _ in range(100):
                if process.poll() is not None:
                    raise RuntimeError("Server exited before health check")
                try:
                    if api("/health").get("status") == "ok":
                        return process
                except URLError:
                    time.sleep(.2)
            raise TimeoutError("Server did not become healthy")
        host = start_host()
        if True:
            try:
                entries = []
                for index, q in enumerate(quests):
                    route = q.get("requiredRouteId", "") or ""
                    if not route.startswith("story-battle."):
                        continue
                    token = api("/api/session", {})["token"]
                    character = api("/api/characters", {"name": "主線驗證", "jobId": "THM",
                                    "requestId": uuid4().hex}, token)["career"]
                    build = next(b["id"] for b in api("/api/catalog", token=token)["builds"] if "THM" in b["jobIds"])
                    published = next(r for r in api("/api/adventure", token=token)["storyRoutes"] if r["routeId"] == route)
                    assert published["recommendedLevel"] == q["requiredLevel"], published
                    entry = {"index":index, "quest":q, "route":route, "cid":character["characterId"], "token":token,
                             "enter":{"routeId":route, "buildId":build}}
                    assert command(entry, "enter", entry["enter"])["reason"] == "msq-battle-unavailable"
                    entries.append(entry)
                assert len(entries) == 6
                # The running authority owns its save (lifetime lock, state in memory); edit it while stopped.
                host.terminate(); host.wait(timeout=15)
                save = Path(directory)/"careers.json"
                envelope = json.loads(save.read_text("utf-8"))
                state = json.loads(envelope["payload"])
                # Seed only the preceding story IDs in the isolated save. Job level remains the starter level.
                for entry in entries:
                    state["careers"][entry["cid"]]["mainScenario"]["completedQuestIds"] = [q["id"] for q in quests[:entry["index"]]]
                payload = json.dumps(state, ensure_ascii=False, separators=(",", ":"))
                envelope.update(payload=payload, sha256=hashlib.sha256(payload.encode()).hexdigest().upper())
                save.write_text(json.dumps(envelope), "utf-8")
                host = start_host()

                def journey(entry):
                    q = entry["quest"]
                    claim = {"questId": q["id"], "npcId": (q.get("issuer") or {}).get("baseId")}
                    deliver = {"questId": q["id"], "npcId": (q.get("target") or {}).get("baseId")}
                    accepted = command(entry, "msq-accept", claim)
                    assert accepted.get("accepted"), accepted.get("reason")
                    assert command(entry, "msq-complete", deliver)["reason"] == "msq-objective-incomplete"
                    entered = command(entry, "enter", entry["enter"])["state"]
                    combat = entered["combat"]
                    assert combat["encounterId"] == "story-trial." + str(q["id"])
                    enemy = combat["enemies"][0]
                    assert enemy["nativeModelPath"]
                    assert command(entry, "autocast", {"enabled":True})["accepted"]
                    deadline = time.monotonic() + 130
                    while time.monotonic() < deadline:
                        current = api("/api/state?characterId="+entry["cid"], token=entry["token"])
                        if current["character"]["run"]["phase"] != "active":
                            break
                        time.sleep(.7)
                    run = current["character"]["run"]
                    assert run["phase"] == "completed", (q["id"],run["phase"])
                    settled = command(entry, "settle", {"runId":run["id"]})
                    assert settled["accepted"], settled.get("reason")
                    final = command(entry, "msq-complete", deliver)["state"]["character"]["career"]
                    assert q["id"] in final["mainScenario"]["completedQuestIds"]
                    print(q["id"], "HTTP battle, settlement, quest delivery passed", flush=True)
                    return {"questId":q["id"], "route":entry["route"], "recommendedLevel":q["requiredLevel"],
                            "entryJobLevel":entered["character"]["career"]["progress"]["THM"]["level"],
                            "members":len(entered["members"]), "enemyModel":enemy["nativeModelPath"],
                            "encounterId":combat["encounterId"], "issuer":claim["npcId"], "target":deliver["npcId"],
                            "settled":True, "delivered":True}

                with ThreadPoolExecutor(max_workers=6) as pool:
                    results = list(pool.map(journey, entries))
                out = project/"evidence/story/battle-http.json"
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(json.dumps({"setup":"Isolated save prefilled with preceding quests only. All six level-one parties enter, fight, settle and deliver through HTTP.","battles":results}, ensure_ascii=False, indent=2)+"\n", "utf-8")
            finally:
                host.terminate()
                host.wait(timeout=15)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project", required=True, type=Path)
    p.add_argument("--dotnet", required=True, type=Path)
    p.add_argument("--server", required=True, type=Path)
    p.add_argument("--port", default=17897, type=int)
    args = p.parse_args()
    verify(args.project.resolve(), args.dotnet.resolve(), args.server.resolve(), args.port)
