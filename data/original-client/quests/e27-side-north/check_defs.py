"""E27 lane side-north checker. No TC install needed (reads sheet-snapshot.json and the repo's decoded data).

Usage: python -I -B -X utf8 check_defs.py [--repo <repo root>] [--defs <folder with register.json>]
Exit code 0 = no issue. Every check is an engineering check of data consistency; none of them says anything about client behaviour.
Independent sources used (not produced by build_defs.py): data/story/quests-index.json (decoded TC Quest sheet), data/original-client/npcs/*.json,
data/original-client/quests/{playable.json,quest-exp.json}, work/original-client-run/event_flow.py and src/Reimagined.Runs/ClientQuests.cs (served literal)."""
import argparse
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TERRITORIES = {155: "庫爾札斯中央高地", 156: "摩杜納"}
ALLOWED_REGISTER_STEPS = {"accept", "talk", "kill", "report", "deliver-item"}
UI8 = {a + b for a in "ABCDEF" for b in "LH"}
UI8 = {"UI8" + x for x in UI8}
KNOWN_BLOCKERS = {"unknown-step-type", "gate", "kill-unbound", "kill-counter", "kill-no-spawn-group", "scene-unmapped", "scene-order-dp", "instance-duty", "npc-placement", "eobj-target",
                  "capability-eobj-interact", "capability-emote", "capability-hand-over-multi", "capability-quest-battle", "capability-attune", "class-category-unmodelled"}
MODELLED_CATEGORIES = {1, 34}


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf8"))


