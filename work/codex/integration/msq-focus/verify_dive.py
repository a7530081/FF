"""Read-only opt-in check for two MSQ water.json reports against one staged host.
Pass --stage v2-xxxxxxxx and the two msq-host-GUID directory names (either order).
This does not enable OF_DIVE, launch a game or read a character.
"""
import argparse
import json
import math
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "codex/integration"))
from verify_release import checked_file, digest, directory, document, host, require

PARTS = ("OriginalFront", "Runs", "Server", "Combat", "Geometry")
QUESTS = {68022: (1, "objective-unknown"), 68023: (0, "deliver-item")}


def inputs(stage):
    location = directory(host.SUITE, stage, r"v2-[a-z0-9_-]{6,40}")
    manifest = document(checked_file(location, "package/manifest.json", 131072))
    release = manifest["release"]
    require(re.fullmatch(r"v2-[0-9a-f]{16}", release), "bad release identifier")
    modules = {}
    for component in PARTS:
        file = f"Reimagined.{component}.dll"
        modules[file] = digest(checked_file(location, "package/" + file, 64*1024*1024))
        require(modules[file] == manifest["sha256"][file], "staged assembly mismatch")
    catalog = checked_file(host.ROOT, "data/original-client/quests/msq-batch/index.json", 4000000)
    flags = host.content_profiles.resolve({"OF_CONTENT_PROFILE": "chapters-batch", "OF_LOCAL_SERVICES": "systems"})
    require("OF_DIVE" not in flags and flags.get("OF_MSQ_BATCH") == "1", "unexpected base profile")
    # Windows child process output is the compact, sorted command-line JSON plus CRLF.
    profile = json.dumps(flags, sort_keys=True, separators=(",", ":")) + "\r\n"
    return (release, modules, digest(catalog.replace(b"\r\n", b"\n")), digest(profile.encode()))


def verify(source, label, stage, stamp, rows):
    r, state = source["result"], source["state"]
    require((r["release"], source["modules"], source["catalogHash"], source["profileHash"]) == stamp
            and r["stage"] == stage and r["result"] == label, "mixed host, data, profile or run")
    require(source["profile"] == "chapters-batch" and source["liveClient"] is False and
            all(source[k] is True for k in ("assistedSeabed", "syntheticScenes", "syntheticPriorCompletions")),
            "water evidence must be tagged as synthetic")
    q = r["quest"]
    require(type(q) is int and q in QUESTS and r["schema"] == 1 and r["mode"] == "water"
            and r["zone"] == 613 and r["instance"] == 6830086 and r["dive"] is True, "wrong station or mode")
    seq, blocker = QUESTS[q]
    require(r["status"] == "advanced" and r["code"] is None and r["paid"] is False and
            (r["atSeq"], r["lastSuccess"], r["journalSeq"], r["nextBlock"]) == (seq, seq, seq+1, blocker),
            "wrong step or reward")
    for key in ("hasPilot", "grounded", "offDenied", "crossFloorRejected", "outsideDenied",
                "offerAccepted", "stepAccepted"):
        require(r[key] is True, "missing water control " + key)
    for key in ("instance", "status", "code", "atSeq", "lastSuccess", "journalSeq", "nextBlock",
                "hasPilot", "grounded", "offDenied", "offWaterCode", "crossFloorRejected", "outsideDenied",
                "climbSteps", "rise", "groundDistance", "farDistance", "finalDistance"):
        require(r[key] == state[key], "inconsistent water summary " + key)
    evidence = state["evidence"]
    require(evidence["id"] == q and evidence["required"] == [q-1] and evidence["seeded"] == [68020, q-1]
            and evidence["paid"] is False and state["accepted"] is True and evidence["accepted"] is True
            and all(evidence[k] is True for k in ("registered", "offerMapServed", "characterReady")),
            "unexpected character setup or credit")
    require([ (ref["test"], ref["reason"], ref["seq"]) for ref in evidence["refusals"] ] == [
            ("outside-range", "batch-wrong-site", seq), ("outside-range", "batch-wrong-site", seq),
            ("wrong-instance", "batch-wrong-target", seq)], "missing range or identity control")
    require(state["transitions"][-2:] == ["swim=ok", "dive=ok"] and r["offWaterCode"]
            and r["groundDistance"] > r["farDistance"] > 6 > 1.5 > r["finalDistance"] >= 0
            and r["climbSteps"] == len(state["observed"]) == 25 and abs(r["rise"]-11.25) < .01,
            "missing controlled climb")
    steps = rows[q]["steps"]
    target = steps[seq]["sites"][0]
    require((target["actor"], target["instance"], target["territory"]) == (1019978, 6830086, 613)
            and steps[seq+1]["block"] == blocker, "source route changed")
    previous = state["floor"]
    for i, (tick, x, y, z, dist) in enumerate(state["observed"], 1):
        require(tick == i and math.dist((x, y-.45, z), previous) < .006
                and abs(math.dist((x, y, z), target["position"]) - dist) < .002,
                "impossible movement or target distance")
        previous = x, y, z
    require(abs(math.dist(state["floor"], target["position"])-r["groundDistance"]) < .002
            and state["observed"][12][-1] == r["farDistance"] and state["observed"][-1][-1] == r["finalDistance"],
            "unmatched position samples")
    require(len(evidence["progress"]) == seq+1, "wrong progression count")
    for i, item in enumerate(evidence["progress"]):
        step = steps[i]
        site, = step["sites"]
        require((item["seq"], item["op"], item["zone"], item["instance"], item["next"], item["scenes"]) ==
                (i, step["op"], site["territory"], site["instance"], steps[i+1]["seq"], site["scenes"]) and
                math.dist(item["feet"], site["position"]) <= 6, "wrong dialogue, site or journal")
    require(math.dist(evidence["progress"][-1]["feet"], previous) < .005, "unmatched accepted position")
    return q


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True)
    parser.add_argument("reports", nargs=2)
    args = parser.parse_args()
    stamp = inputs(args.stage)
    rows = host.batch_catalog()
    seen = set()
    for label in args.reports:
        path = directory(host.SUITE / "results", label, r"msq-host-[0-9a-f]{32}")
        seen.add(verify(document(checked_file(path, "water.json", 131072)), label, args.stage, stamp, rows))
    require(seen == QUESTS.keys(), "both distinct quests are required")
    require(stamp == inputs(args.stage), "deployment changed during verification")
    print(json.dumps(dict(release=stamp[0], stage=args.stage, quests=sorted(seen),
                          liveClient=False, paid=False, nextBlocks={q: QUESTS[q][1] for q in sorted(seen)})))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError, OverflowError) as exc:
        raise SystemExit("Water evidence refused: " + (str(exc) if isinstance(exc, ValueError)
                                                       else type(exc).__name__)) from None