def check(defs, repo):
    defs, repo = Path(defs), Path(repo)
    issues = []

    def bad(msg):
        issues.append(msg)

    reg = jload(defs / "register.json")
    inv = jload(defs / "inventory.json")
    snap = jload(defs / "sheet-snapshot.json")
    if reg.get("register") != [] or reg.get("registerSceneFiles") != []:
        bad("live register and scene index must stay empty")
    ids = sorted(q["questId"] for q in reg["proposedRegister"])
    if ids != [66431, 66435, 66436, 66441, 66449, 66454, 66465, 66466, 66468, 66470, 66482, 66483, 66526, 66528, 66532, 66534, 66739, 66846, 66957, 67017, 67094]:
        bad("proposal scope changed")
    if sorted(reg["proposedRegisterSceneFiles"]) != sorted(f"scenes/{q}.json" for q in ids):
        bad("unexpected proposed scene files")
    served = set(reg["servedCapabilities"])
    if sorted(reg["servedCapabilities"]) != ['cutscene', 'event-abort-cleanup', 'guild-join', 'hand-over', 'quest-battle', 'quest-var-sync', 'scene-zone-move']:
        bad("expected seven served capabilities")
    if reg.get("registered") is not False or reg.get("enabled") is not False:
        bad("register.json must be inert (registered/enabled false)")
    # served literal drift against the two repo sources
    ef = repo / "work/original-client-run/event_flow.py"
    if not ef.is_file():
        bad("missing ef capability source")
    else:
        m = re.search(r"SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", ef.read_text(encoding="utf8"))
        lit = set(re.findall(r"'([^']+)'", m.group(1))) if m else None
        if lit != served:
            bad("served capabilities %s differ from event_flow.SUPPORTED_CAPABILITIES %s" % (sorted(served), sorted(lit or [])))
    cc = repo / "src/Reimagined.Runs/ClientQuests.cs"
    if not cc.is_file():
        bad("missing cc capability source")
    else:
        m = re.search(r"FrontServedCapabilities\s*=[^{]*\{([^}]*)\}", cc.read_text(encoding="utf8"))
        lit = set(re.findall(r'"([^"]+)"', m.group(1))) if m else None
        if lit != served:
            bad("served capabilities %s differ from ClientQuests.FrontServedCapabilities %s" % (sorted(served), sorted(lit or [])))

    # selection re-derived from the decoded Quest sheet
    qi = {x["id"]: x for x in jload(repo / "data/story/quests-index.json")["quests"]}
    sel = {i for i, x in qi.items() if (x["issuer"] or {}).get("territoryId") in TERRITORIES and x["expansion"] == "新生艾奧傑亞" and x["level"] <= 50
           and not x["inMsq"] and x["section"] not in ("職業任務", "")}
    inv_ids = {q["questId"] for q in inv["quests"]}
    if inv_ids != sel:
        bad("inventory ids differ from the re-derived selection: missing %s extra %s" % (sorted(sel - inv_ids), sorted(inv_ids - sel)))
    if len(inv["quests"]) != len(inv_ids) or inv["total"] != len(inv_ids):
        bad("inventory total/duplicates")
    if any(type(i) is not int for i in inv_ids):
        return ["non-numeric quest id"]
    status = {q["questId"]: q["status"] for q in inv["quests"]}
    overlaps = {o["questId"]: o for o in reg["overlaps"]}
    defined = {i for i, s in status.items() if s != "overlap"}
    if set(overlaps) != {i for i, s in status.items() if s == "overlap"}:
        bad("overlap list differs from inventory overlap rows")
    c = reg["counts"]
    regs = {q["questId"]: q for q in reg["proposedRegister"]}
    held = {h["questId"]: h for h in reg["held"]}
    if c != {"inventory": len(inv_ids), "defined": len(defined), "registrable": len(regs), "held": len(held), "overlapOtherLane": len(overlaps)}:
        bad("register counts %s do not match the data" % c)
    if set(regs) | set(held) != defined or set(regs) & set(held):
        bad("register + held must partition the defined quests")
    if {i for i, s in status.items() if s == "registrable"} != set(regs) or {i for i, s in status.items() if s == "held"} != set(held):
        bad("inventory status disagrees with register/held")
    files = {int(p.stem) for p in defs.glob("[0-9]*.json")}
    if files != defined:
        bad("quest files %s differ from defined ids: missing %s extra %s" % (len(files), sorted(defined - files), sorted(files - defined)))
    # overlaps: owner lane exists in the repo's lane folder and mentions the id
    lanes = repo / "work/e27/lanes"
    if not lanes.is_dir():
        bad("missing overlap lane sources")
    for i, o in overlaps.items():
        owner = o["ownerLane"]
        if owner not in {"gap-unlock-1", "gap-unlock-2", "gap-data-2"}:
            bad("overlap %d: lane folder %s missing or disallowed" % (i, owner))
            continue
        lane = lanes / owner
        if lane.resolve() != repo.resolve() / "work/e27/lanes" / owner:
            bad("redirected overlap lane")
            continue
        if lanes.exists():
            if not lane.is_dir():
                bad("overlap %d: lane folder %s missing" % (i, o["ownerLane"]))
            else:
                hit = False
                for f in lane.glob("*"):
                    if f.resolve() == lane.resolve() / f.name and f.is_file() and f.suffix in (".json", ".md", ".patch"):
                        t = f.read_text(encoding="utf8", errors="ignore")
                        if re.search(r"\b%d\b" % i, t):
                            hit = True
                            break
                if not hit:
                    bad("overlap %d: lane %s has no file naming it" % (i, o["ownerLane"]))
        if i in files:
            bad("overlap %d is also defined here" % i)

    playable_now = {q["questId"] for q in jload(repo / "data/original-client/quests/playable.json")["quests"]}
    exp_tab = jload(repo / "data/original-client/quests/quest-exp.json")
    npc_by = {}
    for f in (repo / "data/original-client/npcs").glob("*.json"):
        dd = jload(f)
        for n in dd["npcs"]:
            npc_by.setdefault((dd["territory"], n["enpcBaseId"]), n)

    def exp_of(factor, level):
        return math.floor(factor * exp_tab["scaledQuestXp"][level - 1] * exp_tab["questExpModifier"][level - 1] / 100) if factor else 0

    # snapshot tables agree with the independent expected-exp tables
    if snap["questExpTables"]["scaledQuestXp"] != exp_tab["scaledQuestXp"] or snap["questExpTables"]["questExpModifier"] != exp_tab["questExpModifier"]:
        bad("snapshot exp tables differ from quest-exp.json")
    for i in sorted(files):
        d = jload(defs / f"{i}.json")
        s = snap["quests"].get(str(i))
        x = qi.get(i)
        e = d.get("e27") or {}
        if d["questId"] != i:
            bad("%d: file questId %s" % (i, d["questId"]))
        if s is None:
            bad("%d: not in the snapshot" % i)
            continue
        for label, got, want in (("name", d["name"], x["name"]), ("name/snapshot", d["name"], s["name"]), ("level", d["level"], x["level"]), ("level/snapshot", d["level"], s["level"]),
                                 ("issuer id", d["issuer"]["enpcBaseId"], x["issuer"]["id"]), ("issuer name", d["issuer"]["name"], x["issuer"]["name"]),
                                 ("issuer territory", d["issuer"]["territoryId"], x["issuer"]["territoryId"]), ("issuer name/snapshot", d["issuer"]["name"], snap["enpcNames"].get(str(d["issuer"]["enpcBaseId"]))),
                                 ("gil", d["rewards"]["gil"], x["reward"]["gil"]), ("gil/snapshot", d["rewards"]["gil"], s["gil"]),
                                 ("expFactor", d["rewards"]["expFactor"], x["reward"]["expFactor"]), ("expFactor/snapshot", d["rewards"]["expFactor"], s["expFactor"]),
                                 ("previous", d["requirements"]["previous"], x["previousQuests"]), ("previous/snapshot", d["requirements"]["previous"], s["previous"]),
                                 ("items", [[t["itemId"], t["name"], t["count"]] for t in d["rewards"]["items"]], [[t["itemId"], t["name"], t["count"]] for t in x["reward"]["items"]]),
                                 ("optionalItems", [[t["itemId"], t["name"], t["count"]] for t in d["rewards"]["optionalItems"]], [[t["itemId"], t["name"], t["count"]] for t in x["reward"]["optionalItems"]]),
                                 ("items/snapshot", [[t["itemId"], t["name"], t["count"]] for t in d["rewards"]["items"]], s["items"]),
                                 ("optionalItems/snapshot", [[t["itemId"], t["name"], t["count"]] for t in d["rewards"]["optionalItems"]], s["optionalItems"])):
            if got != want:
                bad("%d: %s %r != %r" % (i, label, got, want))
        if d["rewards"]["originalExp"] != exp_of(d["rewards"]["expFactor"], d["level"]):
            bad("%d: originalExp %s != recomputed %s" % (i, d["rewards"]["originalExp"], exp_of(d["rewards"]["expFactor"], d["level"])))
        # inventory row agrees
        row = next((q for q in inv["quests"] if q["questId"] == i), None)
        if row is None:
            bad("%d: no inventory row" % i)
            continue
        for k, v in (("name", d["name"]), ("level", d["level"]), ("gil", d["rewards"]["gil"]), ("expFactor", d["rewards"]["expFactor"]), ("originalExp", d["rewards"]["originalExp"]), ("status", e.get("status")),
                     ("hub", (e.get("hub") or {}).get("name"))):
            if row[k] != v:
                bad("%d: inventory %s %r != file %r" % (i, k, row[k], v))
        if sorted(row["blockers"]) != sorted(b["code"] for b in e.get("blockers", [])):
            bad("%d: inventory blockers differ from the file" % i)
        # hub: nearest snapshot marker to the issuer position
        t = d["issuer"]["territoryId"]
        markers = snap["hubMarkers"][str(t)]
        px, py = d["issuer"]["position"][0] + 1024, d["issuer"]["position"][2] + 1024
        near = min(markers, key=lambda m: math.hypot(m["px"][0] - px, m["px"][1] - py))
        if e["hub"]["name"] != near["name"] or e["hub"]["placeNameId"] != near["placeNameId"]:
            bad("%d: hub %r is not the nearest marker %r" % (i, e["hub"]["name"], near["name"]))
        if snap["mapCheck"][str(t)]["aetheryteMarkerDistancePx"] > 3:
            bad("map check for territory %s: aetheryte marker %.1f px away" % (t, snap["mapCheck"][str(t)]["aetheryteMarkerDistancePx"]))
        # kills: names verbatim from the BNpcName snapshot
        kills = [k for st in d["steps"] for k in st["kills"]]
        unbound = [k for k in kills if not k.get("bnpcNameId")]
        for k in kills:
            if k.get("bnpcNameId") and snap["bnpcNames"].get(str(k["bnpcNameId"])) != k["name"]:
                bad("%d: kill name %r != BNpcName %s %r" % (i, k["name"], k["bnpcNameId"], snap["bnpcNames"].get(str(k["bnpcNameId"]))))
        codes = {b["code"] for b in e.get("blockers", [])}
        for kc in e.get("killCandidates", []):
            if not unbound:
                bad("%d: killCandidates on a quest whose kills are all bound" % i)
            for names_ in kc["spawnDatasetNamesByTerritory"].values():
                for nm_ in names_:
                    if snap["bnpcNames"].get(str(nm_["bnpcNameId"])) != nm_["name"]:
                        bad("%d: kill candidate %r != BNpcName %s snapshot" % (i, nm_["name"], nm_["bnpcNameId"]))
        if unbound and not e.get("killCandidates"):
            bad("%d: unbound kills without killCandidates" % i)
        if unbound and "kill-unbound" not in codes:
            bad("%d: a kill target has no BNpcName but the file has no kill-unbound blocker" % i)
        if "kill-unbound" in codes and not unbound:
            bad("%d: kill-unbound blocker but every kill has a BNpcName" % i)
        for b in e.get("blockers", []):
            if b["code"] not in KNOWN_BLOCKERS:
                bad("%d: unknown blocker code %s" % (i, b["code"]))
        if d["issuer"]["position"] != s["issuer"]["position"] or d["issuer"]["territoryId"] != s["issuer"]["territoryId"]:
            bad("%d: issuer placement differs from the snapshot" % i)
        if i in overlaps:
            continue
        if e["status"] == "registrable":
            if i not in regs:
                bad("%d: registrable but not in register" % i)
            if codes:
                bad("%d: registrable with blockers %s" % (i, sorted(codes)))
            if not set(d["capabilities"]) <= served:
                bad("%d: capabilities %s not served %s" % (i, d["capabilities"], sorted(served)))
            if e["capabilitiesNeeded"]:
                bad("%d: capabilitiesNeeded %s on a registrable quest" % (i, e["capabilitiesNeeded"]))
            if d["requirements"]["categoryId"] not in MODELLED_CATEGORIES or snap["quests"][str(i)]["classJobCategoryId"] not in MODELLED_CATEGORIES:
                bad("%d: class category %s not modelled by the rules" % (i, d["requirements"]["categoryId"]))
            if i in playable_now:
                bad("%d: already in playable.json" % i)
            types = {st["type"] for st in d["steps"]}
            if not types <= ALLOWED_REGISTER_STEPS:
                bad("%d: step types %s outside %s" % (i, sorted(types), sorted(ALLOWED_REGISTER_STEPS)))
            for st in d["steps"]:
                for k in st["kills"]:
                    if not (k.get("bnpcNameId") and k.get("qty", 0) > 0 and k.get("counter") in UI8 and k.get("spawnTerritories")):
                        bad("%d: kill %r lacks BNpcName/qty/UI8 counter/spawn territory" % (i, k.get("name")))
                    if t not in k.get("spawnTerritories", []) and not any(tt in TERRITORIES for tt in k.get("spawnTerritories", [])):
                        bad("%d: kill %r has no spawn dataset group in 155/156" % (i, k.get("name")))
                if st["type"] == "deliver-item":
                    names = {tt["name"] for it in st["interactions"] for tt in it["tradeItems"]}
                    if len(names) != 1:
                        bad("%d: deliver-item step with %d distinct event items (single-item hand-over only)" % (i, len(names)))
                    for it in st["interactions"]:
                        for tt in it["tradeItems"]:
                            if snap["eventItemNames"].get(str(tt["eventItemId"])) != tt["name"]:
                                bad("%d: event item %r != EventItem sheet snapshot" % (i, tt["name"]))
            if "deliver-item" in types and "hand-over" not in d["capabilities"]:
                bad("%d: deliver-item step without the hand-over capability" % i)
            for role in ("issuer", "receiver"):
                a, tt = d[role]["enpcBaseId"], d[role]["territoryId"]
                n = npc_by.get((tt, a))
                if n is None or not e["npcPresence"].get(str(a)):
                    bad("%d: %s NPC %d has no placement entry in data/original-client/npcs/%s.json" % (i, role, a, tt))
                elif not any(h.get("questId") == i for h in n.get("handlers", [])):
                    bad("%d: %s NPC %d (%s) has no Quest handler for this quest in npcs/%s.json" % (i, role, a, n["name"], tt))
            sc = defs / "scenes" / f"{i}.json"
            if not sc.exists():
                bad("%d: scene file missing" % i)
            else:
                sj = jload(sc)
                if sj["questId"] != i or d["sceneMapFile"] != f"scenes/{i}.json":
                    bad("%d: scene file/sceneMapFile mismatch" % i)
                if not sj["readiness"]["mappedForPlay"]:
                    bad("%d: scene map not mappedForPlay (stepsWithoutMapping %s weak %s)" % (i, sj["readiness"]["stepsWithoutMapping"], sj["readiness"]["stepsWithOrderDpOnly"]))
            if f"scenes/{i}.json" not in reg["proposedRegisterSceneFiles"]:
                bad("%d: scene file not in registerSceneFiles" % i)
            r = regs.get(i)
            if r is not None and {k: v for k, v in d.items() if k != "e27"} != r:
                bad("%d: register entry differs from the file" % i)
        elif e["status"] == "held":
            if i in regs:
                bad("%d: held quest is in register" % i)
            if not e.get("blockers"):
                bad("%d: held without blockers" % i)
            if (defs / "scenes" / f"{i}.json").exists():
                bad("%d: held quest has a registered scene file" % i)
            if i not in held:
                bad("%d: held quest missing from register.held" % i)
        else:
            bad("%d: status %r" % (i, e.get("status")))
    extra_scenes = {int(p.stem) for p in (defs / "scenes").glob("*.json")} if (defs / "scenes").exists() else set()
    if extra_scenes != set(regs):
        bad("scene files %s differ from register ids %s" % (sorted(extra_scenes), sorted(regs)))
    # held entries agree with files
    for i, h in held.items():
        if i in files and sorted(h["blockers"]) != sorted(b["code"] for b in jload(defs / f"{i}.json")["e27"]["blockers"]):
            bad("%d: register.held blockers differ from the file" % i)
    return issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(HERE.parents[3]))
    ap.add_argument("--defs", default=str(HERE))
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    issues = check(a.defs, a.repo)
    reg = jload(Path(a.defs) / "register.json")
    print("side-north check: %d issue(s); counts %s" % (len(issues), reg["counts"]))
    for m in issues:
        print(" -", m)
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
